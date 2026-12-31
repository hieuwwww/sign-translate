"""Same-origin, read-only Vietnamese ↔ VSL preview service."""

import json
import struct
from collections.abc import Iterator
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from typing import Annotated, Literal

import numpy as np
from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import assets, catalog, compose, events, lexicon, motion, pairs, pose, qipedc, qmedia, sentence, video, vncorenlp


class Translation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    text: str = Field(min_length=1, max_length=500)
    region: Literal['B', 'T', 'N'] = 'B'


Point = Annotated[list[float], Field(min_length=3, max_length=3)]
Frame = Annotated[list[Point], Field(min_length=44, max_length=44)]


class Gesture(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
    frames: list[Frame] = Field(min_length=5, max_length=180)
    times: list[float] = Field(min_length=5, max_length=180)


class SignedSentence(Gesture):
    frames: list[Frame] = Field(min_length=8, max_length=360)
    times: list[float] = Field(min_length=8, max_length=360)


def error(status: int, code: str, message: str, **details) -> JSONResponse:
    return JSONResponse({'code': code, 'message': message, **details}, status_code=status,
                        headers={'Cache-Control': 'no-store'})


def pose_response(payload: bytes, metadata: dict) -> Response:
    return Response(payload, media_type='application/pose', headers={
        'X-VSL-Metadata': json.dumps(metadata, ensure_ascii=True, allow_nan=False),
        'Cache-Control': 'no-store',
    })


def video_snapshot() -> Iterator[Path]:
    # FileResponse opens its path after the handler returns. Keep a private copy
    # alive for the request, including range transfers and client disconnects.
    with TemporaryDirectory() as directory:
        yield Path(directory) / 'clip.mp4'


@dataclass(frozen=True)
class Clip:
    id: str
    mp4: Path | None
    video_digest: str
    binary: Path
    pose_digest: str
    quality: dict

    def respond(self, metadata: dict) -> Response:
        try:
            payload = lexicon.checked_bytes(self.binary, self.pose_digest)
        except (OSError, ValueError):
            return error(503, 'unavailable', 'Pose của bản quay đã thay đổi. Hãy kiểm tra lại nguồn.')
        if self.mp4 is not None:
            metadata['video_id'] = self.id
        return pose_response(payload, dict(metadata, **self.quality))


def visign_clips(root: Path, index: dict) -> dict[tuple[str, str], Clip]:
    clips = {}
    for key, digest in index.items():
        try:
            mp4, binary, source = lexicon.original(root, *key, digest)
            if pairs.digest(mp4) != source:
                continue
            quality = pairs.inspect_clip(mp4, lexicon.read(root, *key, digest), verified=True)
        except (OSError, ValueError, KeyError, TypeError, TimeoutExpired):
            continue  # A missing original must not disable the legacy pose.
        version = sha256((source + digest).encode()).hexdigest()
        clips[key] = Clip(version, mp4, source, binary, digest, quality)
    return clips


def contributed_clips(root: Path, rows: list) -> tuple[dict, dict]:
    contributions, videos = {}, {}
    if not rows:  # Cannot check the corpus quarantine, even for a direct MP4 request.
        return contributions, videos
    for record in pairs.load(root):
        key = catalog.key(record['text'])
        contributions.setdefault(key, []).append(record)
    for key, matches in contributions.items():
        if len(matches) != 1 or catalog.resolve(rows, key)['status'] in ('blocked', 'ambiguous'):
            continue
        record, = matches
        version = record['review_key']
        mp4, binary = record['video_sha256'], record['pose_sha256']
        path = root / 'pairs' / f'{mp4}.mp4'
        try:
            available = pairs.digest(path) == mp4
        except OSError:
            available = False
        videos[version] = Clip(version, path if available else None, mp4,
                               root / 'pairs' / f'{binary}.pose', binary,
                               {k: record[k] for k in ('frames', 'fps', 'coverage')})
    return contributions, videos


def dictionary_clips(root: Path, entries: dict) -> dict[str, Clip]:
    clips = {}
    for code, record in qmedia.load(root, entries).items():
        base = root / qmedia.MEDIA / code
        mp4, binary = record['video_sha256'], record['pose_sha256']
        version = sha256((code + mp4 + binary).encode()).hexdigest()
        clips[code] = Clip(version, base.with_suffix('.mp4'), mp4, base.with_suffix('.pose'), binary,
                           {k: record[k] for k in ('frames', 'fps', 'coverage')})
    return clips


def compose_response(root: Path, text: str, entries: dict, media: dict, index: dict, singles: dict,
                     analyze: vncorenlp.Analyze | None = None, *, region: str = 'B') -> Response:
    result = compose.resolve(text, entries, media, index, analyze, region=region)
    if result['missing']:
        missing = list(dict.fromkeys(result['missing']))
        return error(404, 'missing_parts', f"Chưa có mẫu để ghép: {', '.join(missing)}.",
                     missing=missing, words=result['words'], gloss=result['gloss'])
    return render_parts(root, result['parts'], media, index, singles, result['rule'])


def render_parts(root: Path, parts: list[dict], media: dict, index: dict, singles: dict, rule: str) -> Response:
    too_long = 'Câu quá dài. Hãy chia thành các câu ngắn hơn.'
    if len(parts) > compose.MAX_PARTS:
        return error(422, 'too_long', too_long)
    signers = {p['signer'] for p in parts}
    same = len(signers) == 1 and None not in signers
    sources = {p['source'] for p in parts}
    credit = [video.VISIGN_CREDIT] if 'ViSign' in sources else []
    if 'QIPEDC' in sources:
        credit.append('Từ điển QIPEDC · ' + qipedc.DICTIONARY)
    metadata = dict(kind='composed', status='preview', signer=parts[0]['signer'] if same else '',
                    labels=[p['label'] for p in parts], parts=parts, rule=rule, attribution=' '.join(credit))
    items, frames = [], 0
    try:
        if len(parts) == 1:
            # A reduction, region change or punctuation variant can still
            # resolve to exactly one original recording, with its own clock.
            part = parts[0]
            clip = media[part['id']] if 'id' in part else singles.get((part['signer'], part['key']))
            if clip:
                if clip.quality['frames'] > pose.MAX_COMPOSE_FRAMES:
                    return error(422, 'too_long', too_long)
                return clip.respond(metadata)
            key = part['signer'], part['key']  # legacy ViSign without a verified MP4
            payload = lexicon.checked_bytes(lexicon._path(root, *key), index[key])
            item = pose.decode(payload)
            if len(item.body) > pose.MAX_COMPOSE_FRAMES:
                return error(422, 'too_long', too_long)
            return pose_response(payload, dict(metadata, frames=len(item.body), fps=float(item.body.fps)))
        for part in parts:
            if part['source'] == 'QIPEDC':
                clip = media[part['id']]
                if frames + clip.quality['frames'] > pose.MAX_COMPOSE_FRAMES:
                    return error(422, 'too_long', too_long)
                item = pose.decode(lexicon.checked_bytes(clip.binary, clip.pose_digest))
            else:
                key = part['signer'], part['key']
                item = lexicon.read(root, *key, index[key])
            frames += len(item.body)
            if frames > pose.MAX_COMPOSE_FRAMES:
                return error(422, 'too_long', too_long)
            items.append(item)
        payload, frames, fps = pose.compose(items)
    except OverflowError:
        return error(422, 'too_long', too_long)
    except (KeyError, OSError, ValueError, IndexError, ArithmeticError, struct.error):
        return error(503, 'unavailable', 'Không thể ghép đủ các ký hiệu. Hãy kiểm tra lại dữ liệu.')
    return pose_response(payload, dict(metadata, frames=frames, fps=fps))


def _regional_view(entries: dict, region: str) -> dict:
    """Never offer an entry tagged with another region, even through X-VSL-Entry."""
    view = {}
    for key, group in entries.items():
        selected = [e for e in group if e['region'] in {region, None}]
        if selected:
            view[key] = sorted(selected, key=lambda e: e['region'] is None)
    return view


def create_app(root: Path = Path('.vsl')) -> FastAPI:
    # Automatic redirects behind nginx would send clients to the Docker hostname.
    app = FastAPI(openapi_url=None, redirect_slashes=False)
    try:
        rows = catalog.isolated(root, assets.sentences(root), None)
    except (OSError, ValueError):
        rows = []
    try:
        entries = qipedc.load(root, all_regions=True)
    except (OSError, ValueError):
        entries = None
    index = lexicon.load(root)
    singles = visign_clips(root, index)
    media = dictionary_clips(root, entries or {}) if rows else {}
    northern = _regional_view(entries or {}, 'B')
    candidates, values = motion.load(root, singles if rows else {}, media, northern)
    projection = events.project(values) if candidates else None
    decoder = sentence.build(rows, candidates, values, northern, media)
    regions = {r: qipedc.with_aliases(northern if r == 'B' else _regional_view(entries or {}, r)) for r in 'BTN'}
    analyze = vncorenlp.load(root)
    try:
        contributions, videos = contributed_clips(root, rows)
    except (OSError, ValueError, KeyError, TypeError):
        contributions, videos = None, {}
    videos.update({c.id: c for c in singles.values()})
    videos.update({c.id: c for c in media.values()})
    total = len(lexicon.keys())
    # Bound simultaneous allocations of full MediaPipe tensors per API process.
    workers = BoundedSemaphore(2)

    @app.get('/api/health')
    @app.get('/api/health/')
    def health():
        status = 'ready' if len(index) == total else 'partial'
        if not rows or not index:
            status = 'unavailable'
        return {'status': status, 'usable': len(index), 'total': total}

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        if request.url.path.rstrip('/') == '/api/sentence':
            return error(422, 'invalid_gesture', 'Dữ liệu câu ký không hợp lệ. Hãy thử lại một câu ngắn.')
        if request.url.path.rstrip('/') == '/api/suggest':
            return error(422, 'invalid_gesture', 'Đoạn ký không hợp lệ. Hãy thử lại một từ.')
        return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt, tối đa 500 ký tự.')

    @app.post('/api/suggest')
    def suggest(body: Gesture) -> Response:
        if not candidates:
            return error(503, 'unavailable', 'Chưa có kho so mẫu. Hãy chạy prepare-motion và khởi động lại API.')
        if not 0.2 <= body.times[-1] - body.times[0] <= 8:
            return error(422, 'invalid_gesture', 'Hãy ký một từ trong khoảng 0,2 đến 8 giây.')
        with workers:
            try:
                times = np.asarray(body.times)
                track = motion.normalized(np.asarray(body.frames), times)
                query = motion.resample(track, times)
            except ValueError as exc:
                return error(422, 'invalid_gesture', str(exc))
            suggestions = motion.suggest(query, candidates, values, projection)
            draft = events.draft(track, times)
        return JSONResponse({'suggestions': suggestions, 'signwriting': draft}, headers={'Cache-Control': 'no-store'})

    @app.post('/api/sentence')
    def read_sentence(body: SignedSentence) -> Response:
        times = np.asarray(body.times)
        if (len(times) != len(body.frames) or not 0.4 <= times[-1] - times[0] <= 16
                or times[0] < 0 or not (np.diff(times) > 0).all()):
            return error(422, 'invalid_gesture', 'Hãy ký một câu trong khoảng 0,4 đến 16 giây.')
        if not decoder.paths and not decoder.roles:
            return error(503, 'unavailable', 'Thiếu mẫu câu. Hãy kiểm tra kho pose và chạy prepare-motion.')
        with workers:
            try:
                track = motion.normalized(np.asarray(body.frames), times)
                suggestions = sentence.decode_track(track, times, decoder)
                draft = events.draft(track, times)
            except ValueError as exc:
                return error(422, 'invalid_gesture', str(exc))
        return JSONResponse({'suggestions': suggestions, 'signwriting': draft}, headers={'Cache-Control': 'no-store'})

    @app.post('/api/dictionary')
    @app.post('/api/dictionary/')
    def dictionary(body: Translation, request: Request) -> Response:
        if not body.text.strip():
            return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt.')
        if entries is None:
            return error(503, 'unavailable', 'Không tra được QIPEDC. Hãy chạy prepare-qipedc và khởi động lại API.')
        matches = regions[body.region].get(qipedc.key(body.text), [])
        if request.headers.get('X-VSL-Playback') == 'compose':
            matches = [dict(e, paired=e['id'] in media) for e in matches]
        return JSONResponse({'source': 'QIPEDC', 'entries': matches}, headers={'Cache-Control': 'no-store'})

    @app.get('/api/videos/{version}.mp4')
    def movie(version: str, snapshot: Path = Depends(video_snapshot)) -> Response:
        clip = videos.get(version)
        if not clip or clip.mp4 is None:
            return error(404, 'not_found', 'Không có bản quay này.')
        try:
            with snapshot.open('xb') as out:
                digest = pairs.digest(clip.mp4, copy_to=out)
            if digest == clip.video_digest:
                return FileResponse(snapshot, media_type='video/mp4',
                                    headers={'Cache-Control': 'no-store', 'ETag': f'"{digest}"'})
        except OSError:
            pass
        return error(503, 'unavailable', 'Video bị thiếu hoặc đã thay đổi. Hãy kiểm tra lại nguồn.')

    @app.post('/api/translate')
    @app.post('/api/translate/')
    def translate(body: Translation, request: Request) -> Response:
        if not body.text.strip():
            return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt.')
        if not rows:
            return error(503, 'unavailable', 'Thiếu dữ liệu câu tiếng Việt. Hãy chuẩn bị lại bộ dữ liệu.')

        extended = request.headers.get('X-VSL-Playback') == 'compose' or 'region' in body.model_fields_set
        selected = request.headers.get('X-VSL-Entry') if extended else None
        match = catalog.resolve(rows, body.text.replace('_', ' ') if extended else body.text)
        status = match['status']
        paired = extended or request.headers.get('X-VSL-Playback') == 'paired'
        if status == 'blocked':
            return error(409, status, 'Mẫu này đang chờ kiểm tra lại nghĩa. Hãy thử câu khác.')
        if status == 'ambiguous':
            return error(409, status, 'Câu này có nhiều cách ký cần đối chiếu. Hãy thử câu khác.')

        if paired:
            if contributions is None:
                return error(503, 'unavailable', 'Danh mục bản quay bị lỗi. Hãy chạy lại prepare-pairs.')
            matches = contributions.get(catalog.key(body.text), [])
            if len(matches) > 1:
                return error(409, 'ambiguous', 'Có nhiều bản quay đã duyệt cần đối chiếu.')
            if matches and not selected and body.region == 'B':
                record, = matches
                with workers:
                    return videos[record['review_key']].respond(dict(
                        kind='continuous', status='approved', region=record['region'], ids=[record['id']],
                        signer=record['signer'], labels=[record['text']], attribution=record['source']))
        if extended and (status == 'not_found' or selected or body.region != 'B'):
            if entries is None and (status == 'not_found' or selected):
                return error(503, 'unavailable', 'Không tra được QIPEDC. Hãy chạy prepare-qipedc và khởi động lại API.')
            view = regions[body.region]
            group = view.get(qipedc.key(body.text), [])
            if selected:
                group = [e for e in group if e['id'] == selected]
            entry = compose.variant(body.text.strip().rstrip('.').strip(), group, media, body.region)
            if entry:
                with workers:
                    return media[entry['id']].respond(dict(
                        kind='dictionary', status='preview', entry=entry['id'], region=entry['region'],
                        signer='', labels=[entry['word']], attribution='Từ điển QIPEDC · ' + qipedc.DICTIONARY))
            if selected or (group and status == 'not_found'):
                return error(404, 'not_found', 'Chưa có pose cho mục từ này.')
            if status == 'not_found':
                with workers:
                    return compose_response(root, body.text, view, media, index, singles, analyze, region=body.region)
            if parts := compose.regional_sequence(match, view, media, body.region):
                with workers:
                    rule = 'corpus' if match['kind'] == 'sentence' else 'literal'
                    return render_parts(root, parts, media, index, singles, rule)
        if status == 'not_found':
            return error(404, status, 'Chưa có mẫu cho nội dung này. Hãy thử một câu mẫu hoặc một từ.')
        signer = match['signer']
        metadata = {k: match[k] for k in ('status', 'kind', 'region', 'ids', 'signer', 'labels')}
        metadata['attribution'] = video.VISIGN_CREDIT
        with workers:
            if paired and len(match['labels']) == 1:
                clip = singles.get((signer, match['labels'][0]))
                if clip:
                    return clip.respond(metadata)
            items = []
            for label in match['labels']:
                try:
                    # The stitcher mutates poses. Re-read even repeated signs in one sentence.
                    items.append(lexicon.read(root, signer, label, index[signer, label]))
                except (KeyError, OSError, ValueError):
                    return error(503, 'unavailable',
                                 f'Thiếu hoặc lỗi dữ liệu {label} ({signer}). Hãy tạo lại từ điển pose.')
            try:
                payload, frames, fps = pose.binary(items)
            except (ValueError, IndexError, ArithmeticError, struct.error):
                return error(503, 'unavailable', 'Không thể ghép đủ các ký hiệu. Hãy kiểm tra lại dữ liệu.')

        return pose_response(payload, dict(metadata, frames=frames, fps=fps))

    return app
