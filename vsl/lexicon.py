"""Build on verified ViSign MP4s; serve from their checked derivatives alone."""

import json
import re
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory

from pose_format import Pose

from . import assets, pose

EXTRACTOR = {name: version(name) for name in ('pose-format', 'mediapipe')}


def keys() -> list[tuple[str, str]]:
    return sorted({(signer, label) for _, signer, labels in assets.sequences() for label in labels})


def _path(root: Path, signer: str, label: str) -> Path:
    return root / 'lexicon' / 'region_03' / signer / f'{label}.pose'


def _metadata(signer: str, label: str, source: str, digest: str) -> dict:
    return dict(member=assets.member(signer, label), archive_index=assets.TAIL_SHA,
                extractor=EXTRACTOR, source_sha256=source, pose_sha256=digest)


def original(root: Path, signer: str, label: str, digest: str) -> tuple[Path, Path, str]:
    binary = _path(root, signer, label)
    record = json.loads(binary.with_suffix('.json').read_bytes())
    if record != _metadata(signer, label, record['source_sha256'], digest):
        raise ValueError('Thông tin nguồn pose đã thay đổi')
    return root / assets.member(signer, label), binary, record['source_sha256']


def checked_bytes(path: Path, digest: str) -> bytes:
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise ValueError('Sai mã kiểm tra pose')
    return payload


def read(root: Path, signer: str, label: str, digest: str) -> Pose:
    return pose.decode(checked_bytes(_path(root, signer, label), digest))


def _cached(root: Path, signer: str, label: str, source: str | None = None) -> tuple[Pose, str]:
    record = json.loads(_path(root, signer, label).with_suffix('.json').read_bytes())
    if not isinstance(record, dict):
        raise ValueError('Sai chỉ mục pose')
    digest = record.get('pose_sha256')
    if source is None:
        source = record.get('source_sha256')
    if (not isinstance(source, str) or not re.fullmatch('[0-9a-f]{64}', source)
            or record != _metadata(signer, label, source, digest)):
        raise ValueError('Nguồn hoặc phiên bản trích pose đã thay đổi')
    return read(root, signer, label, digest), digest


def load(root: Path) -> dict[tuple[str, str], str]:
    """Index usable entries only; runtime paths always come from the pinned mapping."""
    result = {}
    for signer, label in keys():
        try:
            item, digest = _cached(root, signer, label)
            pose.signing_span(item)
        except (OSError, ValueError):
            continue
        result[signer, label] = digest
    return result


def _prepare_one(root: Path, signer: str, label: str, clip: bytes) -> tuple[Pose, str]:
    checksum = sha256(clip).hexdigest()
    try:
        item, _ = _cached(root, signer, label, checksum)
        return item, 'reused'
    except (OSError, ValueError):
        pass

    dest = _path(root, signer, label)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as folder:
        # The detector opens its input by path. Give it only the verified bytes,
        # even if the original MP4 changes between verification and extraction.
        source = Path(folder) / 'clip.mp4'
        source.write_bytes(clip)
        tmp = source.with_suffix('.pose')
        item = pose.extract(source, tmp)
        digest = sha256(tmp.read_bytes()).hexdigest()
        record = _metadata(signer, label, checksum, digest)
        # Publish the index last. Interruption between renames leaves a cache
        # miss, never an unchecked pose, and a retry repairs just this pair.
        index = tmp.with_suffix('.json')
        index.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
        tmp.replace(dest)
        index.replace(dest.with_suffix('.json'))
    return item, 'extracted'


def prepare(root: Path) -> dict:
    entries = {assets.member(*key): key for key in keys()}
    report = dict(extracted=0, reused=0, readable=0, usable=0, issues=[])
    for member, clip, issue in assets.iter_inventory(root):
        signer, label = entries[member]
        try:
            if issue:
                raise ValueError(f'MP4: {issue}')
            item, action = _prepare_one(root, signer, label, clip)
            report[action] += 1
            report['readable'] += 1
            pose.signing_span(item)
            report['usable'] += 1
        except (OSError, ValueError, TimeoutExpired) as exc:
            report['issues'].append(dict(signer=signer, label=label, reason=str(exc)))
    return report
