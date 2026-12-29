"""Offline, line-addressable VSL rule mining. Never load these proposals in the API."""

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from . import grammar, vncorenlp
from .rules import NEGATIONS


def _tokens(text: str) -> list[str]:
    return re.findall(r'\w+', unicodedata.normalize('NFC', text).casefold().replace('_', ' '))


def _align(words: list[vncorenlp.Token], source: list[str], target: list[str]) -> tuple[str, str]:
    """An output is a sequence of whole dependency-token slots, NOT syllable offsets."""
    delta = Counter(source)
    delta.subtract(target)
    if any(delta[n] for n in NEGATIONS):
        return '', 'negation'
    if any(n < 0 for n in delta.values()):
        return '', 'replacement'
    slots = [_tokens(w.text) for w in words]
    if not slots or not all(slots) or [v for slot in slots for v in slot] != source:
        return '', 'unaligned'
    if len({slot[0] for slot in slots}) != len(slots):
        return '', 'repeated'  # never guess which occurrence a gloss refers to
    lookup = {slot[0]: i for i, slot in enumerate(slots)}
    order, offset = [], 0
    while offset < len(target):
        i = lookup.pop(target[offset], None)
        if i is None or target[offset:offset + len(slots[i])] != slots[i]:
            return '', 'split'
        order.append(str(i))
        offset += len(slots[i])
    if not order or any(words[i].pos == 'M' or words[i].text.casefold() in grammar.WH | {'vừa'}
                        for i in lookup.values()):
        return '', 'protected'
    return ' '.join(order), ''


def report(sources: list[str], targets: list[str], analyze: vncorenlp.Analyze) -> dict:
    """Compare every line, including literal output. Keep competing votes and abstentions."""
    groups, holds, differences = {}, defaultdict(list), defaultdict(list)
    counts, matched = Counter(), 0
    anchors = NEGATIONS | grammar.WH | {'là', 'của', 'có', 'đã', 'đang', 'sẽ', 'ấy', 'thì', 'vừa'}
    parse = lru_cache(maxsize=256)(analyze)
    for line, (text, reference) in enumerate(zip(sources, targets, strict=True), 1):
        result = grammar.convert(text, parse)
        counts[result.rule] += 1
        src, dest = _tokens(text), _tokens(reference)
        if _tokens(result.gloss) == dest:
            matched += 1
        else:
            before, after = Counter(src), Counter(dest)
            kind = ('unchanged' if src == dest else 'reorder' if before == after else
                    'reduction' if after < before else 'replacement')
            differences[kind].append(line)
        clean = ' '.join(text.replace('_', ' ').split())
        ending = clean[-1:] if clean.endswith(('.', '?')) else ''
        plain = clean.removesuffix(ending).rstrip()
        words = parse(plain + ending) if (2 <= len(src) <= 48 and all(w.isalnum() for w in plain.split())) else []
        order, reason = _align(words, src, dest)
        if reason:
            holds[reason].append(line)
        if not words:
            continue
        pattern = ('? ' if ending == '?' else '') + ' '.join(
            f'{w.pos}:{w.rel}:{w.head}' + (f'={w.text.casefold()}' if w.text.casefold() in anchors else '')
            for w in words)
        group = groups.setdefault(pattern, dict(pattern=pattern, outputs=defaultdict(list), holds=[], distinct=set()))
        if reason:
            group['holds'].append(line)
        else:
            group['outputs'][order].append(line)
            group['distinct'].add(tuple(src))
    candidates = [dict(g, distinct=len(g['distinct'])) for g in groups.values() if g['outputs']]
    candidates.sort(key=lambda g: -g['distinct'])
    return dict(total=len(sources), matched=matched, counts=counts, differences=differences,
                holds=holds, candidates=candidates)


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', type=Path, help='VSL10k.txt (parallel to Vie10k.txt)')
    cli.add_argument('--root', type=Path, default=Path('.vsl'))
    args = cli.parse_args()
    analyze = vncorenlp.load(args.root)
    if not analyze:
        cli.error('Cần chạy prepare-grammar trước.')
    lines = [path.read_text(encoding='utf-8-sig').splitlines() for path in (args.root/'Vie10k.txt', args.target)]
    print(json.dumps(report(*lines, analyze), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
