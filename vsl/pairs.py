"""Prepare complete, time-aligned video/pose pairs for the read-only server."""

import csv
import json
import math
import re
import shutil
import unicodedata
from collections import Counter
from hashlib import sha256
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from typing import BinaryIO

from pose_format import Pose

from . import catalog, lexicon, pose, video

REQUIRED = {'id', 'text', 'file', 'source', 'signer', 'region', 'permission', 'rights_ref', 'review', 'reviewer'}
OPTIONAL = {'sign_start', 'sign_end', 'speech_start', 'speech_end', 'review_key'}
COMPONENTS = {'FACE_LANDMARKS': 'face', 'LEFT_HAND_LANDMARKS': 'left', 'RIGHT_HAND_LANDMARKS': 'right'}


def digest(path: Path, *, copy_to: BinaryIO | None = None) -> str:
    checksum = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            checksum.update(block)
            if copy_to is not None:
                copy_to.write(block)
    return checksum.hexdigest()


def _key(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def inspect_clip(path: Path, item: Pose, *, verified: bool = False) -> dict:
    info = video.probe(path, decode=not verified, packets=verified)
    frames, fps = len(item.body), float(item.body.fps)
    dimensions = item.header.dimensions
    if (frames < 2 or frames != len(info.timestamps) or (info.width, info.height) !=
            (dimensions.width, dimensions.height) or abs(info.seconds * fps - frames) > 1 or
            any(abs(t * fps - i) > 0.1 for i, t in enumerate(info.timestamps))):
        raise ValueError('Video và pose không khớp khung hình hoặc tốc độ')
    detected = {}
    offset = 0
    for component in item.header.components:
        end = offset + len(component.points)
        if component.name in COMPONENTS:
            present = (item.body.confidence[:, :, offset:end] > 0).any(axis=(1, 2))
            detected[COMPONENTS[component.name]] = present
        offset = end
    detected['hands'] = detected['left'] | detected['right']
    return dict(frames=frames, fps=fps, coverage={k: float(v.mean()) for k, v in detected.items()})


def _rows(source: Path) -> list[dict]:
    with source.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        names = reader.fieldnames or []
        fields = set(names)
        if (len(names) != len(fields) or not REQUIRED <= fields <= REQUIRED | OPTIONAL or
                any((name + '_start' in fields) != (name + '_end' in fields) for name in ('speech', 'sign'))):
            raise ValueError('Sai tiêu đề CSV nhập cặp; chưa cập nhật danh mục')
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'Sai số cột ở dòng {reader.line_num}; chưa cập nhật danh mục')
            rows.append({k: v if k == 'file' else unicodedata.normalize('NFC', v.strip())
                         for k, v in row.items()})
    return rows


def _interval(row: dict, name: str) -> list[float] | None:
    start, end = row.get(name + '_start'), row.get(name + '_end')
    if not start and not end:
        return None
    try:
        first, last = float(start), float(end)
        if 0 <= first < last and math.isfinite(last):
            return [first, last]
    except (TypeError, ValueError):
        pass
    raise ValueError(f'Mốc {name} không hợp lệ')


def _input(row: dict, base: Path) -> Path:
    if row['permission'] != 'allowed' or not row['rights_ref']:
        raise ValueError('Chưa được phép xử lý và phát nội bộ')
    if (any(not row[k] for k in REQUIRED - {'reviewer'}) or not catalog.key(row['text']) or
            len(row['text']) > 500 or row['review'] not in ('pending', 'approved')):
        raise ValueError('Thiếu hoặc sai thông tin mẫu')
    relative = Path(row['file'])
    if relative.is_absolute() or relative.suffix.lower() != '.mp4':
        raise ValueError('Cần đường dẫn tương đối tới MP4')
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError('Không tìm thấy MP4 trong thư mục bảng')
    return path


def _review_key(record: dict) -> str:
    return _key({k: record[k] for k in ('id', 'source', 'signer', 'region', 'text', 'source_sha256',
                                        'sign', 'video_sha256', 'pose_sha256')})


def _fits_interval(record: dict) -> bool:
    # Older VFR cuts could hold a frame past sign_end. Rebuild only affected pairs.
    if not record['resampled'] or not record['sign']:
        return True
    start, end = record['sign']
    return abs(record['frames'] - (end - start) * record['fps']) <= 1 + 1e-5


