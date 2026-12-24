"""Local MP4 inspection and silent previews."""

import math
import subprocess
from pathlib import Path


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
