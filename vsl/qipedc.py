"""Offline lookup of exact labels from the pinned QIPEDC dictionary, without media."""

import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from . import catalog

DICTIONARY = 'https://qipedc.moet.gov.vn/dictionary'
CATALOG_SHA = '2d96e436e8e3e290542793ebfbbc657decc014b6c8a59057c4ee89e83a8a50ec'
MAX_BYTES = 2 * 1024 * 1024
CACHE = Path('qipedc/index.json')


def key(text: str) -> str:
    return catalog.key(text.replace('_', ' '))


def lookup_entry(entry: dict) -> dict:
    """Reviewed short labels only. W02144 'má' is the cheek, not the parent."""
    if entry['id'] == 'W02110' and key(entry['word']) == 'má (giống: mẹ)':
        return dict(entry, word='mẹ')
    return entry


def with_aliases(entries: dict) -> dict:
    # Only build the lookup view after matching raw entries to media manifests.
    view = entries.copy()
    for group in entries.values():
        for entry in group:
            alias = lookup_entry(entry)
            if alias is not entry:
                view.setdefault(key(alias['word']), [alias])
    return view


def _records(raw: bytes) -> list[tuple]:
    if len(raw) > MAX_BYTES:
        raise ValueError('Danh mục QIPEDC vượt quá kích thước dự kiến.')
    try:
        rows = json.loads(raw)['data']
        if not isinstance(rows, list):
            raise ValueError
        records, seen = [], set()
        for row in rows:
            code, word, description, tl, kind = (row[k] for k in ('_id', 'word', 'description', 'tl', 'type'))
            if (not re.fullmatch(r'(?:D[0-9]{4,5}|W[0-9]{5,6})[BNT]?', code) or code in seen
                    or not all(isinstance(value, str) for value in (word, description, tl))
                    or not key(word) or type(kind) is not int or kind not in (0, 1, 2)):
                raise ValueError
            seen.add(code)
            records.append((code, word, description, tl, kind))
        # Ignore display hints, JSON formatting and the order of the source rows.
        canonical = json.dumps(sorted(records), ensure_ascii=False, separators=(',', ':')).encode()
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ValueError('Dữ liệu danh mục QIPEDC không hợp lệ.') from exc
    if sha256(canonical).hexdigest() != CATALOG_SHA:
        raise ValueError('Danh mục QIPEDC thiếu mục hoặc khác phiên bản đã ghim.')
    return records


def _index(records: list[tuple], *, all_regions: bool = False) -> dict[str, list[dict]]:
    index = {}
    for code, word, description, tl, kind in sorted(records, key=lambda row: (not row[0].endswith('B'), row[0])):
        if not all_regions and code.endswith(('N', 'T')):
            continue
        entry = dict(id=code, word=word, description=description, tl=tl, type=kind,
                     region=code[-1] if code[-1] in 'BTN' else None)
        index.setdefault(key(word), []).append(entry)
    return index


def load(root: Path, *, all_regions: bool = False) -> dict[str, list[dict]]:
    with (root / CACHE).open('rb') as f:
        return _index(_records(f.read(MAX_BYTES + 1)), all_regions=all_regions)


def prepare(root: Path, source: Path | None = None) -> dict:
    if source is None:
        request = Request(DICTIONARY + '/getAll', data=b'group=20&text=', headers={'Referer': DICTIONARY})
        stream = urlopen(request, timeout=30)
    else:
        stream = source.open('rb')
    with stream:
        raw = stream.read(MAX_BYTES + 1)
    records = _records(raw)
    index = _index(records)
    dest = root / CACHE
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as folder:
        tmp = Path(folder) / dest.name
        tmp.write_bytes(raw)
        tmp.replace(dest)
    return {'total': len(records), 'selected': sum(map(len, index.values())), 'labels': len(index)}
