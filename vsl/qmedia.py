"""Resumable local QIPEDC import. A JSON sidecar commits one recording at a time."""

import fcntl
import http.client
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from . import lexicon, pairs, pose, qipedc, video

MEDIA = Path('qipedc/media')
RESERVE = 2 * 1024**3
MAX_VIDEO = 40 * 1024**2
# Examples for checking mixed-source sentences, variant selection and replay first.
EXAMPLES = {'D0151B', 'W00432', 'W03990', 'W01122B', 'W01122', 'W00347', 'W01301',
            'W03055', 'D0112', 'D0316', 'W02084'}


def _download(url: str, dest: Path) -> None:
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response, dest.open('wb') as out:
                if response.status != 200 or response.headers.get_content_type() != 'video/mp4':
                    raise ValueError('Không nhận được MP4')
                while block := response.read(256 * 1024):
                    if out.tell() + len(block) > MAX_VIDEO:
                        raise ValueError('Video từ điển quá lớn')
                    out.write(block)
                if int(response.headers.get('Content-Length', out.tell())) != out.tell():
                    raise OSError('Tải chưa đủ MP4')
            return
        except (OSError, http.client.HTTPException):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def _playable(source: Path, dest: Path) -> bool:
    info = video.probe(source, packets=True)
    if info.seconds > 90 or len(info.timestamps) > 3600 or info.width * info.height > 4096 * 2160:
        raise ValueError('Vượt giới hạn một mục từ điển')
    step = info.seconds / len(info.timestamps)
    streams = subprocess.run(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-f', 'mov',
                              '-show_entries', 'stream=codec_name,pix_fmt,start_time', '-of', 'json',
                              str(source.resolve())], capture_output=True, timeout=30, check=True)
    track = json.loads(streams.stdout)['streams']
    if (len(track) == 1 and track[0].get('codec_name') == 'h264' and track[0].get('pix_fmt') == 'yuv420p'
            and float(track[0].get('start_time', 0)) == 0
            and all(abs(t - i * step) <= min(0.001, step / 4) for i, t in enumerate(info.timestamps))):
        source.replace(dest)
        return False
    return video.prepare_clip(source, dest, None)['resampled']


def _record(folder: Path, entry: dict) -> dict | None:
    base = folder / entry['id']
    try:
        record = json.loads(base.with_suffix('.json').read_bytes())
        if (record.pop('digest') != pairs._key(record) or record['entry'] != entry or
                record['extractor'] != lexicon.EXTRACTOR or not record['rights_ref'] or
                record['catalog'] != qipedc.CATALOG_SHA or not record['coverage']['hands']):
            return None
        for ext, name in [('.mp4', 'video'), ('.pose', 'pose')]:
            path = base.with_suffix(ext)
            if path.stat().st_size != record[name + '_size'] or pairs.digest(path) != record[name + '_sha256']:
                return None
        return record
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        return None


def load(root: Path, entries: dict) -> dict[str, dict]:
    # A cached motion vector can be used without opening either recording again.
    # Verify both files before admitting the pair, even on a warm restart.
    folder = root / MEDIA
    if not folder.exists():
        return {}
    result = {}
    for group in entries.values():
        for entry in group:
            code = entry['id']
            if not (folder / f'{code}.exclude').exists():
                record = _record(folder, entry)
                if record and record['coverage']['face']:
                    result[code] = record
    return result


def _prepare_one(folder: Path, entry: dict, ref: str, refresh: bool) -> tuple[str, dict]:
    code = entry['id']
    if not refresh:
        previous = _record(folder, entry)
        if previous and previous['rights_ref'] == ref:
            return 'reused', previous
    url = f'https://qipedc.moet.gov.vn/videos/{code}.mp4'
    with TemporaryDirectory(dir=folder) as tmp:
        source = Path(tmp) / 'source.mp4'
        mp4, binary, sidecar = (Path(tmp) / (code + ext) for ext in ('.mp4', '.pose', '.json'))
        _download(url, source)
        original = pairs.digest(source)
        resampled = _playable(source, mp4)
        item = pose.extract(mp4, binary)  # isolated detector process per signing example
        record = dict(entry=entry, catalog=qipedc.CATALOG_SHA, rights_ref=ref, url=url,
                      source_sha256=original, resampled=resampled, extractor=lexicon.EXTRACTOR,
                      video_sha256=pairs.digest(mp4), video_size=mp4.stat().st_size,
                      pose_sha256=pairs.digest(binary), pose_size=binary.stat().st_size,
                      **pairs.inspect_clip(mp4, item))
        sidecar.write_text(json.dumps(dict(record, digest=pairs._key(record)), ensure_ascii=False,
                                      allow_nan=False), encoding='utf-8')
        (folder / sidecar.name).unlink(missing_ok=True)
        for file in (mp4, binary, sidecar):
            file.replace(folder / file.name)
        return 'extracted', record


def prepare(root: Path, rights_ref: str, codes: list[str], *, refresh: bool = False, jobs: int = 1) -> dict:
    ref = rights_ref.strip()
    if not ref or not 1 <= jobs <= 4:
        raise ValueError('Cần căn cứ quyền tải và trích nội bộ, từ 1 đến 4 tiến trình')
    entries = {e['id']: e for group in qipedc.load(root, all_regions=bool(codes)).values() for e in group}
    if unknown := set(codes) - entries.keys():
        raise ValueError('Mã ngoài danh mục đã chọn: ' + ', '.join(sorted(unknown)))
    order = list(dict.fromkeys(codes)) if codes else sorted(
        entries, key=lambda k: (k not in EXAMPLES, not k.endswith('B'), k))
    folder = root / MEDIA
    folder.mkdir(parents=True, exist_ok=True)
    report = dict(total=len(order), extracted=0, reused=0, ready=0, pending=0, issues=[], bytes=0)
    start = time.monotonic()
    with (folder / '.import.lock').open('a') as lock, ThreadPoolExecutor(jobs) as pool:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('Đã có lô nhập QIPEDC đang chạy') from exc
        queued, futures = 0, {}
        while queued < len(order) or futures:
            if shutil.disk_usage(folder).free < RESERVE + jobs * 3 * MAX_VIDEO:
                raise ValueError('Tạm dừng để giữ 2 GiB trống. Chạy lại sau khi có thêm dung lượng.')
            while len(futures) < jobs and queued < len(order):
                code = order[queued]
                futures[pool.submit(_prepare_one, folder, entries[code], ref, refresh)] = code
                queued += 1
            completed, _ = wait(futures, return_when=FIRST_COMPLETED)
            for future in completed:
                code = futures.pop(future)
                try:
                    action, record = future.result()
                    status = 'ready' if (record['coverage']['face'] and not
                                         (folder / f'{code}.exclude').exists()) else 'pending'
                    report[action] += 1
                    report[status] += 1
                    report['bytes'] += record['video_size'] + record['pose_size']
                    detail = f'{action} {status}'
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, http.client.HTTPException) as exc:
                    report['issues'].append(dict(id=code, reason=str(exc)))
                    detail = f'error: {exc}'
                done = report['extracted'] + report['reused'] + len(report['issues'])
                print(f'{done}/{len(order)} {code} {detail} {time.monotonic()-start:.1f}s '
                      f'{report["bytes"]/1024**2:.1f}MiB', file=sys.stderr, flush=True)
    return report
