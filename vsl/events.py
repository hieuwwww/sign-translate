"""Motion events and a draft, signer-view projection into Formal SignWriting.

The 2-D tracker cannot establish depth, contact, or facial grammar. Keep
numeric evidence separate from the deliberately small ISWA vocabulary.
"""

import math
from typing import NamedTuple

import numpy as np


def outages(times: np.ndarray) -> np.ndarray:
    """First frames after a gap over half a second or half the recording."""
    return np.flatnonzero(np.diff(times) > min(.5, (times[-1] - times[0]) / 2)) + 1


def _low_motion(vector: np.ndarray) -> np.ndarray:
    """Entirely low signs need more evidence than dangling or swinging arms."""
    active = np.zeros(vector.shape[:2], dtype=bool)
    for hand, seen in enumerate((vector[..., 0] > 0).T):
        edges = np.flatnonzero(np.diff(np.r_[False, seen, False]))
        for start, stop in edges.reshape(-1, 2):
            if stop - start < 5:
                continue
            low, high = np.percentile(vector[start:stop, hand, 1:], [10, 90], axis=0)
            span = high - low
            if np.linalg.norm(span[:2]) >= .15 and span[2:].mean() > .05:
                active[start:stop, hand] = True
    return active


def _sparse_edge(hand: np.ndarray, times: np.ndarray, seen: np.ndarray, edge: int, step: int) -> int:
    """Keep one more observation on a confirmed lift or release, never fill a gap."""
    outside = np.arange(edge + step, len(times) if step > 0 else -1, step)
    # A tracker can briefly assign the resting wrist to the signing hand.
    # Look for the next raised wrist, not just the next detection.
    raised = np.flatnonzero(seen[outside])
    if not len(raised):
        return edge
    # The outermost wrist can be below the signing area. It corroborates
    # the direction but doesn't go into the draft or the match.
    tail = outside[raised[0]:]
    visible = tail[hand[tail, 0] > 0]
    if len(visible) >= 2:
        indices = [edge, *visible[:2]]
        if np.abs(np.diff(times[indices])).max() <= .21 and (np.diff(hand[indices, 2]) > .09).all():
            return visible[0]
    return edge


def active_hands(vector: np.ndarray, times: np.ndarray) -> np.ndarray:
    """Trim each hand independently within one uninterrupted recording."""
    active = (vector[..., 0] > 0) & (vector[..., 2] < .9)
    if not (active[:-2] & active[1:-1] & active[2:]).any():
        active |= _low_motion(vector)
    observed = times[active.any(axis=1)]
    sparse = len(times) > 1 and np.median(np.diff(times)) >= .06
    for hand, seen in enumerate(active.T):
        # A pair at 15 Hz spans as much time as three frames at 30 Hz.
        # Require actual movement or supporting observations for short runs.
        points = vector[:, hand]
        runs = np.flatnonzero(np.diff(np.r_[False, seen, False])).reshape(-1, 2)
        lengths = runs[:, 1] - runs[:, 0]
        supported = lengths >= 3
        count = seen.sum()
        for i in np.flatnonzero((lengths == 2) | (lengths == 3)):
            start, end = runs[i]
            duration = times[end - 1] - times[start]
            # A brief reacquisition after a long loss can otherwise stretch
            # the whole word to the last detection, even at high frame rates.
            context = (observed >= times[start] - .5) & (observed <= times[end - 1] + .5)
            if (duration < .1 - 1e-9 and count - lengths[i] >= 5 and context.sum() == lengths[i]
                    and np.ptp(points[start:end, 1:3], axis=0).max() < .09):
                supported[i] = False
            elif lengths[i] == 2:
                nearby = (observed >= times[start] - .1) & (observed <= times[end - 1] + .1)
                moving = duration >= .06 and np.abs(points[start + 1, 1:] - points[start, 1:]).max() >= .05
                supported[i] = moving or nearby.sum() >= 3 or count < 8
        sustained = runs[supported]
        if not len(sustained) or count < 3:
            seen[:] = False
            continue
        first, last = sustained[0, 0], sustained[-1, 1] - 1
        if sparse:
            first = _sparse_edge(points, times, seen, first, -1)
            last = _sparse_edge(points, times, seen, last, 1)
        seen[:first] = False
        seen[last + 1:] = False

        # A pause can also separate two signs. Require a low, quiet wrist AND
        # quiet fingers for 200 ms of continuous observations (at least three).
        low = seen & (points[:, 2] >= .6)
        edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
        for start, stop in edges.reshape(-1, 2):
            # A wholly low sign can sweep across the abdomen slowly enough
            # that every short window looks stationary. Check the whole run.
            if start == first and stop == last + 1 and np.ptp(points[start:stop, 1:3], axis=0).max() >= .15:
                continue
            for end in range(start + 2, stop):
                while end - start >= 2 and times[end] - times[start] >= .2 - 1e-9:
                    if np.ptp(points[start:end + 1, 1:], axis=0).max() < .05:
                        seen[start:end + 1] = False
                        break
                    start += 1  # movement at the start may precede a quiet suffix
    return active


