"""Small, local nearest-example index. Never persist a webcam query."""

import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import catalog, compose, events, lexicon, pairs, pose, qipedc, qmedia

INDEX = 'motion.npz'
INDEX_VERSION = 5  # exclude internal rest and never interpolate across a tracking gap
STEPS = 24
SHAPE = (STEPS, 2, 23)  # presence, wrist xy, 10 finger joints relative to wrist
JOINTS = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20]
MAX_DISTANCE = 0.42  # in shoulder-width units; not a calibrated probability
WORD_CLASSES = {'danh từ', 'động từ', 'tính từ', 'đại từ', 'trạng từ', 'phụ từ', 'giới từ',
                'liên từ', 'kết từ', 'số từ', 'cảm từ', 'từ để hỏi', 'danh từ/động từ', 'danh từ/ động từ'}


def eligible(entry: dict) -> bool:
    entry = qipedc.lookup_entry(entry)
    return (compose.phrase(entry) and len(qipedc.key(entry['word']).split()) <= 2 and
            not any(c in entry['word'] for c in '.,') and entry['tl'].strip().casefold() in WORD_CLASSES)


def observations(item) -> tuple[np.ndarray, np.ndarray]:
    body = item.body
    indices = [11, 12, *range(501, 543)]
    xy = np.ma.getdata(body.data)[:, 0, indices, :2]
    conf = body.confidence[:, 0, indices, None]
    return np.concatenate([xy, conf], axis=-1), np.arange(len(body)) / body.fps


def normalized(frames: np.ndarray, times: np.ndarray) -> np.ndarray:
    """Input is pixel-space left/right shoulders, left hand, right hand. Times in seconds."""
    if (frames.shape != (len(times), 44, 3) or len(times) < 5 or not np.isfinite(frames).all() or
            not np.isfinite(times).all() or not (np.diff(times) > 0).all() or
            (np.abs(frames[:, :, :2]) > 100000).any() or (frames[:, :, 2] < 0).any() or
            (frames[:, :, 2] > 1).any()):
        raise ValueError('Dữ liệu điểm hoặc thời gian không hợp lệ.')
    present = frames[:, :, 2] >= 0.4
    shoulders = present[:, :2].all(axis=1)
    if shoulders.sum() < max(5, len(times) * 0.5):
        raise ValueError('Hãy để cả hai vai trong khung hình và thử lại.')
    anchor = frames[shoulders, :2, :2]
    scale = np.median(np.linalg.norm(anchor[:, 0] - anchor[:, 1], axis=-1))
    if scale < 1:
        raise ValueError('Không xác định được vị trí hai vai.')
    # Remove whole-body sway. The validity mask below discards frames missing a shoulder.
    center = frames[:, :2, :2].mean(axis=1, keepdims=True)
    xy = (frames[:, 2:, :2] - center) / scale
    hands = xy.reshape(-1, 2, 21, 2)
    wrist = hands[:, :, 0]
    valid = present[:, 2:].reshape(-1, 2, 21).all(axis=2) & shoulders[:, None]
    fingers = hands[:, :, JOINTS] - wrist[:, :, None]
    return np.concatenate((valid[..., None], wrist, fingers.reshape(len(times), 2, -1)), axis=2)


def features(frames: np.ndarray, times: np.ndarray, *, sequence: bool = False) -> np.ndarray:
    return resample(normalized(frames, times), times, sequence=sequence)


def _has_motion(samples: np.ndarray, valid: np.ndarray) -> bool:
    # Test before compressing pauses. Two still poses on opposite sides of
    # an occlusion or a lowered wrist are not evidence of a moving hand.
    for hand, seen in enumerate(valid.T):
        edges = np.flatnonzero(np.diff(np.r_[False, seen, False]))
        for start, stop in edges.reshape(-1, 2):
            if stop - start < 2:
                continue
            low, high = np.percentile(samples[start:stop, hand], [10, 90], axis=0)
            span = high - low
            if np.linalg.norm(span[:2]) > .09 or np.mean(span[2:]) > .05:
                return True
            # One moving fingertip can start an event without moving the palm.
            # Require at least two observations at either extreme, even on a
            # short run where the interpolated percentiles can include a spike.
            if stop - start >= 4 and span[2:].max() >= .15:
                joints = np.sort(samples[start:stop, hand, 2:], axis=0)
                if (joints[-2] - joints[1]).max() >= .15:
                    return True
    return False


