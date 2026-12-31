"""Conservative dependency equivalents of Điệp tables 1.1, 3.3–3.8 and 3.13."""

import re
import unicodedata
from dataclasses import dataclass, replace

from .rules import NEGATIONS
from .vncorenlp import Analyze, Token

NOUNS = {'N', 'Np', 'Nc', 'Nu', 'Ny', 'P'}
WH = {'ai', 'gì', 'mấy', 'bao nhiêu', 'bao giờ', 'tại sao', 'vì sao', 'đâu', 'nào', 'như thế nào'}
DIGITS = {name: str(i) for i, name in enumerate('một hai ba bốn năm sáu bảy tám chín mười'.split(), 1)}

# A tmp edge alone is insufficient: VnCoreNLP also uses it for questions,
# subordinate clauses and even non-temporal nouns. Match whole phrases only.
_COUNT = r'(?:\d+|' + '|'.join(DIGITS) + ')'
_DAYPART = r'(?:sáng|trưa|chiều|tối|đêm)'
_DAY = r'(?:hôm (?:qua|nay|kia|trước)|ngày (?:mai|kia|mốt))'
_WEEKDAY = r'(?:thứ (?:hai|ba|tư|năm|sáu|bảy|[2-7])|chủ nhật)'
_TIME = re.compile(
    r'(?<!\S)(?:vào )?(?:'
    rf'(?P<weekday>(?:(?:hôm|ngày|(?:buổi )?{_DAYPART}) )?{_WEEKDAY} tuần (?:trước|sau|tới|này))|'
    rf'(?:(?:buổi|hồi) )?{_DAYPART} (?:{_DAY}|qua|nay|mai)|(?:buổi|hồi) {_DAYPART}|'
    rf'{_DAY}|ngày hôm (?:qua|nay|kia|trước)|mai|bây giờ|hiện giờ|lúc nãy|'
    rf'(?:(?P<count>{_COUNT}) )?(?:ngày|tuần|tháng|năm) (?:trước|sau|tới)|(?:tuần|tháng|năm) này|năm (?:ngoái|nay)|'
    rf'(?:mỗi|hằng|hàng) (?:ngày|tuần|tháng|năm|(?:buổi )?{_DAYPART})|'
    rf'(?P<clock>(?:lúc )?(?P<hour>{_COUNT}) giờ(?: {_DAYPART})?))(?!\S)')
_DATED_NOUNS = {'vé', 'lịch', 'báo', 'tin', 'tin tức', 'bản tin', 'kế hoạch', 'thời tiết',
                'bữa', 'lớp', 'lớp học', 'thông báo'}
_ROLES = {'lớp trưởng', 'đội trưởng', 'trưởng nhóm', 'giáo viên', 'học sinh', 'bác sĩ'}
_QUESTION_TIMES = {'giờ', 'lúc', 'khi', 'buổi', 'hôm', 'ngày', 'tuần', 'tháng', 'năm'}
# E/mnr → N/pob also describes comparisons and materials. Require a compatible
# action and a complete means, independently of the parser's word boundaries.
_MEANS = (
    ({'đi', 'đến', 'về', 'tới', 'di chuyển', 'du lịch'},
     {'xe', 'xe đạp', 'xe máy', 'xe buýt', 'ô tô', 'ôtô', 'tàu', 'tàu hỏa', 'tàu hoả', 'thuyền', 'máy bay'}),
    ({'viết', 'vẽ', 'ghi', 'tô', 'ký', 'kí'}, {'bút', 'bút chì', 'bút bi', 'bút máy', 'bút mực', 'phấn', 'cọ', 'tay'}),
    ({'học', 'viết', 'vẽ', 'làm việc', 'gõ'}, {'máy tính', 'máy tính bảng', 'điện thoại', 'bàn phím'}),
    ({'cắt', 'gọt', 'thái'}, {'dao', 'kéo'}),
    ({'ăn', 'gắp'}, {'đũa', 'thìa', 'muỗng', 'dĩa', 'nĩa', 'tay'}),
    ({'trả', 'mua', 'thanh toán'}, {'tiền', 'tiền mặt', 'thẻ', 'thẻ tín dụng'}),
    ({'nói', 'kể', 'truyền', 'lan truyền'}, {'miệng', 'lời nói'}),
)


