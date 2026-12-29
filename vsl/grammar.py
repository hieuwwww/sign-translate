"""Conservative dependency equivalents of Điệp tables 3.3–3.8 and 3.13."""

import unicodedata
from dataclasses import dataclass

from .rules import NEGATIONS
from .vncorenlp import Analyze, Token

NOUNS = {'N', 'Np', 'Nc', 'Nu', 'Ny', 'P'}
WH = {'ai', 'gì', 'mấy', 'bao nhiêu', 'bao giờ', 'tại sao', 'vì sao', 'đâu', 'nào', 'như thế nào'}
DIGITS = {name: str(i) for i, name in enumerate('một hai ba bốn năm sáu bảy tám chín mười'.split(), 1)}


@dataclass(frozen=True)
class Conversion:
    rule: str
    gloss: str
    order: list[int]  # zero-based syllable offsets in the source, not dictionary or parser indices
    numbers: dict[int, str]


@dataclass(frozen=True)
class _Word(Token):
    index: int  # one-based, like the dependency heads
    start: int

    @property
    def key(self) -> str:
        return self.text.casefold()


def _noun(span: list[_Word], head: int, relation: str) -> list[_Word] | None:
    """Require one nominal head; all modifiers must stay inside this phrase."""
    roots = [w for w in span if w.head == head and w.rel == relation and w.pos in NOUNS]
    if len(roots) != 1:
        return None
    inside = {w.index for w in span}
    for w in span:
        if w != roots[0] and (w.head not in inside or w.rel not in {'nmod', 'det', 'amod'}
                              or w.pos not in NOUNS | {'M', 'L', 'A'}):
            return None
    first = span[0]
    if first.head == roots[0].index and first.rel == 'det':
        if first.pos == 'M' and first.index < first.head:  # 3.4: not an ordinal
            # The parser can tag the minutes in “tám giờ mười lăm” as a noun.
            if roots[0].key == 'giờ' or any(w.pos == 'M' for w in span[1:]):
                return None
            return [*span[1:], first]
        if first.pos == 'L' and first.key in {'những', 'các'}:
            return span[1:]
    return span


