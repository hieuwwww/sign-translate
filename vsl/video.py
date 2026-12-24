"""Local MP4 inspection and silent previews."""

import json
import math
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

VISIGN_CREDIT = (
    'ViSign-V1 (2026), Hoang Diep Nguyen, Thanh Dat Nguyen, The Hung Nguyen, '
    'Ket Dong Vu, Duc Quan Tran, Dinh Hai Pham, Hoai Nam Vu, CC BY 4.0 '
    '(https://creativecommons.org/licenses/by/4.0/). '
    'Câu và thứ tự nhãn: BichDiep/Parallel-Corpus-Vie-VSL (nghiên cứu và giáo dục).'
)


def duration(path: Path) -> float:
    """Use the video stream's duration, never that of a longer audio track."""
    result = subprocess.run([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-f', 'mov',
        '-select_streams', 'v:0', '-show_entries', 'stream=duration',
        '-of', 'default=nw=1:nk=1', str(path.resolve()),
    ], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError('Không đọc được video MP4')
    seconds = float(result.stdout)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Thời lượng video không hợp lệ')
    return seconds


def _encode(result: dict, path: Path) -> dict:
    inputs = [Path(name).resolve() for name in result['files']]
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-n']
    for file in inputs:
        cmd.extend(['-protocol_whitelist', 'file', '-f', 'mov', '-i', str(file)])

    if result['kind'] == 'continuous':
        start, end = result['sign']
        expected = end - start
        cmd.extend(['-ss', str(start), '-t', str(expected), '-map', '0:v:0'])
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
    actual = duration(path)
    if abs(actual - expected) > 0.08:
        raise ValueError(f'Sai thời lượng video: {actual} s, dự kiến {expected} s')
    return dict(result, attribution=credit, transformation=transformation, duration=actual)


def render(result: dict, output: Path) -> None:
    if result['status'] not in ('preview', 'approved') or result['issues']:
        raise ValueError('Câu chưa đủ điều kiện xuất video')
    if output.suffix.lower() != '.mp4':
        raise ValueError('Đầu ra phải là tệp .mp4')
    sidecar = output.with_suffix('.json')
    for path in (output, sidecar):
        if path.exists():
            raise FileExistsError(f'Đã có tệp {path}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        movie = Path(folder) / 'preview.mp4'
        metadata = Path(folder) / 'source.json'
        evidence = _encode(result, movie)
        metadata.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        # Same-filesystem links publish only finished files and fail if a name is taken.
        os.link(metadata, sidecar)
        try:
            os.link(movie, output)
        except OSError:
            sidecar.unlink(missing_ok=True)
            raise