@dataclass(frozen=True)
class Conversion:
    rule: str
    gloss: str
    order: list[int]  # zero-based syllable offsets in the source, not dictionary or parser indices
    numbers: dict[int, str]
    syllables: list[str]  # exact input to sign lookup, including any unrecognized punctuation
    words: list[str]  # original lexical units, before any reduction or movement
    comparisons: frozenset[int] = frozenset()  # offsets that can take the equality sign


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
    # A terminal possessive, not a free deletion of “của”. The owner must
    # be one complete noun/pronoun, attached through this exact preposition.
    if len(span) >= 3 and span[-2].key == 'của':
        link, owner = span[-2:]
        if (link.pos == 'E' and link.rel == 'nmod' and link.head == roots[0].index
                and owner.rel == 'pob' and owner.head == link.index and owner.pos in {'N', 'Np', 'P'}
                and owner.key not in WH | NEGATIONS and not any(w.pos == 'M' for w in span)):
            base = _noun(span[:-2], head, relation)
            return [*base, owner] if base else None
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


def _nominal(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    """Identity, possession and age (3.3, 3.7, 3.13; corpus 23, 77, 83, 2373)."""
    if len(words) < 3 or any(w.key in NEGATIONS for w in words):
        return None
    asked = [w for w in words if w.key in WH]
    if len(asked) != int(question):
        return None
    if root.pos in NOUNS:
        count, unit = words[-2:]
        if (unit.key == 'tuổi' and unit.head == root.index and unit.rel in {'nmod', 'prd'}
                and count.head == unit.index and count.rel in {'nmod', 'det'}
                and (count.key in {'mấy', 'bao nhiêu'} if question else count.pos == 'M')):
            who = _noun(words[:-2], 0, 'root')
            if who:
                return 'question' if question else 'number', [*who, unit, count]
        if not question and any(w.key == 'của' for w in words):
            phrase = _noun(words, 0, 'root')
            if phrase:
                return 'reduced', phrase
        return None
    if root.key != 'là' or root.pos != 'V':
        return None
    pivot = words.index(root)  # original dependency indices survive time extraction
    left, right = words[:pivot], words[pivot+1:]
    if len(left) == 1 and left[0].key in {'bây giờ', 'hiện giờ'} and len(right) == 2 and right[1].key == 'giờ':
        if question and right[0].key == 'mấy':
            return 'question', [*left, right[1], right[0]]
        if not question and right[0].pos == 'M':
            return 'reduced', [*left, *right]
        return None
    # Do not absorb a potential adjunct into a noun before _time checks its
    # attachment. A date can itself be the subject ("Hôm nay là ngày gì?").
    for span in (right, left if len(left) > 1 and not question else []):
        if _TIME.search(' '.join(w.key if w.pos != 'Np' else '_' for w in span)):
            return None
    # “là một học sinh”: indefinite article, not a request to count pupils.
    if (len(right) >= 2 and right[0].key == 'một' and right[0].rel == 'det'
            and right[0].head == right[1].index and right[1].pos == 'N'):
        article, right = [replace(right[0], pos='L')], right[1:]
    else:
        article = []
    if any(w.pos == 'M' for w in left + right):
        return None
    subject = _noun(left, root.index, 'sub')
    description = _noun(right, root.index, 'dob')
    if len(right) == 1 and right[0].key in _ROLES and right[0].rel == 'vmod':
        description = _noun(right, root.index, 'vmod')
    if not subject or not description:
        return None
    if not question:
        return 'reduced', [*subject, *article, *description]
    if subject == asked and asked[0].key == 'ai':
        return 'question', [*article, *description, *subject]
    if description[-1] == asked[0] and asked[0].key in {'ai', 'gì', 'nào'}:
        return 'question', [*subject, *article, *description]
    return None


def _quantity(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    """Whole → unit → amount. A calendar unit is not a time adjunct here."""
    if root.key != 'có' or root.pos != 'V' or root.index != len(words) - 2 or root.index < 2:
        return None
    whole, amount, unit = words[:-3], words[-2], words[-1]
    if (amount.head != unit.index or amount.rel not in {'det', 'nmod'} or unit.head != root.index
            or unit.rel not in {'dob', 'tmp'} or unit.pos not in {'N', 'Nu'}
            or any(w.key in NEGATIONS | WH for w in whole)):
        return None
    if question:
        if amount.key not in {'mấy', 'bao nhiêu'}:
            return None
    elif amount.pos != 'M':
        return None
    calendar = {'năm': {'tháng', 'mùa', 'tuần', 'ngày'}, 'tháng': {'tuần', 'ngày'},
                'tuần': {'ngày'}, 'ngày': {'giờ'}, 'giờ': {'phút'}, 'phút': {'giây'}}
    if (len(whole) == 2 and whole[0].key in {'một', '1'} and whole[0].head == whole[1].index
            and whole[1].head == root.index and whole[1].rel in {'sub', 'tmp'}
            and unit.key in calendar.get(whole[1].key, set())):
        subject = whole
    elif ((whole[0].key in {'nhà', 'gia đình', 'lớp', 'lớp học'} and unit.key in {'người', 'học sinh'})
          or (whole[0].key in {'nhà', 'trường', 'trường học', 'tòa nhà'} and unit.key == 'tầng')
          or (whole[0].key == 'miền' and unit.key == 'mùa')):
        subject = _noun(whole, root.index, 'sub')
    else:
        return None
    if subject:
        return 'question' if question else 'number', [*subject, unit, amount]
    return None


def _patterns(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    """Context-bound reductions in table 3.13 and example 1, pp. 54–55."""
    keys = [w.key for w in words]
    if (len(words) == 4 and keys[1:3] == ['tên', 'là'] and root == words[2] and
            words[0].pos in NOUNS and words[1].pos == 'N' and words[3].rel == 'dob'):
        if question and keys[3] == 'gì':
            return 'question', [words[0], words[1], words[3]]
        if not question and words[3].pos == 'Np':
            return 'reduced', [words[0], words[1], words[3]]
    if root.key == 'có':
        return _quantity(words, root, question)
    if root.key == 'là' or root.pos in NOUNS:
        nominal = _nominal(words, root, question)
        if nominal:
            return nominal
    if question:
        return None
    if len(words) == 3 and keys[1] == 'thì' and words[0].rel == 'sub' and root.pos == 'A' and root == words[2]:
        return 'reduced', [words[0], root]
    if (len(words) == 9 and words[0].pos in {'N', 'Np'} and keys[1:5] == ['nổi tiếng', 'là', 'tỉnh', 'có']
            and words[5].rel == 'dob' and words[6].pos == 'A' and keys[7] == 'nhất' and words[8].pos == 'Np'):
        return 'reduced', [*words[:2], *words[5:]]
    return None


def _coordinated(span: list[_Word]) -> bool:
    if len(span) != 3:
        return False
    left, link, right = span
    return (left.pos in NOUNS and right.pos in NOUNS and link.key == 'và' and link.pos == 'Cc'
            and link.head == left.index and ((link.rel == 'coord' and right.rel == 'conj' and right.head == link.index)
            or (left.rel == 'sub' and link.rel == right.rel == 'nmod' and right.head == left.index)))


def _comparison(left: _Word, link: _Word, right: _Word, root: _Word) -> bool:
    """Positive evidence for equality, not merely a failed instrument rule."""
    if (link == root and link.pos in {'A', 'E'}) or (link.pos == 'E' and left.pos == right.pos == 'M'):
        return True
    if link.pos != 'E' or right.head != link.index or right.rel != 'pob':
        return False
    if link.rel == 'amod' and root.pos == 'A':
        return True
    # Relative ability compared to a person. Do not guess for other N/pob
    # complements: they can also be media, materials or unknown instruments.
    titles = {'anh', 'chị', 'em', 'ông', 'bà', 'bố', 'mẹ', 'cha', 'bạn', 'thầy', 'cô'}
    return (link.rel == 'mnr' and link.head == root.index and root.pos == 'V' and
            (right.key in _ROLES or right.key.split()[0] in titles or right.key in {'tôi', 'họ', 'chúng tôi'}))


def _instrument(span: list[_Word], root: _Word, before: list[_Word]) -> list[_Word] | None:
    """An instrument is not the direct object (1.1). Keep it after the verb."""
    link, *tools = span
    if (link.pos != 'E' or link.rel != 'mnr' or not tools or tools[0].pos != 'N'
            or tools[0].rel != 'pob' or tools[0].head != link.index
            or not (link.head == root.index or any(w.index == link.head and w.head == root.index
                                                    and w.rel in {'dob', 'vmod'} for w in before))):
        return None
    means = {tool for actions, group in _MEANS if root.key in actions for tool in group}
    if _coordinated(tools):
        return [tools[0], tools[2]] if {tools[0].key, tools[2].key} <= means else None
    if (' '.join(w.key for w in tools) in means and
            all(w.rel == 'nmod' and w.head == tools[0].index and w.pos in {'N', 'A'} for w in tools[1:])):
        return tools
    return None


def _links(words: list[_Word], root: _Word, question: bool) -> list[_Word] | None:
    """Table 1.1: shorten only the attested relation, not every occurrence of a spelling."""
    if any(w.key in NEGATIONS | WH for w in words):
        return None
    for i, link in enumerate(words[1:-1], 1):
        left, right = words[i-1], words[i+1]
        if question:
            # Alternative question with repeated predicate, not habitual “hay” or bare A-or-B.
            if (link.key == 'hay' and link.pos in {'C', 'Cc'} and link.rel == 'coord' and link.head == root.index
                    and right.key == root.key and right.pos == root.pos == 'V' and right.rel == 'conj'
                    and right.head == link.index and left.rel == 'dob' and left.head == root.index
                    and any(w.rel == 'dob' and w.head == right.index for w in words[i+2:])):
                return words[:i] + words[i+1:]
            continue
        if link.key == 'và' and _coordinated(words[i-1:i+2]) and left.rel in {'sub', 'dob'} and left.head == root.index:
            return words[:i] + words[i+1:]
        if link.key == 'của' and link.pos == 'E' and link.rel == 'nmod':
            if (root.pos in NOUNS and link.head == root.index and right.pos in NOUNS and right.rel == 'pob'
                    and right.head == link.index and len(words) > i+2):
                return words[:i] + words[i+1:]
            # Coordinated activities used as a nominal subject of “là … của …”.
            if (i == 5 and root == words[0] and root.pos == 'V' and words[1].key == 'và'
                    and words[1].rel == 'coord' and words[1].head == root.index and words[2].rel == 'conj'
                    and words[2].head == words[1].index and words[2].pos == 'V' and words[3].key == 'là'
                    and left.pos == 'N' and link.head == left.index and _noun(words[i+1:], link.index, 'pob')):
                return [root, *words[2:i], *words[i+1:]]
        recipient = right.pos == 'P' or right.key in {'anh', 'chị', 'em', 'ông', 'bà', 'bạn', 'mẹ', 'bố'}
        if not recipient or right.head != link.index or root.pos != 'V' or link.head != root.index:
            continue
        # VnCoreNLP tags benefactive “hộ” as N. Require a separate classified object.
        if (link.key == 'hộ' and left == root and link.rel in {'dob', 'vmod'} and right.rel == 'nmod'
                and len(words) > i+3 and words[i+2].pos == 'Nc' and words[i+3].head == words[i+2].index):
            return words[:i] + words[i+1:]
        if (link.key == 'giúp' and link.rel == 'vmod' and right.rel == 'dob' and left.rel == 'dob'
                and left.head == root.index and left.pos == 'N' and left.key not in {'anh', 'chị', 'em', 'bạn'}):
            return words[:i] + words[i+1:]
    return None


def _linked_clause(words: list[_Word], root: _Word, question: bool) -> list[_Word] | None:
    shortened = _links(words, root, question)
    if not shortened or question or root.pos != 'V':
        return shortened
    # A terminal instrument can coexist with an independent link. Reuse the
    # original dependency indices even after dropping “và” or a time phrase.
    start = shortened.index(root) + 1
    for i in range(start, len(shortened)):
        if shortened[i].key == 'bằng':
            tools = _instrument(shortened[i:], root, shortened[start:i])
            return shortened[:i] + tools if tools else shortened
    return shortened


def _predicate(words: list[_Word], root: _Word, question: bool) -> tuple[str, list[_Word]] | None:
    pivot = words.index(root)  # dependency indices still include the time phrase
    left, right = words[:pivot], words[pivot+1:]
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
                or neg.key not in {'không', 'chưa', 'chẳng'} or root.key in {'có', 'phải'}):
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
        elif len(right) > 2 and wh == right[-1] and wh.key == 'nào' and right[-2].key in _QUESTION_TIMES:
            # “uống nước ngày nào?” asks about the time, not the water.
            time = right[-2]
            if (time.rel not in {'tmp', 'nmod'} or wh.head not in {time.index, time.head}
                    or any(w.key in _DATED_NOUNS for w in right[:-2])):
                return None
            right, asked = right[:-2], right[-2:]
        elif not (left == asked or wh in right and wh == right[-1] and wh.key in {'ai', 'gì', 'nào'}):
            return None

    tools = []
    link = next((i for i, w in enumerate(right) if w.key == 'bằng'), None)
    if link is not None and not question:
        tools = _instrument(right[link:], root, right[:link])
        if not tools:
            return None
        right = right[:link]
    subject = _noun(left, root.index, 'sub') if left else []
    if subject is None or (not subject and not negatives and not tools):
        return None
    verbs = [root]
    if (len(right) == 1 and right[0].pos == 'V'
            and (root.key == 'biết' or root.key == 'đi' and right[0].key in {'học', 'làm', 'chơi', 'bơi', 'du lịch'})
            and right[0].rel == 'vmod' and right[0].head == root.index):
        verbs.append(right.pop())
    if (root.key in {'ở', 'đi', 'đến', 'về'} and not asked and not negatives and len(right) == 1
            and right[0].rel == 'loc' and right[0].head == root.index and right[0].pos in {'N', 'Np'}):
        return 'reduced', [*subject, root, *right, *tools]
    # In “biết bạn vui”, the parser can attach a second predicate as a
    # modifier of “bạn”. A count or classifier-led object is less ambiguous.
    if (root.key in {'biết', 'nghĩ', 'thấy', 'nghe', 'nói'} and right
            and right[0].pos in {'N', 'Np', 'P'} and any(w.pos == 'A' for w in right[1:])):
        return None
    obj = _noun(right, root.index, 'dob') if right else []
    if obj is None:
        return None
    # Non-action possession (456, 547, 548) and a grade/course label
    # (10, 11, 16) differ from a verb acting on a counted object (3.6).
    if root.key == 'có' and not asked and not any(w.pos == 'M' or w.key == 'vài' for w in right):
        return 'reduced', [*subject, root, *obj]
    # The parser reads “năm” as a year even in a grade label. Only correct
    # the complete object; “lớp năm trước” and “lớp năm 2025” are ambiguous.
    if root.key == 'học' and len(right) >= 2 and right[0].key == 'lớp' and right[1].key == 'năm':
        grade = right[1]
        if len(right) != 2 or grade.head != right[0].index or negatives or asked:
            return None
        if grade.pos == 'N' and grade.rel == 'nmod':
            obj = [right[0], replace(grade, pos='M', rel='det')]
    if (root.key == 'học' and not negatives and obj and obj[0].key in {'lớp', 'môn'}
            and (not asked or asked[0].key in {'mấy', 'bao nhiêu'})
            and (len(obj) == 1 and asked or len(obj) == 2 and obj[1].pos == 'M')):
        return 'question' if asked else 'number', [*subject, root, *obj, *tools, *asked]
    # 3.7 drops “quả” in “mấy quả táo”. Nc alone can also denote a unit like “ly”.
    if (asked and asked[0].key in {'mấy', 'bao nhiêu'} and len(obj) >= 2
            and obj[0].pos == 'Nc' and obj[0].key in {'quả', 'cái', 'con', 'quyển'}):
        obj = obj[1:]
    if asked and asked[0] in obj and (asked[0].key == 'nào' or [w.key for w in obj] == ['cái', 'gì']):
        asked = right  # keep “cái gì”, “cái nào” and other choices together
    body = [w for w in subject + obj if w not in asked]
    rule = 'negative' if negatives else 'question' if asked else 'object' if obj else 'reduced'
    return rule, [*body, *verbs, *tools, *negatives, *asked]


def _parse(plain: str, ending: str, analyze: Analyze, offsets: list[int]) -> list[_Word]:
    parsed = analyze(plain + ending)
    if ' '.join(w.text for w in parsed) != plain:
        return []
    words, start = [], 0
    for i, w in enumerate(parsed, 1):
        end = start + len(w.text.split())
        if offsets[end-1] - offsets[start] != end - start - 1:
            return []  # a new token may not straddle a removed time phrase
        words.append(_Word(w.text, w.pos, w.head, w.rel, i, offsets[start]))
        start = end
    return words


def _time_attachment(w: _Word, words: list[_Word], root: _Word) -> bool:
    if w.rel in {'sub', 'root'}:
        return True  # subject/root confusion still requires an independent predicate
    parent = words[w.head-1]
    # Both tmp and nmod can date a noun, including a classifier-headed
    # phrase (“tấm vé ngày mai”). “Vào ngày mai” marks an explicit adjunct.
    if parent.pos in NOUNS and w.key != 'vào':
        if root.key == 'là':
            # “lớp trưởng hôm nay” describes a role, unlike “lớp hôm nay”.
            if parent.rel == 'sub':
                return parent.pos == 'Np' or parent.key in {'tôi', 'bạn', 'chúng tôi', 'họ'}
            role = ' '.join(t.key for t in words[root.index:w.index-1]).removeprefix('một ')
            return w.rel in {'nmod', 'tmp'} and role in _ROLES
        for noun in words:
            if noun.key not in _DATED_NOUNS:
                continue
            while noun != parent and noun.rel == 'nmod':
                noun = words[noun.head-1]
            if noun == parent:
                return False
    if w.rel == 'tmp':
        return parent.pos == 'V' or parent.rel in {'root', 'sub', 'dob'}
    if w.rel == 'loc':
        return w.key == 'vào' and parent == root
    if parent.rel == 'pob' and w.rel == 'nmod':
        link = words[parent.head-1]
        return link.key == 'bằng' and link.rel == 'mnr' and link.head == root.index
    return w.rel == 'nmod' and parent.rel in {'sub', 'dob'}


def _time(words: list[_Word], root: _Word, plain: str) -> tuple[range, dict[int, str]] | None:
    """Source span and digit signs of one time; None for conflicting boundaries."""
    boundaries = {w.start: i for i, w in enumerate(words)}
    size = len(plain.split())
    boundaries[size] = len(words)
    names = {i for w in words if w.pos == 'Np' for i in range(w.start, w.start + len(w.text.split()))}
    found, numbers = range(0), {}
    for match in _TIME.finditer(plain.casefold()):
        start = plain.count(' ', 0, match.start())
        end = start + len(match.group().split())
        if not names.isdisjoint(range(start, end)):
            continue  # “Mai” can be just one syllable of a proper name
        if end not in boundaries:
            return None
        # The phrase identifies the count even when VnCoreNLP merges “năm
        # tháng”. A weekday's ordinal and the year unit are never counts.
        digits = {plain.count(' ', 0, match.start(k)): DIGITS[match[k]]
                  for k in ('count', 'hour') if match[k] in DIGITS}
        if start not in boundaries:
            # Retry only a joined pronoun (“tôi tối”) or a final count
            # joined to the direct object (“nước chín ngày trước”).
            pronoun = plain[:match.start()].strip().casefold() in {'tôi', 'chúng tôi', 'bạn', 'họ'}
            joined = (match['count'] and start in digits and end == size and start+1 in boundaries
                      and words[boundaries[start+1]-1].rel == 'dob')
            if found or not (pronoun or joined):
                return None
            found, numbers = range(start, end), digits
            continue
        i, j = boundaries[start], boundaries[end]
        span = words[i:j]
        if match.group() == 'mai' and span[0].rel != 'tmp':
            continue  # a nominal modifier as in “hoa mai”
        if i and words[i-1].key in {'hơn', 'như', 'từ', 'kể từ'}:
            return None  # “sớm hơn hôm qua” does not say the event was yesterday
        # Never take “hai tuần trước” out of a weekday, or turn a possible
        # ordinal (“cuốn sách thứ hai tuần trước”) into a date of the action.
        if i and (words[i-1].key == 'thứ' or re.search(rf'\b{_WEEKDAY} $', plain[:match.start()].casefold())):
            return None
        if match['weekday'] and match.group().startswith('thứ ') and i > root.index:
            obj = words[root.index:i]
            if len(obj) > 1 or obj[0].key in {'người', 'lần', 'giải', 'hạng', 'phần'}:
                return None
        if i and match['clock']:
            if root.key in {'đặt', 'muốn', 'hẹn'} or (match.group().endswith(' giờ') and
                                                     not match.group().startswith(('lúc ', 'vào '))):
                return None  # duration or time of a booking/alarm
        outside = [w for w in span if not i < w.head <= j]
        if any(w.rel == 'dob' for w in outside):
            continue  # “Tôi nhớ hôm qua”
        if found:
            return None
        if not all(_time_attachment(w, words, root) or
                   (match['weekday'] and not i and w.rel == 'tpc' and w.head == root.index) for w in outside):
            continue
        if i and j != len(words) and root.pos == 'V' and (
                j >= root.index or any(w.rel != 'adv' for w in words[j:root.index-1])):
            return None
        if i == root.index and root.pos == 'V' and root.key not in {'đi', 'đến', 'ngủ', 'chạy', 'về'}:
            return None  # no independent object; “thích ngày mai” is ambiguous
        found, numbers = range(start, end), digits
    return found, numbers


def _timed_clause(words: list[_Word], root: _Word, when: range, syllables: list[str],
                  ending: str, analyze: Analyze) -> tuple[str, list[_Word]] | None:
    clause = [w for w in words if w.start >= when.stop or w.start + len(w.text.split()) <= when.start]
    aligned = any(w.start == when.start for w in words)
    # A leading time can steal the subject's conjunction. Confirm coordination
    # on a second tree, with identical words, verb and source offsets.
    if (aligned and not when.start and len(clause) >= 4 and clause[0].rel == 'sub'
            and clause[1].key == 'và' and clause[1].rel == 'coord' and words[clause[1].head-1].start in when):
        offsets = list(range(when.stop, len(syllables)))
        retry = _parse(' '.join(syllables[when.stop:]), ending, analyze, offsets)
        if ([(w.start, w.text) for w in retry] == [(w.start, w.text) for w in clause]
                and _coordinated(retry[:3]) and retry[0].rel == 'sub' and retry[3].rel == 'root'
                and retry[3].start == root.start and retry[3].pos == root.pos == 'V'):
            clause, root = retry, retry[3]
    if aligned and root in clause and (shortened := _linked_clause(clause, root, ending == '?')):
        return 'reduced', shortened
    if (aligned and root in clause and root.pos == 'V' and
            any(w.head == root.index and (w.rel == 'sub' or (w.key == 'bằng' and w.rel == 'mnr')) for w in clause)):
        if root.key == 'là':
            return _nominal(clause, root, ending == '?')
        return _predicate(clause, root, ending == '?')

    # The parser can hang the subject off the time (“tối qua tôi …”),
    # or tag the subject as root. Verify the same verb and direct object
    # on both trees. Never retry a multi-clause or incomplete parse.
    verbs = [w for w in clause if w.pos == 'V']
    if len(verbs) != 1 or verbs[0].key == 'là' or any(w.rel in {'coord', 'conj'} for w in clause):
        return None
    verb = verbs[0]
    # The object's start can still be checked when its last syllable was
    # joined to the count. Never count an overlapping token as another verb.
    objects = [w.start for w in words if w.start not in when and w.rel == 'dob' and w.head == verb.index]
    if len(objects) != 1:
        return None
    offsets = [i for i in range(len(syllables)) if i not in when]
    retry = _parse(' '.join(syllables[i] for i in offsets), ending, analyze, offsets)
    head = next((w for w in retry if w.rel == 'root' and w.pos == 'V'), None)
    if (not head or (head.start, head.text) != (verb.start, verb.text)
            or not any(w.head == head.index and w.rel == 'sub' for w in retry)
            or [w.start for w in retry if w.head == head.index and w.rel == 'dob'] != objects):
        return None
    return _predicate(retry, head, ending == '?')


def _concession(words: list[_Word], root: _Word, split: int) -> list[_Word] | None:
    """A comma may join a concessive pair only at the actual second subject."""
    if (words[0].key not in {'mặc dầu', 'mặc dù'} or words[0].pos != 'C' or words[0].head != root.index
            or root.pos != 'V' or any(w.key in NEGATIONS | WH for w in words)):
        return None
    for i, marker in enumerate(words[2:-1], 2):
        subject, verb = words[i-1], words[i+1]
        if (subject.start == split and subject.rel == 'sub' and subject.head == verb.index
                and marker.key == 'vẫn' and marker.rel == 'adv' and marker.head == verb.index
                and verb.pos == 'V' and verb.head == root.index and root.index < subject.index
                and any(w.rel == 'sub' and w.head == root.index for w in words[1:i-1])):
            return words[1:i] + words[i+1:]
    return None


def convert(text: str, analyze: Analyze | None) -> Conversion:
    text = ' '.join(unicodedata.normalize('NFC', text).replace('_', ' ').split())
    ending = text[-1:] if text.endswith(('.', '?', '!')) else ''
    plain = text.removesuffix(ending).rstrip()
    syllables = plain.split()
    original = Conversion('literal', plain, list(range(len(syllables))), {}, syllables, syllables)
    if not analyze:
        return original
    prefix, comma, rest = plain.partition(',')
    concession = comma and prefix.casefold().startswith(('mặc dầu ', 'mặc dù ')) and ending != '?'
    if comma:
        if not (concession or _TIME.fullmatch(prefix.rstrip().casefold())) or not rest.strip():
            return original
        plain = prefix.rstrip() + ' ' + rest.lstrip()
        syllables = plain.split()
    if not 2 <= len(syllables) <= 48 or not all(s.isalnum() for s in syllables):
        return original
    offsets = list(range(len(syllables)))
    # The decoder accepts only '.' and '?' as terminal punctuation. Preserve
    # segmentation for exclamations without applying a declarative order.
    words = _parse(plain, '' if ending == '!' else ending, analyze, offsets)
    root = next((w for w in words if w.rel == 'root'), None)
    if not root:
        return original
    units = [w.text for w in words]
    comparisons = frozenset(w.start for i, w in enumerate(words[1:-1], 1)
                            if w.key == 'bằng' and _comparison(words[i-1], w, words[i+1], root))
    if not comma:
        original = replace(original, words=units, comparisons=comparisons)
    if ending == '!' and (not comma or concession):
        return original
    question = ending == '?'
    when, numbers = range(0), {}
    if concession:
        clause = _concession(words, root, len(prefix.split()))
        if not clause:
            return original
        match = 'reduced', clause
    else:
        match = None if comma else _patterns(words, root, question)
    if not match:
        time = _time(words, root, plain)
        if time is None:
            return original
        when, numbers = time
        if comma and when != range(len(prefix.split())):
            return original
        if when == range(len(syllables)) and not question:
            return Conversion('literal', plain, offsets, numbers, syllables, units)
        if comma:
            original = Conversion('literal', plain, offsets, {}, syllables, units, comparisons)
            if ending == '!':
                return original  # keep the validated time boundary, not a declarative rewrite
        if when:
            match = _timed_clause(words, root, when, syllables, ending, analyze)
        elif shortened := _linked_clause(words, root, question):
            match = 'reduced', shortened
        elif root.pos == 'V' and root.key != 'là':
            if (not question and words[-1].pos == 'T' and words[-1].key in {'nhé', 'ạ', 'nhỉ'}
                    and words[-1].head == root.index and words[-1].rel == 'vmod'):
                words = words[:-1]
            match = _predicate(words, root, question)
    if not match and not when and not question and root.pos in NOUNS and words[0].pos == 'M':
        noun = _noun(words, 0, 'root')
        if noun:
            match = 'number', noun
    if not match:
        return original
    rule, body = match
    order = list(when) + [j for w in body for j in range(w.start, w.start + len(w.text.split()))]
    for w in body:
        if w.key not in DIGITS or w.pos != 'M' or w.rel != 'det':
            continue
        previous = syllables[w.start-1].casefold() if w.start else ''
        if previous == 'thứ':
            continue
        if w.head > w.index or (root.key == 'học' and previous == 'lớp' and w.head == w.index-1):
            numbers[w.start] = DIGITS[w.key]
    if order == offsets:
        return Conversion('literal', plain, offsets, numbers, syllables, units, comparisons)
    return Conversion(rule, ' '.join(syllables[i] for i in order), order, numbers, syllables, units, comparisons)
