"""Pinned local VnCoreNLP 1.2. Only the explicit preparation command uses the network."""

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.request import urlopen

from . import assets, rules

BASE = 'https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/62bbc58fe5d113c898eae112656be97dcf50b3a0/'
JAR = 'VnCoreNLP-1.2.jar'
MODELS = {
    JAR: '9e2811cdbc2ddfc71d04be5dc36e185c88dcd1ad4d5d69e4ff2e1369dccf7793',
    'models/wordsegmenter/vi-vocab': '0a47c5b55bbce163029d37730a67b9479740388695c29c106c112b815613eaa5',
    'models/wordsegmenter/wordsegmenter.rdr': '9e62f96bd93e37a24f364238e8d8ae986fa5dad6dbc9f4eae622ab3651b7fa06',
    'models/postagger/vi-tagger': 'a95608a5982db89c11353b451154ec396eccc0ff1f5b22874935ecdf4e0ace01',
    'models/dep/vi-dep.xz': '266e4a3a55d5edd1607d5f036c2f95b70c0a6c80f58b57fd9962677a6ef331b7',
}
TREES = {
    'Vie10k_phantich.txt': '791eb9078a6a2f2614905e56327945c7f4a47e3738ff84a62b15ae6a58181c93',
    'VSL10k_phantich.txt': '34a57832041a032c86d0994ad828921ea4c6d315c5854478c9d688e56a8ff9a3',
}
LOG = logging.getLogger(__name__)


def _valid(path: Path, digest: str) -> bool:
    return path.is_file() and path.stat().st_size <= 32 * 1024**2 and sha256(path.read_bytes()).hexdigest() == digest


def fetch(path: Path, url: str, digest: str) -> None:
    if _valid(path, digest):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        tmp = Path(folder) / path.name
        with urlopen(url, timeout=90) as response:
            tmp.write_bytes(response.read(32 * 1024**2 + 1))
        if not _valid(tmp, digest):
            raise ValueError(f'Sai mã kiểm tra: {path.name}')
        tmp.replace(path)


def prepare(root: Path) -> dict:
    folder = root / 'vncorenlp'
    fetch(folder/'LICENSE.md', BASE+'LICENSE.md', '7abc1ba67c44c6fd1928cd15fdfb42ebffc0714c3bc8e3f0ca6fb5bf287768e0')
    for name, digest in MODELS.items():
        fetch(folder/name, BASE + name, digest)
    corpus = assets.CORPUS.rsplit('/', 1)[0] + '/'
    for name, digest in TREES.items():
        fetch(folder/name, corpus + name, digest)
    result = rules.extract(*((folder/name).read_text(encoding='utf-8-sig').splitlines() for name in TREES))
    dest = folder / 'syntax.json'
    with TemporaryDirectory(dir=folder) as directory:
        tmp = Path(directory) / dest.name
        tmp.write_text(json.dumps(dict(corpus=corpus, **result), ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(dest)
    return dict(model=JAR, candidates=str(dest), **{k: len(v) if isinstance(v, list) else v for k, v in result.items()})


@dataclass(frozen=True)
class Token:
    text: str
    pos: str
    head: int
    rel: str


Analyze = Callable[[str], list[Token]]


def decode(text: str, output: str) -> list[Token]:
    """Accept only one complete dependency tree, indexed from 1 (0 = root)."""
    words = []
    for i, row in enumerate(output.strip().splitlines(), 1):
        fields = row.split('\t')
        if len(fields) != 6 or fields[0] != str(i) or not fields[4].isdecimal():
            return []
        _, word, pos, _, head, rel = fields
        words.append(Token(word.replace('_', ' '), pos, int(head), rel))
    if words and words[-1].pos == 'CH' and words[-1].text in {'.', '?'}:
        words.pop()
    if ' '.join(w.text for w in words) != text.rstrip('.?').rstrip():
        return []
    if sum(w.head == 0 for w in words) != 1:
        return []
    for i, word in enumerate(words, 1):
        if (word.head == 0) != (word.rel == 'root') or word.pos == 'CH':
            return []
        seen = set()
        while i:
            if i in seen or i > len(words):
                return []
            seen.add(i)
            i = words[i-1].head
    return words


def load(root: Path) -> Analyze | None:
    try:
        folder = (root / 'vncorenlp').resolve()
        if not (folder / JAR).exists():
            return None
        if not all(_valid(folder/name, digest) for name, digest in MODELS.items()):
            raise ValueError('Hãy chạy lại prepare-grammar')
        import jdk4py
        import jpype
    except (OSError, ImportError, ValueError) as exc:
        LOG.warning('Không bật được VnCoreNLP: %s', exc)
        return None

    try:
        if not jpype.isJVMStarted():
            jpype.startJVM(str(jdk4py.JAVA_HOME/'lib/server/libjvm.so'), '-Xmx2g', classpath=[str(folder/JAR)])
        # Keep CLI stdout valid JSON. The upstream jar logs startup to stdout.
        jpype.JClass('org.apache.log4j.Logger').getRootLogger().setLevel(jpype.JClass('org.apache.log4j.Level').WARN)
        jpype.JClass('vn.pipeline.Utils').jarDir = str(folder)
        annotation = jpype.JClass('vn.pipeline.Annotation')
        pipeline = jpype.JClass('vn.pipeline.VnCoreNLP')(jpype.JArray(jpype.JString)(['wseg', 'pos', 'parse']))
    except (OSError, RuntimeError, TypeError, ValueError, jpype.JException) as exc:
        LOG.warning('Không bật được VnCoreNLP: %s', exc)
        return None

    lock = Lock()

    def analyze(text: str) -> list[Token]:
        with lock:
            try:
                doc = annotation(text if text.endswith(('.', '?')) else text + '.')
                pipeline.annotate(doc)
                return decode(text, str(doc))
            except jpype.JException:
                LOG.warning('Không phân tích được câu bằng VnCoreNLP')
                return []

    return analyze