def resample(track: np.ndarray, times: np.ndarray, *, sequence: bool = False) -> np.ndarray:
    # A captured pause can separate signs. Missing time can hide a whole sign.
    if events.outages(times).size:
        raise ValueError('Đoạn ghi bị gián đoạn. Hãy ký lại cả câu.' if sequence else
                         'Đoạn ghi bị gián đoạn. Hãy ký lại từ đầu.')
    valid = events.active_hands(track, times)
    valid[:, valid.sum(axis=0) < 4] = False
    active = np.flatnonzero(valid.any(axis=1))
    if len(active) < 5:
        raise ValueError('Chưa thấy rõ bàn tay. Hãy đưa tay vào khung và ký lại.')
    samples = track[..., 1:]
    moving = _has_motion(samples, valid)
    if sequence:
        if len(active) < 8:
            raise ValueError('Chưa thấy đủ bàn tay để nhận cả câu. Hãy ký chậm hơn.')
        # The sentence matcher aligns variable-length runs. Keep actual frames
        # and one blank per pause so short peaks on either side survive. Only
        # decimate when the sequence exceeds the matcher's 96-step budget.
        gaps = active[:-1][np.diff(active) > 1] + 1
        indices = np.union1d(active, gaps)
        if len(indices) > 96:
            indices = indices[np.linspace(0, len(indices) - 1, 96).round().astype(int)]
        result = np.where(valid[indices, :, None], track[indices], 0).astype(np.float32)
    else:
        # Interpolate only adjacent observations of the same hand. At a boundary
        # use the measured endpoint if it is nearest, otherwise mark it absent.
        target = np.linspace(times[active[0]], times[active[-1]], STEPS)
        right = np.searchsorted(times, target).clip(1, len(times) - 1)
        left = right - 1
        fraction = ((target - times[left]) / (times[right] - times[left]))[:, None]
        a, b = (1 - fraction) * valid[left], fraction * valid[right]
        weight = a + b
        result = np.zeros(SHAPE, dtype=np.float32)
        result[..., 0] = weight >= .5
        total = samples[left] * a[..., None] + samples[right] * b[..., None]
        np.divide(total, weight[..., None], where=weight[..., None] >= .5, out=result[..., 1:])
    if not moving or result[:, :, 0].sum() < 4:
        raise ValueError('Chưa thấy đủ chuyển động. Hãy ký trọn một câu rồi kết thúc.' if sequence else
                         'Chưa thấy đủ chuyển động. Hãy ký trọn một từ rồi kết thúc.')
    return result


def prepare(root: Path) -> dict:
    index = lexicon.load(root)
    try:
        entries = qipedc.load(root)
    except FileNotFoundError:
        entries = {}
    media = qmedia.load(root, entries)
    references = [(f'{s}:{label}', lexicon._path(root, s, label), digest, True) for (s, label), digest in index.items()]
    references += [(code, root / qmedia.MEDIA / f'{code}.pose', r['pose_sha256'], eligible(r['entry']))
                   for code, r in media.items()]
    references += [('pair:' + r['id'], root / 'pairs' / (r['pose_sha256'] + '.pose'), r['pose_sha256'], False)
                   for r in pairs.load(root)]
    keys, values, skipped = [], [], []
    missing = []
    with TemporaryDirectory(dir=root) as tmp:
        inventory = Path(tmp) / 'signwriting.jsonl'
        with inventory.open('w', encoding='utf-8') as out:
            for name, path, digest, word in references:
                try:
                    item = pose.decode(lexicon.checked_bytes(path, digest))
                    frames, times = observations(item)
                    track = normalized(frames, times)
                    draft = events.draft(track, times)
                    if not draft['fsw']:
                        raise ValueError('Không có sự kiện bàn tay quan sát được.')
                except (OSError, ValueError) as exc:
                    missing.append(dict(id=name, reason=str(exc)))
                    if word:
                        skipped.append(missing[-1])
                    continue
                record = dict(version=1, id=name, pose_sha256=digest, **draft)
                print(json.dumps(record, ensure_ascii=False, allow_nan=False), file=out)
                if word:
                    try:
                        values.append(resample(track, times))
                        keys.append((name, digest))
                    except ValueError as exc:
                        skipped.append(dict(id=name, reason=str(exc)))
        file = Path(tmp) / INDEX
        np.savez_compressed(file, version=INDEX_VERSION, keys=np.asarray(keys, dtype=str).reshape(-1, 2),
                            values=np.asarray(values, dtype=np.float32).reshape(-1, *SHAPE))
        inventory.replace(root / inventory.name)
        file.replace(root / INDEX)
    return dict(usable=len(keys), eligible=len(keys) + len(skipped), qipedc_ready=len(media), skipped=skipped,
                drafts=len(references) - len(missing), missing_drafts=missing)