def split(vector: np.ndarray) -> np.ndarray:
    """Start a run at a visibility change, turn, or sufficient hand travel."""
    seen = vector[..., 0] > 0
    boundaries = (seen[1:] != seen[:-1]).any(axis=1)
    # Look across a short hold at a reversal, ignoring small tracking jitter.
    wrist = np.diff(vector[..., 1:3], axis=0)
    wrist[~(seen[:-1] & seen[1:])] = 0
    change = np.vstack([np.zeros((1, 2, 2)), wrist]).cumsum(axis=0)
    steps = np.arange(len(vector))
    before = change - change[np.maximum(0, steps - 2)]
    after = change[np.minimum(steps + 2, len(vector) - 1)] - change
    turns = ((before * after).sum(axis=-1) < -.001).any(axis=1)
    boundaries |= turns[1:] & ~turns[:-1]
    # Measure displacement from the last event, not cumulative path length:
    # repeated jitter at a hold must cancel, but a slow sweep must survive.
    points = np.where(seen[..., None], vector[..., 1:], 0).reshape(len(vector), -1)
    starts = [0]
    for i, boundary in enumerate(boundaries, 1):
        if boundary or np.abs(points[i] - points[starts[-1]]).max() >= .15:
            starts.append(i)
    return np.array(starts)


# Extended digits in thumb-to-little order, low bit first. Approximate
# uncommon combinations by their closest supported configuration.
SHAPES = {0: '203', 1: '1f5', 2: '100', 3: '1dc', 4: '1c6', 6: '10e', 7: '11e',
          8: '1ae', 9: '1b8', 10: '1b7', 12: '1b4', 14: '186', 16: '192', 17: '19a',
          18: '1a0', 19: '19c', 20: '1cc', 22: '1a4', 24: '1b0', 26: '1ba', 30: '144', 31: '15a'}


def _rotation(dx: float, dy: float) -> int:
    # Front camera x points to the signer's left. ISWA rotation 0 is up,
    # 2 is left, 4 down, 6 right. The source is not the mirrored preview.
    return round(math.atan2(dx, -dy) * 4 / math.pi) % 8 if dx or dy else 0


def _hand(row, side):
    fingers = row[3:].reshape(5, 2, 2)
    radii = np.linalg.norm(fingers, axis=2)
    extended = (radii[:, 1] - radii[:, 0]) > .045
    mask = int(extended @ np.array([1, 2, 4, 8, 16]))
    shape = SHAPES.get(mask)
    if not shape:
        shape = SHAPES[min(SHAPES, key=lambda key: (mask ^ key).bit_count())]
    index, little = fingers[1, 0], fingers[4, 0]
    if mask == 31 and math.dist(fingers[1, 1], fingers[4, 1]) > .26:
        shape = '14c'
    # Projected winding estimates palm/back; edge-on projection is approximate.
    area = (index[0] * little[1] - index[1] * little[0]) * (1 if side else -1)
    fill = 1 if abs(area) < .005 else (0 if area > 0 else 2)
    rotation = _rotation(*fingers[2, 0])
    if not side:
        rotation = 8 + (-rotation % 8)
    return f'S{shape}{fill}{rotation:x}'


def draft(vector: np.ndarray, times: np.ndarray) -> dict:
    """One FSW sign box per visible event, time in original recording seconds."""
    gaps = outages(times)
    words, seconds = [], []
    # Restart turn detection and arrow endpoints on each continuous recording.
    for run, clock in zip(np.split(vector, gaps), np.split(times, gaps)):
        run = run.copy()
        run[..., 0] = active_hands(run, clock)
        for box, time in _boxes(run, clock):
            words.append(box)
            seconds.append(time)
    return dict(fsw=' '.join(words), times=seconds)


