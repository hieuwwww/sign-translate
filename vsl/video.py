"""Local MP4 inspection and silent previews."""

import json
import math
import os
import subprocess
from bisect import bisect_left
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

VISIGN_CREDIT = (
    'ViSign-V1 (2026), Hoang Diep Nguyen, Thanh Dat Nguyen, The Hung Nguyen, '
    'Ket Dong Vu, Duc Quan Tran, Dinh Hai Pham, Hoai Nam Vu, CC BY 4.0 '
    '(https://creativecommons.org/licenses/by/4.0/). '
    'Câu và thứ tự nhãn: BichDiep/Parallel-Corpus-Vie-VSL (nghiên cứu và giáo dục).'
)


@dataclass
class VideoInfo:
    seconds: float
    frame_count: int | None
    timestamps: list[float]
    width: int
    height: int


def probe(path: Path, *, decode: bool = False, packets: bool = False) -> VideoInfo:
    """Decode candidate samples; a fast-start MP4 header survives a truncated download."""
    fields = 'stream=duration,nb_frames,time_base,width,height'
    if decode:
        fields += ':frame=best_effort_timestamp'
    elif packets:
        fields += ':packet=pts'
    result = subprocess.run([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-f', 'mov',
        '-select_streams', 'v:0', '-show_entries', fields, '-of', 'json', str(path.resolve()),
    ], capture_output=True, timeout=300 if decode else 30)
    if result.returncode or (decode and result.stderr):
        raise ValueError('Không đọc được video MP4')
    data = json.loads(result.stdout)
    stream, = data.get('streams', [])
    seconds = float(stream.get('duration', 'nan'))
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Thời lượng video không hợp lệ')
    count = int(stream['nb_frames']) if 'nb_frames' in stream else None
    times = []
    if decode or packets:
        # Already verified H.264 assets: presentation order can differ from packet order.
        frames = data.get('frames' if decode else 'packets', [])
        field = 'best_effort_timestamp' if decode else 'pts'
        if not decode:
            frames.sort(key=lambda frame: frame.get(field, 0))
        if not frames or (count is not None and len(frames) != count):
            raise ValueError('Không giải mã đủ khung hình')
        num, den = map(int, stream.get('time_base', '').split('/'))
        if num <= 0 or den <= 0:
            raise ValueError('Sai đơn vị thời gian video')
        for frame in frames:
            if field not in frame:
                raise ValueError('Thiếu mốc khung hình')
            pts = frame[field]
            if not times:
                origin = pts
            t = (pts - origin) * num / den
            if times and t < times[-1]:
                raise ValueError('Mốc khung hình không theo thứ tự')
            times.append(t)
    return VideoInfo(seconds, count, times, stream['width'], stream['height'])


def prepare_clip(source: Path, dest: Path, sign: list[float] | None) -> dict:
    """Select by decoded presentation times, then produce one shared timeline."""
    info = probe(source, decode=True)
    times = info.timestamps
    start, end = sign or (0, info.seconds)
    if not 0 <= start < end <= info.seconds:
        raise ValueError('Mốc ký ngoài video')
    first, stop = bisect_left(times, start), bisect_left(times, end)
    if stop - first < 2:
        raise ValueError('Đoạn ký cần ít nhất hai khung hình')
    step = info.seconds / len(times)
    variable = any(abs(t - i * step) > min(0.001, step / 4) for i, t in enumerate(times))
    filters = f'trim=start_frame={first}:end_frame={stop},setpts=PTS-STARTPTS'
    if variable:
        # The last selected frame can last until a much later source PTS.
        # Bound duplicates on the 30 fps timeline as well as trimming the input.
        filters += f',fps=30,trim=end_frame={round((end - times[first]) * 30)}'
    filters += ',pad=ceil(iw/2)*2:ceil(ih/2)*2'
    proc = subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-n', '-protocol_whitelist', 'file',
        '-f', 'mov', '-i', str(source.resolve()), '-map', '0:v:0', '-vf', filters, '-vsync', '0',
        '-an', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1', '-c:v', 'libx264',
        '-threads', '4', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(dest)], capture_output=True, timeout=300)
    if proc.returncode:
        raise ValueError('Không thể chuẩn hóa đoạn ký: ' + proc.stderr.decode(errors='replace')[-300:])
    actual = probe(dest)
    expected = end - start
    if (not variable and actual.frame_count != stop - first) or abs(actual.seconds - expected) > (
            1/30 if variable else step) + 1e-5:
        raise ValueError('Thời lượng hoặc số khung video sau khi cắt không khớp')
    return dict(frame_range=[first, stop], resampled=variable)


