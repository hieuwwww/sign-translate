"""Reconstruct auditable tree-pair candidates (Điệp, table 3.13)."""

import re
from collections import Counter, defaultdict

# The pinned PARSE files use (POS surface_form) leaves, including (. .).
LEAF = re.compile(r'\(([^()\s]+) ([^()]+)\)')
NEGATIONS = {'không', 'chẳng', 'chưa', 'chả', 'đừng'}


def _tree(row: str) -> tuple[str, Counter]:
    leaves = LEAF.findall(row)
    if not leaves or row.count('(') != row.count(')'):
        raise ValueError('Cây cú pháp không hợp lệ')
    words = (part for _, text in leaves for part in text.casefold().split('_'))
    return LEAF.sub(r'(\1)', row), Counter(w for w in words if w in NEGATIONS)


def extract(vietnamese: list[str], signed: list[str]) -> dict:
    pairs, targets = defaultdict(list), defaultdict(set)
    empty, changed = [], []
    for line, (source, target) in enumerate(zip(vietnamese, signed, strict=True), start=1):
        if '(())' in (source, target):
            empty.append(line)
            continue
        before, original = _tree(source)
        after, translated = _tree(target)
        if original != translated:
            changed.append(line)
        pairs[before, after].append(line)
        targets[before].add(after)
    return dict(total=len(vietnamese), empty=empty, negation_changes=changed,
                ambiguous_sources=sum(len(v) > 1 for v in targets.values()),
                rules=[dict(source=s, target=t, lines=lines) for (s, t), lines in pairs.items()])
