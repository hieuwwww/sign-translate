"""Prepare and verify the specific ViSign-v1 members used by the pilot."""

import csv
import io
import os
import zipfile
from hashlib import sha256
from http.client import IncompleteRead
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from zlib import crc32

RESEARCH = Path(__file__).resolve().parents[1] / 'docs' / 'research'
CORPUS = 'https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt'
CORPUS_SHA = 'bef71b58689035dc3a7bd2be2ffedc3c287fa342d570fec8b9f8f5608fc04308'
ARCHIVE = 'https://zenodo.org/api/records/23457803/files/ViSign-v1.zip/content'
ZIP_SIZE = 18_209_623_330
# Central directory and ZIP64 end records only. Its member CRCs verify the cache.
TAIL_SIZE = 6_209_115
TAIL_SHA = '02d924bde53118d55d4ef7abf8394899a00ee3020bdf895abcfcce43291c64d8'


def sequences():
    with (RESEARCH / 'visign-thai-nguyen.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            ids = [int(n) for n in row['dong_corpus'].split('|')]
            yield ids, row['thu_muc_nguoi_ky'], row['thu_tu_thu_muc'].split()


def member(signer: str, label: str) -> str:
    return f'ViSign-v1/{label}/region_03/{signer}/front/{label}_region_03_{signer}.mp4'


def members() -> list[str]:
    return sorted({member(s, label) for _, s, labels in sequences() for label in labels})


class ShortRange(ValueError):
    """A valid 206 response ended before the advertised byte range."""


def fetch_range(start: int, stop: int) -> bytes:
    if not 0 <= start < stop <= ZIP_SIZE or stop - start > 8_000_000:
        raise ValueError('Khoảng đọc ZIP không hợp lệ')
    request = Request(ARCHIVE, headers={
        'Range': f'bytes={start}-{stop - 1}', 'Accept-Encoding': 'identity',
    })
    with urlopen(request, timeout=45) as response:
        expected = f'bytes {start}-{stop - 1}/{ZIP_SIZE}'
        if response.status != 206 or response.headers.get('Content-Range') != expected:
            raise ValueError('Zenodo không trả đúng phần ZIP được yêu cầu')
        data = response.read(stop - start + 1)
    if len(data) < stop - start:
        raise ShortRange(f'Thiếu dữ liệu ZIP: {len(data)}/{stop - start} byte tại {start}')
    if len(data) > stop - start:
        raise ValueError('Sai kích thước phần ZIP tải về')
    return data


def _download_range(start: int, stop: int) -> bytes:
    for _ in range(2):
        try:
            return fetch_range(start, stop)
        except (ShortRange, IncompleteRead):
            continue
    return fetch_range(start, stop)


class ZipWindow(io.BytesIO):
    """Expose a downloaded window at its original offset in the 18 GB ZIP."""

    def __init__(self, data: bytes, start: int):
        super().__init__(data)
        self.start = start

    def load(self, start: int, stop: int) -> None:
        data = _download_range(start, stop)
        super().seek(0)
        self.truncate(0)
        self.write(data)
        self.start = start

    def tell(self):
        return self.start + super().tell()

    def seek(self, offset, whence=os.SEEK_SET):
        if whence == os.SEEK_SET:
            offset -= self.start
        return self.start + super().seek(offset, whence)


def _save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    f = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(f.name)
    try:
        with f:
            f.write(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _pinned(path: Path, digest: str, url: str, download: bool) -> bytes:
    if path.is_file() and path.stat().st_size <= 8_000_000:
        data = path.read_bytes()
        if sha256(data).hexdigest() == digest:
            return data
    if not download:
        raise ValueError(f'Thiếu hoặc sai phiên bản {path.name}. Chạy prepare trước.')
    if url == ARCHIVE:
        data = _download_range(ZIP_SIZE - TAIL_SIZE, ZIP_SIZE)
    else:
        with urlopen(url, timeout=30) as response:
            data = response.read(2_000_000)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Sai mã kiểm tra của {path.name}')
    _save(path, data)
    return data


def sentences(root: Path) -> list[str]:
    data = _pinned(root / 'Vie10k.txt', CORPUS_SHA, CORPUS, False)
    return data.decode('utf-8-sig').splitlines()


def _check(path: Path, info: zipfile.ZipInfo) -> str:
    if not path.is_file():
        return 'missing'
    if path.stat().st_size != info.file_size or crc32(path.read_bytes()) != info.CRC:
        return 'corrupt'
    return ''


def _scan(root: Path, download: bool) -> dict[str, str]:
    tail = _pinned(root / 'ViSign-v1.dir', TAIL_SHA, ARCHIVE, download)
    start = ZIP_SIZE - len(tail)
    state = {}
    with ZipWindow(tail, start) as window, zipfile.ZipFile(window) as archive:
        # End each request at the next local header, including any data descriptor.
        offsets = sorted(i.header_offset for i in archive.infolist())
        ends = dict(zip(offsets, offsets[1:] + [start]))
        for name in members():
            info = archive.getinfo(name)
            target = root / name
            issue = _check(target, info)
            if issue and download:
                begin = info.header_offset
                window.load(begin, ends[begin])
                # The standard ZIP reader checks the local filename and CRC.
                _save(target, archive.read(info))
                issue = _check(target, info)
            state[name] = issue
    return state


def prepare(root: Path) -> dict[str, str]:
    _pinned(root / 'Vie10k.txt', CORPUS_SHA, CORPUS, True)
    return _scan(root, download=True)


def inventory(root: Path) -> dict[str, str]:
    return _scan(root, download=False)
