"""Same-origin, read-only Vietnamese → Thái Nguyên preview service."""

import json
import struct
from collections.abc import Iterator
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import assets, catalog, lexicon, pairs, pose, qipedc, video


class Translation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    text: str = Field(min_length=1, max_length=500)


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({'code': code, 'message': message}, status_code=status,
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


def create_app(root: Path = Path('.vsl')) -> FastAPI:
    # Automatic redirects behind nginx would send clients to the Docker hostname.
    app = FastAPI(openapi_url=None, redirect_slashes=False)
    try:
        rows = catalog.isolated(root, assets.sentences(root), None)
    except (OSError, ValueError):
        rows = []
    try:
        entries = qipedc.load(root)
    except (OSError, ValueError):
        entries = None
    index = lexicon.load(root)
    singles = visign_clips(root, index)
    try:
        contributions, videos = contributed_clips(root, rows)
    except (OSError, ValueError, KeyError, TypeError):
        contributions, videos = None, {}
    videos.update({c.id: c for c in singles.values()})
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
        return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt, tối đa 500 ký tự.')

    @app.post('/api/dictionary')
    @app.post('/api/dictionary/')
    def dictionary(body: Translation) -> Response:
        if not body.text.strip():
            return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt.')
        if entries is None:
            return error(503, 'unavailable', 'Không tra được QIPEDC. Hãy chạy prepare-qipedc và khởi động lại API.')
        matches = entries.get(qipedc.key(body.text), [])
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

        match = catalog.resolve(rows, body.text)
        status = match['status']
        paired = request.headers.get('X-VSL-Playback') == 'paired'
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
            if matches:
                record, = matches
                with workers:
                    return videos[record['review_key']].respond(dict(
                        kind='continuous', status='approved', region=record['region'], ids=[record['id']],
                        signer=record['signer'], labels=[record['text']], attribution=record['source']))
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