def load(root: Path, singles: dict, media: dict, entries: dict) -> tuple[list, np.ndarray]:
    """Bind compact features to the current approved recording, never to free-form text."""
    candidates = {}
    for (signer, label), clip in singles.items():
        name = f'{signer}:{label}'
        candidates[name, clip.pose_digest] = dict(id=name, word=label.replace('_', ' ').lower(),
                                                 region=catalog.REGION, source='ViSign', video_id=clip.id)
    for group in entries.values():
        for entry in group:
            code = entry['id']
            if code in media and eligible(entry):
                clip = media[code]
                candidates[code, clip.pose_digest] = dict(id=code, word=qipedc.lookup_entry(entry)['word'], region=entry['region'],
                                                         source='QIPEDC', video_id=clip.id)
    try:
        with np.load(root / INDEX, allow_pickle=False) as cache:
            keys, values = cache['keys'], cache['values']
            if (int(cache['version']) != INDEX_VERSION or keys.shape != (len(values), 2) or
                    values.shape[1:] != SHAPE or values.dtype != np.float32 or not np.isfinite(values).all()):
                raise ValueError('Sai chỉ mục chuyển động')
            valid = [i for i, pair in enumerate(keys) if tuple(pair) in candidates]
            return [candidates[tuple(keys[i])] for i in valid], values[valid]
    except (OSError, ValueError, KeyError, EOFError, TypeError, zipfile.BadZipFile):
        return [], np.empty((0, *SHAPE))


def costs(query: np.ndarray, values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    # Compare normalised trajectories over time. Weight wrist position and
    # hand orientation separately; penalise one-sided measurements explicitly.
    common = (values[..., 0] > 0) & (query[..., 0] > 0)
    union = (values[..., 0] > 0) | (query[..., 0] > 0)
    delta = values[..., 1:] - query[..., 1:]
    wrist = np.linalg.norm(delta[..., :2], axis=-1)
    fingers = np.sqrt(np.mean(delta[..., 2:] ** 2, axis=-1))
    # Detections immediately after an occlusion can flip the estimated palm
    # orientation. Bound a single bad observation, still above the rejection
    # threshold, so it cannot outweigh an entire matched trajectory.
    return np.where(common, np.minimum(wrist + 1.5 * fingers, 0.65), 0.55 * union), union


def _word_scores(query: np.ndarray, values: np.ndarray) -> np.ndarray:
    cost, union = costs(query, values)
    common = (values[..., 0] > 0) & (query[..., 0] > 0)
    # Keep the full-trajectory gate that the pruning bound was derived for.
    distance = cost.sum(axis=(1, 2)) / np.maximum(1, union.sum(axis=(1, 2)))
    accepted = (distance <= MAX_DISTANCE) & (common.sum(axis=(1, 2)) >= 5)
    scores = np.full(len(values), np.inf)
    if not accepted.any():
        return scores

    # Rank the surviving words by the signed core. The first and last four
    # phases often include a lift or release at a different speed.
    phase = np.arange(1, STEPS + 1)
    weight = np.minimum(np.minimum(phase, phase[::-1]), 5)[:, None]
    # Compare index vs little finger (joint and tip xy). A hand seen edge-on
    # can have the same wrist and finger centroid as a palm facing the camera.
    delta = values[accepted, ..., 3:] - query[..., 3:]
    spread = np.sqrt(np.mean((delta[..., 4:8] - delta[..., 16:20]) ** 2, axis=-1))
    ranked = cost[accepted] + np.minimum(spread, .15) * common[accepted]
    scores[accepted] = (ranked * weight).sum(axis=(1, 2)) / (union[accepted] * weight).sum(axis=(1, 2))
    return scores


def suggest(query: np.ndarray, candidates: list, values: np.ndarray,
            projection: events.Projection | None = None) -> list[dict]:
    if projection is not None:
        lower = events.bounds(query, projection, aligned=True)
        possible = np.flatnonzero(lower <= MAX_DISTANCE + 1e-5)
        candidates = [candidates[i] for i in possible]
        values = values[possible]
    scores = _word_scores(query, values)
    result = {}
    for i in np.argsort(scores, kind='stable'):
        if not np.isfinite(scores[i]) or len(result) >= 3:
            break
        row = candidates[i]
        result.setdefault(qipedc.key(row['word']), row)
    return list(result.values())