def _patterns(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    """Context-bound reductions in table 3.13 and example 1, pp. 54–55."""
    keys = [w.key for w in words]
    if (len(words) == 4 and keys[1:3] == ['tên', 'là'] and root == words[2] and
            words[0].pos in NOUNS and words[1].pos == 'N' and words[3].rel == 'dob'):
        if question and keys[3] == 'gì':
            return 'question', [words[0], words[1], words[3]]
        if not question and words[3].pos == 'Np':
            return 'reduced', [words[0], words[1], words[3]]
    if (question and len(words) == 5 and keys[0] == 'một' and keys[1] in {'năm', 'tuần', 'tháng', 'ngày'}
            and root == words[2] and keys[2:4] == ['có', 'mấy'] and words[4].pos == 'N'):
        return 'question', [words[0], words[1], words[4], words[3]]
    if question:
        return None
    if len(words) == 3 and keys[1] == 'thì' and words[0].rel == 'sub' and root.pos == 'A' and root == words[2]:
        return 'reduced', [words[0], root]
    if (len(words) == 3 and keys[2] == 'tuổi' and words[0].pos in NOUNS and words[1].pos == 'M'
            and words[1].head == 3 and words[1].rel == 'det'):
        return 'number', [words[0], words[2], words[1]]
    if (len(words) == 9 and words[0].pos in {'N', 'Np'} and keys[1:5] == ['nổi tiếng', 'là', 'tỉnh', 'có']
            and words[5].rel == 'dob' and words[6].pos == 'A' and keys[7] == 'nhất' and words[8].pos == 'Np'):
        return 'reduced', [*words[:2], *words[5:]]
    return None


def _predicate(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    left, right = words[:root.index-1], words[root.index:]
    # VnCoreNLP can tag a whole interrogative as a nominal object. These
    # adjuncts have no supported rewrite, even when the final “?” is absent.
    if any(w.key in {'lúc nào', 'thế nào', 'bao lâu'} for w in words):
        return None
    asked = [w for w in words if w.key in WH]
    negatives = [w for w in words if w.key in NEGATIONS]
    if len(asked) != int(question) or len(negatives) > 1 or (question and negatives):
        return None
    if negatives:
        neg = negatives[0]
        if (not left or left[-1] != neg or neg.head != root.index or neg.rel != 'adv'
                or neg.key not in {'không', 'chưa', 'chẳng'} or root.key == 'có'):
            return None
        left.pop()
    # “Vừa” carries recency: all 30 usable parallel rows with this marker retain it.
    if (left and left[-1].key in {'đã', 'đang', 'sẽ'} and left[-1].pos == 'R'
            and left[-1].head == root.index and left[-1].rel == 'adv'):
        left.pop()

    # A question word can be the subject, a modifier or the object itself.
    if asked:
        wh = asked[0]
        if left and wh == left[0] and wh.key in {'tại sao', 'vì sao', 'bao giờ'} and wh.head == root.index:
            left.pop(0)
        elif wh in right and wh.key in {'mấy', 'bao nhiêu'} and wh == right[0] and wh.head > wh.index:
            right.pop(0)
        elif not (left == asked or wh in right and wh == right[-1] and wh.key in {'ai', 'gì', 'nào'}):
            return None

    subject = _noun(left, root.index, 'sub') if left else []
    if subject is None or (not subject and not negatives):
        return None
    verbs = [root]
    if (root.key == 'biết' and len(right) == 1 and right[0].pos == 'V'
            and right[0].rel == 'vmod' and right[0].head == root.index):
        verbs.append(right.pop())
    # In “biết bạn vui”, the parser can attach a second predicate as a
    # modifier of “bạn”. A count or classifier-led object is less ambiguous.
    if (root.key in {'biết', 'nghĩ', 'thấy', 'nghe', 'nói'} and right
            and right[0].pos in {'N', 'Np', 'P'} and any(w.pos == 'A' for w in right[1:])):
        return None
    obj = _noun(right, root.index, 'dob') if right else []
    if obj is None:
        return None
    # 3.7 drops “quả” in “mấy quả táo”. Nc alone can also denote a unit like “ly”.
    if (asked and asked[0].key in {'mấy', 'bao nhiêu'} and len(obj) >= 2
            and obj[0].pos == 'Nc' and obj[0].key in {'quả', 'cái', 'con', 'quyển'}):
        obj = obj[1:]
    body = [w for w in subject + obj if w not in asked]
    rule = 'negative' if negatives else 'question' if asked else 'object' if obj else 'reduced'
    return rule, [*body, *verbs, *negatives, *asked]


def convert(text: str, analyze: Analyze | None) -> Conversion:
    text = ' '.join(unicodedata.normalize('NFC', text).replace('_', ' ').split())
    plain = text[:-1].rstrip() if text.endswith(('.', '?', '!')) else text
    syllables = plain.split()
    original = Conversion('literal', plain, list(range(len(syllables))), {})
    if (not analyze or not 2 <= len(syllables) <= 48 or text.endswith('!')
            or not all(s.isalnum() for s in syllables)):
        return original
    parsed = analyze(text)
    if ' '.join(w.text for w in parsed) != plain:
        return original
    words, start = [], 0
    for i, w in enumerate(parsed, 1):
        words.append(_Word(w.text, w.pos, w.head, w.rel, i, start))
        start += len(w.text.split())
    root = next((w for w in words if w.rel == 'root'), None)
    if not root:
        return original
    question = text.endswith('?')
    match = _patterns(words, root, question)
    if not match and root.pos == 'V' and root.key != 'là':
        match = _predicate(words, root, question)
    if not match and not question and root.pos in NOUNS and words[0].pos == 'M':
        noun = _noun(words, 0, 'root')
        if noun:
            match = 'number', noun
    if not match or match[1] == words:
        return original
    rule, ordered = match
    order = [j for w in ordered for j in range(w.start, w.start + len(w.text.split()))]
    numbers = {w.start: DIGITS[w.key] for w in ordered if w.key in DIGITS and w.pos == 'M'
               and w.rel == 'det' and w.head > w.index}
    return Conversion(rule, ' '.join(w.text for w in ordered), order, numbers)