def duration(path: Path) -> float:
    """Use the video stream's duration, never that of a longer audio track."""
    return probe(path).seconds


def _encode(result: dict, path: Path) -> dict:
    inputs = [Path(name).resolve() for name in result['files']]
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-n']
    for file in inputs:
        cmd.extend(['-protocol_whitelist', 'file', '-f', 'mov', '-i', str(file)])

    if result['kind'] == 'continuous':
        start, end = result['sign']
        first, stop = result['frame_range']
        # These indices come from decoded source timestamps, not the nominal FPS.
        trim = f'trim=start_frame={first}:end_frame={stop},setpts=PTS-STARTPTS'
        cmd.extend(['-map', '0:v:0', '-vf', trim, '-vsync', '0'])
        credit = result['source']
        transformation = f'Cắt theo mốc ký [{start}, {end}) giây, bỏ âm thanh, mã hóa H.264.'
    else:
        expected = sum(duration(file) for file in inputs)
        streams = ''.join(f'[{i}:v:0]' for i in range(len(inputs)))
        cmd.extend(['-filter_complex', f'{streams}concat=n={len(inputs)}:v=1:a=0[out]',
                    '-map', '[out]'])
        credit = VISIGN_CREDIT
        transformation = 'Ghép nguyên clip chính diện theo thứ tự nhãn, bỏ âm thanh, mã hóa H.264.'
    cmd.extend(['-an', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1',
                '-c:v', 'libx264', '-threads', '4', '-preset', 'veryfast', '-crf', '18',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(path)])
    proc = subprocess.run(cmd, capture_output=True, timeout=300)
    if proc.returncode:
        raise ValueError('Không thể xuất video: ' + proc.stderr.decode(errors='replace')[-500:])
    actual = probe(path)
    if result['kind'] == 'continuous':
        if actual.frame_count != stop - first:
            raise ValueError('Sai số khung hình trong đoạn ký')
    elif abs(actual.seconds - expected) > 0.08:
        raise ValueError(f'Sai thời lượng video: {actual.seconds} s, dự kiến {expected} s')
    return dict(result, attribution=credit, transformation=transformation, duration=actual.seconds)


def render(result: dict, output: Path) -> None:
    if result['status'] not in ('preview', 'approved') or result['issues']:
        raise ValueError('Câu chưa đủ điều kiện xuất video')
    if output.suffix.lower() != '.mp4':
        raise ValueError('Đầu ra phải là tệp .mp4')
    publish(result, output, _encode)


def _rollback_metadata(sidecar: Path, metadata: Path, original: bytes) -> None:
    # Never unlink a public name after inspecting it: another writer can swap it.
    # Claim the entry atomically, then inspect it in a private recovery directory.
    owner = metadata.stat()
    try:
        if not os.path.samestat(owner, sidecar.lstat()):
            return
    except FileNotFoundError:
        return
    recovery = Path(mkdtemp(prefix='.vsl-recovery-', dir=sidecar.parent))
    held = recovery / sidecar.name
    try:
        try:
            sidecar.rename(held)
        except FileNotFoundError:
            return
        if not os.path.samestat(owner, held.lstat()) or held.read_bytes() != original:
            try:
                os.link(held, sidecar, follow_symlinks=False)
            except OSError as exc:
                raise OSError(f'Không thể khôi phục {sidecar}; bản tranh chấp ở {held}') from exc
        held.unlink()
    finally:
        with suppress(OSError):  # Keep contested entries if restoration failed.
            recovery.rmdir()


def publish(result: dict, output: Path, encode: Callable[[dict, Path], dict]) -> None:
    """Build a preview and provenance together before claiming either final name."""
    sidecar = output.with_suffix('.json')
    for path in (output, sidecar):
        if path.exists() or path.is_symlink():
            raise FileExistsError(f'Đã có tệp {path}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        preview = Path(folder) / ('preview' + output.suffix.lower())
        metadata = Path(folder) / 'source.json'
        evidence = encode(result, preview)
        payload = (json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
        metadata.write_bytes(payload)
        # Same-filesystem links publish only finished files and fail if a name is taken.
        os.link(metadata, sidecar)
        try:
            os.link(preview, output)
        except BaseException:
            # An interrupt can also arrive just after the second link succeeded.
            try:
                published = os.path.samestat(preview.stat(), output.lstat())
            except FileNotFoundError:
                published = False
            if not published:
                _rollback_metadata(sidecar, metadata, payload)
            raise
