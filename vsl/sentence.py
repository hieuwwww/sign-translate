"""Closed-domain VSL decoding from a single, unsegmented landmark stream."""

import re
from dataclasses import dataclass, field

import numpy as np

from . import catalog, events, lexicon, motion, pose


# Reference takes for a directional verb. The two ends encode different
# participants. Learn their labels from the dictionary, not from the input.
ROLE_SAMPLES = {'W04056B', 'D0138', 'D0139', 'D0141', 'D0142'}


@dataclass
class Index:
    paths: dict
    words: np.ndarray
    roles: list
    projection: events.Projection | None = field(init=False)

    def __post_init__(self):
        self.projection = events.project(self.words) if self.paths else None


def directional(records):
    """Pair the start of one attested motion with the end of another."""
    results = []
    for a, subject, verb, _, start in records:
        for b, _, predicate, obj, end in records:
            if verb != predicate or subject == obj:
                continue
            text = f'{subject} {verb} {obj}'.capitalize() + '.'
            results.append((text, [a] if a == b else [a, b], start, end))
    return results


def _active_sign(vector: np.ndarray) -> np.ndarray:
    # A resting wrist can cross the word index's .9 cut-off just by switching
    # between the local scale of one clip and the scale of the entire sentence.
    # Trim the same transition band on both sides of the comparison.
    active = vector.copy()
    active[active[..., 2] > .75, 0] = 0
    return active[active[..., 0].any(axis=1)]


def build(rows: list, candidates: list, values: np.ndarray, entries: dict, media: dict) -> Index:
    by_id, words = {}, []
    for candidate, vector in zip(candidates, values):
        if candidate['source'] != 'ViSign':
            continue
        sign = _active_sign(vector)
        if len(sign) >= 4:
            by_id[candidate['id']] = len(words)
            phases = np.linspace(0, len(sign) - 1, motion.STEPS).round().astype(int)
            words.append(sign[phases])
    paths = {}
    for row in rows:
        if row.issues or len(row.labels) < 2:
            continue
        names = [f'{row.signer}:{label}' for label in row.labels]
        if not all(name in by_id for name in names):
            continue
        path = tuple(by_id[name] for name in names)
        options = paths.setdefault(path, {})
        text = re.sub(r'\s+([,.!?;:])', r'\1', ' '.join(row.text.split()))
        text = text[:1].upper() + text[1:]
        options.setdefault(catalog.key(text), dict(text=text, labels=row.labels, references=names,
                                                  method='sequence', source='ViSign'))

    records = []
    for group in entries.values():
        for entry in group:
            code = entry['id']
            if code not in ROLE_SAMPLES or code not in media:
                continue
            clip = media[code]
            subject, verb, obj = entry['word'].partition(' yêu ')
            if not subject or not obj or not verb:
                continue
            try:
                item = pose.decode(lexicon.checked_bytes(clip.binary, clip.pose_digest))
                vector = motion.features(*motion.observations(item))
            except (OSError, ValueError):
                continue
            records.append((code, subject, verb.strip(), obj, vector))
    return Index(paths, np.asarray(words), directional(records))


def _endpoint(query: np.ndarray, reference: np.ndarray) -> float:
    # Five phases around the participant, excluding the lift and the transfer
    # to the other participant (which may differ from this recording).
    scores = []
    for start in range(1, 7):
        cost, union = motion.costs(query[start:start + 5], reference[3:8])
        scores.append(cost.sum() / max(1, union.sum()))
    return min(scores)


def _flexion(vector: np.ndarray) -> np.ndarray | None:
    # These directional recordings use the right hand. Compare the radius of
    # each fingertip with its intermediate joint, independent of wrist motion.
    hand = vector[3:-3, 1]
    seen = hand[hand[:, 0] > 0]
    if len(seen) < len(hand) * .8:
        return None
    radii = np.linalg.norm(seen[:, 3:].reshape(-1, 5, 2, 2), axis=-1)
    return np.median(radii[..., 1] - radii[..., 0], axis=0)


def _extra_travel(vector: np.ndarray) -> float:
    # Use the visible right hand already checked by _flexion. Subtract the
    # direct distance because the two participants can be farther apart than
    # in either reference. Exclude the initial lift and final lowering.
    hand = vector[3:-3, 1]
    wrist = hand[hand[:, 0] > 0, 1:3]
    travel = np.linalg.norm(np.diff(wrist, axis=0), axis=1).sum()
    return float(travel - np.linalg.norm(wrist[-1] - wrist[0]))


def recognize(query: np.ndarray, roles: list) -> list[dict]:
    shape = _flexion(query)
    if shape is None:
        return []
    scores = {}
    for text, refs, start, end in roles:
        first, last = _flexion(start), _flexion(end)
        if first is None or last is None or np.sqrt(np.mean((shape - (first + last) / 2) ** 2)) > .055:
            continue
        a = _endpoint(query, start)
        b = _endpoint(query[::-1], end[::-1])
        score = (a + b) / 2
        if max(a, b) > .36 or score > .30:
            continue
        if text not in scores or score < scores[text][0]:
            scores[text] = score, refs, start, end
    best = sorted(scores, key=lambda text: scores[text][0])
    if not best or len(best) > 1 and scores[best[1]][0] - scores[best[0]][0] < .045:
        return []
    text = best[0]
    _, refs, start, end = scores[text]
    # Allow half a shoulder width of extra motion. A contradictory transfer
    # vetoes the reading; it is not evidence for a different participant.
    if _extra_travel(query) > max(_extra_travel(start), _extra_travel(end)) + .5:
        return []
    return [dict(text=text, source='QIPEDC', method='direction', references=refs, labels=[])]


