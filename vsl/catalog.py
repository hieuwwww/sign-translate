"""Exact sentence lookup and the review queue share the same evidence."""

import csv
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from . import assets

REGION = 'Thái Nguyên'
VISIGN = 'https://zenodo.org/records/23457803'


def key(text: str) -> str:
    text = ' '.join(unicodedata.normalize('NFC', text).casefold().split())
    text = re.sub(r' +([,.!?;:])', r'\1', text)
    return re.sub(r'(?<!\.)\.$', '', text)


@dataclass
class Candidate:
    id: int | str
    text: str
    signer: str
    labels: list[str]
    files: list[str]
    file_status: list[str]
    issues: list[str]
    kind: str = 'isolated'
    source: str = VISIGN
    region: str = REGION
    review: str = 'unreviewed'


def isolated(root: Path, sentences: list[str], inventory: dict[str, str] | None) -> list[Candidate]:
    """An explicit None selects the linguistic mapping alone, without checking MP4s."""
    rows = []
    for ids, signer, labels in assets.sequences():
        paths = [assets.member(signer, label) for label in labels]
        statuses = (['unchecked'] * len(paths) if inventory is None else
                    [inventory.get(path, 'missing') or 'ok' for path in paths])
        files = [str(root / path) for path in paths]
        for index in ids:
            issues = [f'{label}: {status}' for label, status in zip(labels, statuses)
                      if inventory is not None and status != 'ok']
            if index == 4202:
                issues.append('quarantined: câu nguồn không khớp nghĩa chuỗi ký hiệu')
            rows.append(Candidate(index, sentences[index - 1], signer, labels, files,
                                  statuses, issues))
    return rows


def lookup(candidates: list[Candidate], text: str) -> dict:
    query = key(text)
    matches = [row for row in candidates if query and key(row.text) == query]
    if not matches:
        return {'query': text, 'status': 'not_found'}
    ready = [row for row in matches if not row.issues]
    if not ready:
        return {'query': text, 'status': 'blocked', 'ids': [row.id for row in matches],
                'issues': sorted({issue for row in matches for issue in row.issues})}

    segments = [row for row in ready if row.kind == 'continuous']
    ready = segments or ready
    ids = [row.id for row in ready]
    first = ready[0]
    if len(segments) > 1 or any(row.files != first.files for row in ready):
        return {'query': text, 'status': 'ambiguous', 'ids': ids}
    result = asdict(first)
    del result['id']
    result.update(query=text, ids=ids)
    if segments:
        result['status'] = 'approved'
    else:
        result.update(status='preview', corpus=assets.CORPUS,
                      warning='Ghép từ các ký hiệu rời, chưa được duyệt nghĩa cả câu.')
    return result


def resolve(rows: list[Candidate], text: str) -> dict:
    """Resolve meaning without looking at which derivatives happen to exist."""
    match = lookup(rows, text)
    if match['status'] != 'not_found':
        return {**match, 'kind': 'sentence'}

    query = key(text)
    variants = {(row.signer, label) for row in rows for label in row.labels
                if query in (key(label), key(label.replace('_', ' ')))}
    if not variants:
        return match
    signer, label = min(variants, key=lambda pair: (pair[0] != 'S010', pair))
    return dict(status='preview', kind='label', ids=[], signer=signer, labels=[label], region=REGION)


def priorities() -> list[dict]:
    with (assets.RESEARCH / 'vsl-news-gaps.csv').open(encoding='utf-8-sig', newline='') as f:
        items = [{'label': row['nhan'], 'sentences': int(row['tn_chi_thieu_nguon_rieng']),
                  'htv_rows': int(row['htv_tong'])} for row in csv.DictReader(f)]
    return sorted(items, key=lambda item: -item['sentences'])


def report(candidates: list[Candidate]) -> dict:
    corpus = [row for row in candidates if row.kind == 'isolated']
    valid = {path for row in corpus for path, status in zip(row.files, row.file_status)
             if status == 'ok'}
    summary = {
        'corpus_rows': len(corpus),
        'sequences': len({tuple(row.files) for row in corpus}),
        'valid_clips': len(valid),
        'blocked_rows': sum(bool(row.issues) for row in candidates),
        'segment_rows': len(candidates) - len(corpus),
        'valid_segments': sum(row.kind == 'continuous' and not row.issues for row in candidates),
    }
    return {'summary': summary, 'queue': [asdict(row) for row in candidates],
            'priorities': priorities()}