def _pending(record: dict) -> list[str]:
    reasons = []
    if not _fits_interval(record):
        reasons.append('Thời lượng lệch mốc ký, cần trích lại')
    if not record['coverage']['face']:
        reasons.append('Thiếu nét mặt')
    if record['region'] != catalog.REGION:
        reasons.append('Chưa xác nhận vùng Thái Nguyên')
    if (record['review'] != 'approved' or not record['reviewer'] or
            record.get('review_key') != _review_key(record)):
        reasons.append('Chưa duyệt đúng phiên bản')
    return reasons


def _snapshot(folder: Path) -> list[dict]:
    try:
        payload = (folder / 'index.json').read_bytes()
    except FileNotFoundError:
        return []
    try:
        index = json.loads(payload)
        records = index['records']
        if (index['version'] != 1 or not isinstance(records, list) or index['digest'] != _key(records)
                or len({r['id'] for r in records}) != len(records)):
            raise ValueError('Sai chỉ mục cặp')
        for r in records:
            if (r['permission'] != 'allowed' or not r['rights_ref'] or
                    not all(re.fullmatch('[0-9a-f]{64}', r[k]) for k in
                            ('video_sha256', 'pose_sha256', 'source_sha256')) or not catalog.key(r['text'])):
                raise ValueError('Sai thông tin cặp')
            _pending(r)
        return records
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError('Chỉ mục cặp video–pose không hợp lệ') from exc


def load(root: Path) -> list[dict]:
    return [record for record in _snapshot(root / 'pairs') if not _pending(record)]


def _derive(folder: Path, work: Path, source: Path, sign: list[float] | None, previous: dict | None):
    # Inspect and extract a stable copy, even if the contributor replaces the original.
    original = work / 'input.mp4'
    shutil.copyfile(source, original)
    identity = dict(source_sha256=digest(original), sign=sign, extractor=lexicon.EXTRACTOR)
    if previous and _fits_interval(previous) and all(previous[k] == v for k, v in identity.items()):
        mp4 = folder / (previous['video_sha256'] + '.mp4')
        binary = folder / (previous['pose_sha256'] + '.pose')
        if (mp4.is_file() and binary.is_file() and digest(mp4) == previous['video_sha256']
                and digest(binary) == previous['pose_sha256']):
            return previous, 'reused'
    mp4, binary = work / 'clip.mp4', work / 'clip.pose'
    transformation = video.prepare_clip(original, mp4, sign)
    item = pose.extract(mp4, binary)
    quality = inspect_clip(mp4, item)
    record = dict(identity, **transformation, **quality, video_sha256=digest(mp4), pose_sha256=digest(binary))
    mp4.replace(folder / (record['video_sha256'] + '.mp4'))
    binary.replace(folder / (record['pose_sha256'] + '.pose'))
    return record, 'extracted'


def prepare(root: Path, source: Path) -> dict:
    import fcntl

    folder = root / 'pairs'
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / '.import.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('Một lần nhập cặp khác đang chạy') from exc
        return _import(folder, source)


def _import(folder: Path, source: Path) -> dict:
    rows = _rows(source)
    counts = Counter(row['id'] for row in rows)
    base = source.resolve().parent
    try:
        previous = {r['id']: r for r in _snapshot(folder)}
    except ValueError:
        previous = {}  # A full import can repair a broken manifest.
    records = []
    result = dict(extracted=0, reused=0, ready=0, pending=0, items=[], issues=[])
    for row in rows:
        uid = row['id']
        try:
            if counts[uid] != 1:
                raise ValueError('Trùng mã mẫu')
            path = _input(row, base)
            sign, speech = _interval(row, 'sign'), _interval(row, 'speech')
            with TemporaryDirectory(dir=folder) as tmp:
                data, action = _derive(folder, Path(tmp), path, sign, previous.get(uid))
            record = dict(data, **{k: row[k] for k in REQUIRED}, speech=speech, review_key=row.get('review_key'))
            reasons = _pending(record)
            records.append(record)
            result[action] += 1
            result['pending' if reasons else 'ready'] += 1
            result['items'].append(dict(record, review_key=_review_key(record), pending=reasons))
        except (ValueError, OSError, RuntimeError, TimeoutExpired) as exc:
            result['issues'].append(dict(id=uid, reason=str(exc)))
    with TemporaryDirectory(dir=folder) as tmp:
        index = Path(tmp) / 'index.json'
        snapshot = dict(version=1, records=records, digest=_key(records))
        index.write_text(json.dumps(snapshot, ensure_ascii=False, allow_nan=False), encoding='utf-8')
        index.replace(folder / 'index.json')
    return result
