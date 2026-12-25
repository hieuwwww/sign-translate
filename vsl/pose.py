"""Extract and join verified ViSign clips in corpus order, without lexical fallback."""

import json
import math
import struct
import subprocess
import sys
import sysconfig
from contextlib import redirect_stdout
from importlib.metadata import distribution, version
from io import BytesIO
from pathlib import Path

import numpy as np
from pose_format import Pose
from pose_format.pose_header import PoseHeader
from pose_format.utils.holistic import holistic_components
from spoken_to_signed.gloss_to_pose import concatenate_poses
from spoken_to_signed.gloss_to_pose.concatenate import active_signing_span

from . import video

MAX_SIGN_SECONDS = 0.8


def _hand_frames(pose: Pose) -> np.ndarray:
    detected = np.zeros(len(pose.body), dtype=bool)
    start = 0
    for component in pose.header.components:
        end = start + len(component.points)
        if component.name in ('LEFT_HAND_LANDMARKS', 'RIGHT_HAND_LANDMARKS'):
            detected |= (pose.body.confidence[:, :, start:end] > 0).any(axis=(1, 2))
        start = end
    return detected


def validate(pose: Pose) -> None:
    body = pose.body
    if not math.isfinite(body.fps) or body.fps <= 0:
        raise ValueError('Tốc độ khung hình không hợp lệ')
    coords = np.ma.getdata(body.data)
    confidence = body.confidence
    if (not len(coords) or coords.shape[1:] != (1, pose.header.total_points(), 3)
            or confidence.shape != coords.shape[:-1]):
        raise ValueError('Pose rỗng hoặc sai cấu trúc')
    if not np.isfinite(confidence).all() or not np.isfinite(coords[confidence > 0]).all():
        raise ValueError('Điểm pose hoặc độ tin cậy không hữu hạn')
    if (confidence < 0).any() or (confidence > 1).any():
        raise ValueError('Độ tin cậy ngoài khoảng [0, 1]')
    if not _hand_frames(pose).any():
        raise ValueError('Không phát hiện bàn tay')


def decode(payload: bytes, expected: Pose | None = None) -> Pose:
    try:
        pose = Pose.read(payload)
    except (TypeError, ValueError, struct.error, IndexError, EOFError, NotImplementedError) as exc:
        raise ValueError(f'Tệp pose không đọc được: {exc}') from exc
    validate(pose)
    # Pose.read accepts trailing bytes. Check the full detector schema on input
    # and the original, reduced skeleton and frame count after stitching.
    if expected is None:
        expected = Pose(PoseHeader(0.2, pose.header.dimensions, holistic_components()), pose.body)
    elif len(pose.body) != len(expected.body):
        raise ValueError('Số khung hình thay đổi khi lưu pose')
    canonical = BytesIO()
    expected.write(canonical)
    if payload != canonical.getvalue():
        raise ValueError('Cấu trúc hoặc dữ liệu tệp pose không khớp')
    return pose


def extract(source: Path, dest: Path) -> Pose:
    # Use the executable from the same environment, even without activating the venv.
    executable = Path(sysconfig.get_path('scripts')) / 'video_to_pose'
    proc = subprocess.run([str(executable), '--format', 'mediapipe', '-i', str(source.resolve()),
                           '-o', str(dest)], capture_output=True, timeout=300)
    if proc.returncode:
        raise ValueError('Không thể trích pose: ' + proc.stderr.decode(errors='replace')[-500:])
    return decode(dest.read_bytes())


def signing_span(item: Pose) -> tuple[int, int]:
    start, end = active_signing_span(item)
    # The stitcher can cut into both outer 30% windows. Require real hand
    # detections in the interior, before it interpolates gaps. Five frames
    # after the duration cap allow two to survive both cuts.
    margin = math.ceil(0.3 * (end - start))
    interior = _hand_frames(item)[start + margin:end - margin]
    if round(MAX_SIGN_SECONDS * item.body.fps) < 5 or np.count_nonzero(interior) < 2:
        raise ValueError('Không đủ khung hình có bàn tay để ghép ký hiệu')
    return start, end


def _frame(pose: Pose) -> None:
    """Fit every visible point with one translation, so the camera never follows a hand."""
    xy = pose.body.data[..., :2]
    visible = np.ma.getdata(xy)[pose.body.confidence > 0]
    low, high = visible.min(axis=0), visible.max(axis=0)
    dimensions = pose.header.dimensions
    size = max(dimensions.width, dimensions.height, math.ceil(max(high - low)) + 32)
    xy += (size - high - low) / 2
    dimensions.width = dimensions.height = size


def stitch(poses: list[Pose], *, spans: list[tuple[int, int]] | None = None) -> Pose:
    if spans is None:
        spans = [signing_span(item) for item in poses]
    joined = concatenate_poses(poses, signing_spans=spans, max_sign_seconds=MAX_SIGN_SECONDS)
    validate(joined)
    _frame(joined)
    return joined


def binary(poses: list[Pose]) -> tuple[bytes, int, float]:
    joined = stitch(poses)
    stream = BytesIO()
    joined.write(stream)
    payload = stream.getvalue()
    checked = decode(payload, joined)
    return payload, len(checked.body), float(checked.body.fps)


def _encode(result: dict, path: Path) -> dict:
    poses = []
    spans = []
    for idx, (label, source) in enumerate(zip(result['labels'], result['files'], strict=True)):
        try:
            pose = extract(Path(source), path.parent / f'{idx}.pose')
            spans.append(signing_span(pose))
            poses.append(pose)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            raise ValueError(f'{label}: {exc}') from exc

    try:
        # The library prints progress. Keep stdout a single JSON document for CLI clients.
        with redirect_stdout(sys.stderr):
            joined = stitch(poses, spans=spans)
        with path.open('wb') as stream:
            joined.write(stream)
        checked = decode(path.read_bytes(), joined)
    except (OSError, ValueError, IndexError, ArithmeticError, struct.error) as exc:
        raise ValueError(f'Lỗi ghép pose: {exc}') from exc

    versions = {name: version(name) for name in ('pose-format', 'mediapipe', 'spoken-to-signed')}
    source = distribution('spoken-to-signed').read_text('direct_url.json')
    if source:
        versions['spoken-to-signed-commit'] = json.loads(source).get('vcs_info', {}).get('commit_id')
    return dict(result, attribution=video.VISIGN_CREDIT, versions=versions,
                transformation='Trích MediaPipe từng clip; chuẩn hóa, cắt và ghép mượt bằng '
                               'spoken-to-signed; căn toàn bộ chuyển động trong một khung vuông.',
                frames=len(checked.body.data), fps=checked.body.fps)


def render(result: dict, output: Path) -> None:
    if result['status'] != 'preview' or result['kind'] != 'isolated' or result['issues']:
        raise ValueError('Chỉ xuất pose từ chuỗi ký hiệu rời đủ clip')
    if output.suffix != '.pose':
        raise ValueError('Đầu ra phải là tệp .pose')
    video.publish(result, output, _encode)