def _boxes(vector: np.ndarray, times: np.ndarray):
    starts = split(vector)
    for start, stop in zip(starts, np.r_[starts[1:], len(vector)]):
        symbols = []
        for side, row in enumerate(vector[start]):
            if not row[0]:
                continue
            x = round(485 - 85 * max(-2., min(2., row[1])))
            y = round(485 + 85 * max(-2., min(2., row[2])))
            symbols.append((_hand(row, side), x, y))
            end = stop if stop < len(vector) and vector[stop, side, 0] else stop - 1
            dx, dy = vector[end, side, 1:3] - row[1:3]
            if math.hypot(dx, dy) >= .065:
                symbols.append((f'S22a{1 - side}{_rotation(dx, dy)}', x + (38 if side else -20), y + 5))
        if symbols:
            # Leave room for the glyphs (coordinates are top-left corners).
            right = max(x + 40 for _, x, _ in symbols)
            bottom = max(y + 40 for _, _, y in symbols)
            yield f'M{right}x{bottom}' + ''.join(f'{s}{x}x{y}' for s, x, y in symbols), float(times[start])


class Projection(NamedTuple):
    seen: np.ndarray
    x: np.ndarray
    y: np.ndarray
    fingers_x: np.ndarray
    fingers_y: np.ndarray


def project(vector: np.ndarray) -> Projection:
    """Compact, continuous counterpart of hand position and orientation."""
    return Projection(vector[..., 0] > 0, vector[..., 1].copy(), vector[..., 2].copy(),
                      vector[..., 3::2].mean(axis=-1), vector[..., 4::2].mean(axis=-1))


def bounds(query: np.ndarray, refs: Projection, *, aligned: bool = False) -> np.ndarray:
    """Optimistic cost of matching each event to each reference phase.

    All frames in an event have the same visibility. Distance to its bounding
    box cannot exceed distance to any member. The norm of the difference of
    two finger centroids / sqrt(2) is at most the RMS joint error (Jensen).
    Expand only the cheap bounds by duration so a word can end inside a hold.
    """
    starts = split(query)
    durations = np.diff(np.r_[starts, len(query)])
    track = project(query)

    def expand(x):
        return np.repeat(x, durations, axis=0) if aligned else x[:, None, None]

    def squared_gap(axis, reference):
        lo = expand(np.minimum.reduceat(axis, starts))
        hi = expand(np.maximum.reduceat(axis, starts))
        return np.square(np.maximum(0, np.maximum(lo - reference, reference - hi)))

    seen = expand(track.seen[starts])
    wrist = np.sqrt(squared_gap(track.x, refs.x) + squared_gap(track.y, refs.y))
    fingers = np.sqrt(squared_gap(track.fingers_x, refs.fingers_x) + squared_gap(track.fingers_y, refs.fingers_y))
    union = seen | refs.seen
    score = np.where(seen & refs.seen, np.minimum(.65, wrist + 1.5 / math.sqrt(2) * fingers), .55 * union)
    if aligned:  # fixed grid for single words, average over all visible hands
        return score.sum(axis=(1, 2)) / np.maximum(1, union.sum(axis=(1, 2)))
    per_phase = (score[..., 0] + score[..., 1]) / (1 + (union[..., 0] & union[..., 1]))
    return np.repeat(per_phase, durations, axis=0)


def shortlist(lower: np.ndarray, paths: list[tuple], limit: float = .17) -> list[tuple]:
    """Viterbi lower bound for whole paths, allowing arbitrary internal phase."""
    n = len(lower)
    cheapest = lower.min(axis=-1)
    cumulative = np.vstack([np.zeros(lower.shape[1]), cheapest.cumsum(axis=0)]).T
    # Anchor first/last to their actual phases as in the detailed matcher.
    first = (lower[:, :, 0] - cheapest).T
    last = (lower[:, :, -1] - cheapest).T
    scores = np.full((len(paths), n + 1), np.inf)
    scores[:, 0] = 0
    keep = np.zeros(len(paths), dtype=bool)
    lengths = np.array([len(p) for p in paths])
    for depth in range(min(n // 4, max(lengths, default=0))):
        active = np.flatnonzero(lengths > depth)
        ids = [paths[i][depth] for i in active]
        # min over start <= end-4 of (previous - prefix[start] + first)
        # plus prefix[end] + last. Repeated labels still need their own span.
        prefix = cumulative[ids]
        starts = scores[active, :-4] - prefix[:, :-4] + first[ids, :-3]
        scores[active, :4] = np.inf
        scores[active, 4:] = np.minimum.accumulate(starts, axis=1) + prefix[:, 4:] + last[ids, 3:]
        keep |= (lengths == depth + 1) & (scores[:, n] <= (limit + 1e-5) * n)
    return [p for p, accepted in zip(paths, keep) if accepted]
