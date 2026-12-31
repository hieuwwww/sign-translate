"""Segment an unlisted sentence without silently dropping an unknown word."""

from . import catalog, grammar, qipedc
from .vncorenlp import Analyze

MAX_PARTS = 12
# Attested ViSign labels, not a general Vietnamese grammar. Negative order:
# Parallel-Corpus-Vie-VSL 281, 5361 and 5609; UỐNG also occurs in 5138.
SUBJECTS = {'TÔI', 'BẠN', 'CHÚNG TÔI', 'HỌ'}
VERBS = {'BIẾT', 'UỐNG', 'ĐI', 'NÓI', 'HỌC', 'NGHE', 'NHÌN', 'ĐỌC', 'VIẾT', 'NGỦ',
         'CHẠY', 'YÊU', 'MUA', 'LÀM', 'GỌI', 'ĐẾN', 'NHẬN', 'CHO', 'KIỂM TRA'}


def phrase(entry: dict) -> bool:
    # QIPEDC labels “tôi yêu bạn” and “tôi yêu bạn ấy” as verbs despite being sentences.
    return (entry['id'] not in {'W04056B', 'W04056T', 'W04056N', 'D0139'} and
            entry['tl'].strip().casefold() not in {'câu', 'câu hỏi'} and
            not any(c in entry['word'] for c in '?!;:'))


def variant(text: str, group: list[dict], media: dict, region: str = 'B') -> dict | None:
    return min((e for e in group if e['id'] in media and e['region'] in {region, None}), default=None,
               key=lambda e: (e['region'] != region, e['word'] != text, e['id']))


def _dictionary_part(entry: dict) -> dict:
    return dict(id=entry['id'], label=entry['word'].upper(), source='QIPEDC', region=entry['region'], signer=None)


def regional_sequence(match: dict, entries: dict, media: dict, region: str) -> list[dict]:
    """Substitute signs in an existing ViSign gloss without re-parsing its Vietnamese source."""
    parts = []
    for label in match['labels']:
        key = qipedc.key(label)
        entry = variant(key, [e for e in entries.get(key, []) if phrase(e)], media, region)
        if entry:
            parts.append(_dictionary_part(entry))
        else:
            parts.append(dict(key=label, label=key.upper(), signer=match['signer'], source='ViSign', region=catalog.REGION))
    return parts if any('id' in p for p in parts) else []


def _order(spans: list[tuple[range, dict]], conversion: grammar.Conversion) -> tuple[list[dict], str]:
    """Project the syllable order onto whole signs chosen in the original sentence."""
    original = [part for _, part in spans]
    if conversion.rule == 'literal':
        return original, 'literal'

    ranks = {offset: rank for rank, offset in enumerate(conversion.order)}
    ordered = []
    for span, part in spans:
        positions = [ranks[i] for i in span if i in ranks]
        if not positions:  # Contextual reduction, e.g. “đã” in “Tôi đã uống nước”.
            continue
        # A multi-syllable sign is indivisible. Never remove half of it or
        # insert a different sign inside it, even if the parser split it up.
        if len(positions) != len(span) or max(positions) - min(positions) + 1 != len(span):
            return original, 'literal'
        ordered.append((min(positions), part))
    parts = [part for _, part in sorted(ordered)]
    if not parts or parts == original:
        return original, 'literal'
    return parts, conversion.rule


def resolve(text: str, entries: dict, media: dict, index: dict, analyze: Analyze | None = None,
            *, region: str = 'B') -> dict:
    conversion = grammar.convert(text, analyze)
    # catalog.key strips a final period from each candidate span. Check boundaries first.
    declarative = not any(c in text.rstrip().removesuffix('.') for c in '.?!;:,…')
    tokens = conversion.syllables
    signs = {}
    for signer, label in index:
        signs.setdefault(qipedc.key(label), {})[signer] = label

    # Minimum uncovered tokens, then minimum parts. Try long spans first to
    # settle ties. Retain missing tokens so that no partial result is playable.
    n = len(tokens)
    # A sign may cover several parser words, but never half of one. A validated
    # time/count can correct a joined token such as “nước_chín ngày trước”.
    boundaries = {0, n, *conversion.numbers}
    offset = 0
    for unit in conversion.words:
        offset += len(unit.split())
        boundaries.add(offset)
    for i in conversion.numbers:
        boundaries.add(i + 1)
    if conversion.order:
        boundaries.add(conversion.order[0])
    best = {n: (0, 0, [])}
    next_word = n
    for start in sorted(boundaries - {n}, reverse=True):
        options = []
        for end in range(max(next_word, min(n, start + 9)), next_word-1, -1):  # longest pinned label
            if end not in best:
                continue
            word = ' '.join(tokens[start:end])
            # A verified cardinal can share its spelling with an unrelated
            # dictionary sign (e.g. “chín” = ripe). Keep full phrases intact.
            key = conversion.numbers.get(start, catalog.key(word)) if end == start + 1 else catalog.key(word)
            choices = signs.get(key)
            # W00194 means “không hơn, không kém”. A literal fallback (or
            # rejected reordering) is not proof of that sense of “bằng”.
            group = [e for e in entries.get(key, []) if phrase(e) and
                     (e['id'] != 'W00194' or n == 1 or start in conversion.comparisons)]
            entry = variant(word, group, media, region)
            if choices and (region == 'B' or not entry):
                part = dict(choices=choices, label=key.upper(), source='ViSign', region=catalog.REGION)
            elif entry:
                part = _dictionary_part(entry)
            elif end == next_word or key in entries:
                part = dict(missing=word)
            else:
                continue
            missing, count, suffix = best[end]
            options.append((missing + (end - start if 'missing' in part else 0), count + 1,
                            [(range(start, end), part), *suffix]))
        best[start] = min(options, key=lambda opt: opt[:2])
        next_word = start

    parts, rule = _order(best[0][2], conversion)
    missing = [p['missing'] for p in parts if 'missing' in p]
    if missing or not parts:
        return dict(parts=[], missing=missing or [text], rule=None, words=conversion.words,
                    gloss=conversion.gloss if rule != 'literal' else ' '.join(tokens))
    groups = [set(p['choices']) for p in parts if 'choices' in p]
    common = set.intersection(*groups) if groups else set()
    for part in parts:
        choices = part.pop('choices', None)
        if choices:
            signer = min(common or choices, key=lambda s: (s != 'S010', s))
            part.update(signer=signer, key=choices[signer])
    # Offline B5 compatibility only. An uncertain parse must stay literal.
    if (analyze is None and declarative and len(parts) == 3 and parts[0]['label'] in SUBJECTS and
            parts[1]['label'] == 'KHÔNG' and parts[2]['label'] in VERBS and 'key' in parts[2]):
        parts[1], parts[2] = parts[2], parts[1]
        rule = 'negative'
    return dict(parts=parts, missing=[], rule=rule)