def feasible(grid: np.ndarray, paths: list[tuple]) -> np.ndarray:
    """Only refine intervals that can participate in a whole affordable path."""
    n, count, _ = grid.shape
    minimum = grid.min(axis=2)
    prefix = np.vstack((np.zeros(count), minimum.cumsum(axis=0))).T
    # Give every interior frame its best phase, but require the two anchors.
    cost = prefix[:, None, :] - prefix[:, :, None]
    cost[:, :-1, :] += (grid[:, :, 0] - minimum).T[:, :, None]
    cost[:, :, 1:] += (grid[:, :, -1] - minimum).T[:, None, :]
    length = np.arange(n + 1) - np.arange(n + 1)[:, None]
    cost[(length < 4) | (cost > .25 * length + 1e-5)] = np.inf
    possible = np.zeros_like(cost, dtype=bool)
    start = np.r_[0., np.full(n, np.inf)]
    for path in paths:
        forward = [start]
        for word in path:
            forward.append((forward[-1][:, None] + cost[word]).min(axis=0))
        suffix = start[::-1]
        for i in reversed(range(len(path))):
            word = path[i]
            tail = cost[word] + suffix
            possible[word] |= forward[i][:, None] + tail <= (.17 + 1e-5) * n
            suffix = tail.min(axis=1)
    return possible


def _segments(query: np.ndarray, words: np.ndarray, paths: list[tuple]) -> np.ndarray:
    """Cost for each possible [start, end) and word. Each sign has its own speed."""
    n = len(query)
    # Compare each observed frame to each reference phase once. Bound peak
    # allocation independently of the length of the input video.
    costs = []
    for i in range(0, n, 12):
        cost, union = motion.costs(query[i:i + 12, None, None], words)
        costs.append(cost.sum(axis=-1) / np.maximum(1, union.sum(axis=-1)))
    grid = np.concatenate(costs)
    possible = feasible(grid, paths)
    segments = np.full((len(words), n + 1, n + 1), np.inf, dtype=np.float32)
    for length in range(4, n - 3):
        ids, starts = np.nonzero(np.diagonal(possible, length, axis1=1, axis2=2))
        if not len(starts):
            continue
        # Anchor both ends so a fragment cannot stand in for a whole sign.
        # Inside, allow a lead or lag of up to 3 of the 24 reference phases.
        # Each observation contributes; phase can hold or advance, never rewind.
        phases = np.linspace(0, motion.STEPS - 1, length).round().astype(int)
        outside = np.abs(phases[:, None] - np.arange(motion.STEPS)) > 3
        score = grid[starts, ids]
        score[:, 1:] = np.inf
        for offset in range(1, length - 1):
            np.minimum.accumulate(score, axis=1, out=score)
            score += grid[starts + offset, ids]
            score[:, outside[offset]] = np.inf
        # A good prefix cannot compensate for an unknown or missing word.
        best = score.min(axis=1) + grid[starts + length - 1, ids, -1]
        segments[ids, starts, starts + length] = np.where(best <= .25 * length, best, np.inf)
    return segments


def match_sequence(query: np.ndarray, index: Index) -> list[dict]:
    query = _active_sign(query)
    if not index.paths or len(query) < 8:
        return []
    paths = events.shortlist(events.bounds(query, index.projection), list(index.paths))
    if not paths:
        return []
    ids = sorted({word for path in paths for word in path})
    position = {word: i for i, word in enumerate(ids)}
    compact = [tuple(position[word] for word in path) for path in paths]
    segments = _segments(query, index.words[ids], compact)
    # Viterbi over the corpus prefix tree: consume the entire active stream,
    # including repeats. Never translate a partial match or choose punctuation
    # from gestures that have several recorded Vietnamese gloss readings.
    n = len(query)
    prefixes = {(): np.r_[0., np.full(n, np.inf)]}
    ranked = []
    for path in paths:
        for k, word in enumerate(path):
            if path[:k + 1] not in prefixes:
                costs = prefixes[path[:k]][:, None] + segments[position[word]]
                prefixes[path[:k + 1]] = costs.min(axis=0)
        score = prefixes[path][n] / n
        if score <= .17:
            ranked.append((score, index.paths[path]))
    ranked.sort(key=lambda item: item[0])
    if not ranked or len(ranked) > 1 and ranked[1][0] - ranked[0][0] < .025:
        return []
    return list(ranked[0][1].values())


def decode(frames: np.ndarray, times: np.ndarray, index: Index) -> list[dict]:
    return decode_track(motion.normalized(frames, times), times, index)


def decode_track(track: np.ndarray, times: np.ndarray, index: Index) -> list[dict]:
    # A pause with captured frames can separate signs. An outage can hide a
    # complete movement; neither branch should infer it by interpolation.
    if len(times) > 1 and np.diff(times).max() > min(.5, (times[-1] - times[0]) / 2):
        raise ValueError('Đoạn ghi bị gián đoạn. Hãy ký lại cả câu.')
    query = motion.resample(track, times, sequence=True)
    if index.roles:
        try:
            gesture = motion.resample(track, times)
        except ValueError:
            # The validated sequence can contain pauses long enough to lose
            # the hands on the fixed 24-phase grid for a single movement.
            pass
        else:
            result = recognize(gesture, index.roles)
            if result:
                return result
    return match_sequence(query, index)
