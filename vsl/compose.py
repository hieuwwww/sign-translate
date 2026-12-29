"""Segment an unlisted sentence without silently dropping an unknown word."""

import unicodedata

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
    return (entry['id'] not in {'W04056B', 'D0139'} and
            entry['tl'].strip().casefold() not in {'câu', 'câu hỏi'} and
            not any(c in entry['word'] for c in '?!;:'))


def variant(text: str, group: list[dict], media: dict) -> dict | None:
    return min((e for e in group if e['id'] in media), default=None,
               key=lambda e: (e['region'] != 'B', e['word'] != text, e['id']))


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


def resolve(text: str, entries: dict, media: dict, index: dict, analyze: Analyze | None = None) -> dict:
    clean = ' '.join(unicodedata.normalize('NFC', text).replace('_', ' ').split())
    conversion = grammar.convert(clean, analyze)
    # catalog.key strips a final period from each candidate span. Check boundaries first.
    declarative = not any(c in clean.removesuffix('.') for c in '.?!;:,…')
    if clean.endswith(('.', '?', '!')):
        clean = clean[:-1].rstrip()
    tokens = clean.split()
    signs = {}
    for signer, label in index:
        signs.setdefault(qipedc.key(label), {})[signer] = label

    # Minimum uncovered tokens, then minimum parts. Try long spans first to
    # settle ties. Retain missing tokens so that no partial result is playable.
    n = len(tokens)
    best = {n: (0, 0, [])}
    for start in reversed(range(n)):
        options = []
        for end in range(min(n, start + 9), start, -1):  # longest pinned label
            word = ' '.join(tokens[start:end])
            # A verified cardinal can share its spelling with an unrelated
            # dictionary sign (e.g. “chín” = ripe). Keep full phrases intact.
            key = conversion.numbers.get(start, catalog.key(word)) if end == start + 1 else catalog.key(word)
            choices = signs.get(key)
            entry = variant(word, [e for e in entries.get(key, []) if phrase(e)], media)
            if choices:
                part = dict(choices=choices, label=key.upper(), source='ViSign', region=catalog.REGION)
            elif entry:
                part = dict(id=entry['id'], label=entry['word'].upper(), source='QIPEDC',
                            region=entry['region'], signer=None)
            elif end == start + 1 or key in entries:
                part = dict(missing=word)
            else:
                continue
            missing, count, suffix = best[end]
            options.append((missing + (end - start if 'missing' in part else 0), count + 1,
                            [(range(start, end), part), *suffix]))
        best[start] = min(options, key=lambda opt: opt[:2])

    parts, rule = _order(best[0][2], conversion)
    missing = [p['missing'] for p in parts if 'missing' in p]
    if missing or not parts:
        return dict(parts=[], missing=missing or [text], rule=None)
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
