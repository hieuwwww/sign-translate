"""Read independently licensed, locally reviewed continuous signing samples."""

import csv
import math
import subprocess
import unicodedata
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .catalog import Candidate, REGION, key
from .video import VideoInfo, probe

FIELDS = {'id', 'source', 'permission', 'rights_ref', 'region', 'signer', 'text', 'file',
          'speech_start', 'speech_end', 'sign_start', 'sign_end', 'review', 'reviewer'}


@dataclass
class Segment(Candidate):
    kind: str = 'continuous'
    permission: str = ''
    rights_ref: str = ''
    reviewer: str = ''
    speech: list[float] | None = None
    sign: list[float] | None = None
    frame_range: list[int] | None = None


def _times(row: dict, name: str, issues: list[str]) -> list[float] | None:
    try:
        start = float(row[name + '_start'])
        end = float(row[name + '_end'])
        if 0 <= start < end and math.isfinite(end):
            return [start, end]
    except ValueError:
        pass
    issues.append(name)
    return None


def _inspect(sample: Segment, base: Path, cache: dict[Path, VideoInfo | None]) -> str:
    # Never open media just because an unreviewed transcript mentions a file.
    if sample.issues:
        return 'unchecked'
    relative = Path(sample.files[0])
    if relative.is_absolute() or relative.suffix.lower() != '.mp4':
        return 'path'
    try:
        video = (base / relative).resolve()
    except (OSError, RuntimeError, ValueError):
        return 'path'
    if not video.is_relative_to(base):
        return 'path'
    if not video.is_file():
        return 'missing'
    sample.files = [str(video)]
    if video not in cache:
        try:
            cache[video] = probe(video, decode=True)
        except (ValueError, subprocess.TimeoutExpired):
            cache[video] = None
    info = cache[video]
    if info is None:
        return 'invalid_video'
    for name, interval in [('speech', sample.speech), ('sign', sample.sign)]:
        if interval[1] > info.seconds:
            sample.issues.append(name)
    if not sample.issues:
        first, stop = (bisect_left(info.timestamps, t) for t in sample.sign)
        if first == stop:
            sample.issues.append('sign')
        else:
            sample.frame_range = [first, stop]
    return 'ok'


def read_news(path: Path, text: str | None = None) -> list[Candidate]:
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file, strict=True)
        if set(reader.fieldnames or []) != FIELDS or len(reader.fieldnames) != len(FIELDS):
            raise ValueError('Sai tiêu đề CSV. Cần các cột: ' + ', '.join(sorted(FIELDS)))
        rows = []
        for row in reader:
            if None in row:
                raise ValueError(f'Dư cột CSV ở dòng {reader.line_num}')
            # Filename spelling is part of the approval: NFC and NFD may be different files.
            rows.append({
                k: (v or '') if k == 'file' else unicodedata.normalize('NFC', (v or '').strip())
                for k, v in row.items()
            })

    counts = Counter(row['id'] for row in rows)
    query = key(text) if text is not None else None
    base = path.resolve().parent
    samples = []
    cache = {}
    for row in rows:
        if query is not None and key(row['text']) != query:
            continue
        issues = [field for field in ('id', 'source', 'rights_ref', 'signer', 'reviewer', 'file')
                  if not row[field]]
        if counts[row['id']] > 1:
            issues.append('duplicate_id')
        if not key(row['text']):
            issues.append('text')
        for field, required in [('region', REGION), ('permission', 'allowed'), ('review', 'approved')]:
            if row[field] != required:
                issues.append(field)
        sample = Segment(
            id=row['id'], text=row['text'], signer=row['signer'], labels=[],
            files=[row['file']], file_status=[], source=row['source'], region=row['region'],
            permission=row['permission'], rights_ref=row['rights_ref'],
            review=row['review'], reviewer=row['reviewer'], issues=issues,
            speech=_times(row, 'speech', issues), sign=_times(row, 'sign', issues),
        )
        status = _inspect(sample, base, cache)
        sample.file_status.append(status)
        if status not in ('ok', 'unchecked'):
            issues.append(status)
        samples.append(sample)
    return samples
