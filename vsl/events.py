"""Motion events and a draft, signer-view projection into Formal SignWriting.

The 2-D tracker cannot establish depth, contact, or facial grammar. Keep
numeric evidence separate from the deliberately small ISWA vocabulary.
"""

import math

import numpy as np


def split(vector: np.ndarray) -> np.ndarray:
    """Start a run at a visibility change, turn, or sufficient hand travel."""
    seen = vector[..., 0] > 0
    delta = np.diff(vector[..., 1:], axis=0)
    delta[~(seen[:-1] & seen[1:])] = 0
    wrist = delta[..., :2]
    travel = np.linalg.norm(wrist, axis=-1)
    flex = np.abs(delta[..., 2:]).max(axis=-1)
    # Integrate small changes too: slow signing must not collapse into a hold.
    distance = np.maximum(travel / .15, flex / .10).max(axis=1)
    boundaries = np.diff(np.floor(np.r_[0., np.cumsum(distance)])) > 0
    boundaries |= (seen[1:] != seen[:-1]).any(axis=1)
    # Look across a short hold at a reversal, ignoring small tracking jitter.
    change = np.vstack([np.zeros((1, 2, 2)), wrist]).cumsum(axis=0)
    before = change - change[np.arange(len(vector)).clip(2) - 2]
    after = change[(np.arange(len(vector)) + 2).clip(max=len(vector) - 1)] - change
    turns = ((before * after).sum(axis=-1) < -.001).any(axis=1)
    boundaries |= (turns[1:] & ~turns[:-1])
    return np.flatnonzero(np.r_[True, boundaries])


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
    starts = split(vector)
    words, seconds = [], []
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
            words.append(f'M{right}x{bottom}' + ''.join(f'{s}{x}x{y}' for s, x, y in symbols))
            seconds.append(float(times[start]))
    return dict(fsw=' '.join(words), times=seconds)
