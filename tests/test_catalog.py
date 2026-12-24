import unittest
import unicodedata
from pathlib import Path

from vsl import assets, catalog


def corpus(issues=None):
    # Use the real row mapping without redistributing the corpus.
    texts = [f'Câu {i}' for i in range(1, 10_001)]
    for row, text in {
        281: 'Tôi không biết .', 5361: 'Tôi không biết .', 5596: 'Tôi không biết à ?',
        4202: 'Ví dụ lệch nghĩa .', 5905: 'Ồ , không ?', 316: 'Mắt tôi bị đau .',
    }.items():
        texts[row - 1] = text
    files = dict.fromkeys(assets.members(), '')
    files.update(issues or {})
    return catalog.isolated(Path('media'), texts, files)


class LookupTests(unittest.TestCase):
    def test_exact(self):
        entries = corpus()
        text = unicodedata.normalize('NFD', '  MẮT tôi   bị đau. ')
        hit = catalog.lookup(entries, text)
        self.assertEqual(hit['status'], 'preview')
        self.assertEqual(hit['labels'], ['MẮT', 'TÔI', 'ĐAU'])
        self.assertEqual(hit['ids'], [316])
        for unknown in ('Mat toi bi dau', 'Mắt tôi bị đau?', 'Tôi biết.', 'Ồ không?', 'Câu 316'):
            self.assertEqual(catalog.lookup(entries, unknown)['status'], 'not_found')

    def test_duplicates(self):
        entries = corpus()
        result = catalog.lookup(entries, 'Tôi không biết')
        self.assertEqual(result['ids'], [281, 5361])
        self.assertEqual(result['labels'], ['TÔI', 'BIẾT', 'KHÔNG'])
        self.assertEqual(catalog.lookup(entries, 'Tôi không biết à?')['ids'], [5596])
        self.assertEqual(catalog.lookup(entries, 'Tôi không biết?')['status'], 'not_found')

    def test_quarantine(self):
        entries = corpus()
        self.assertEqual(catalog.lookup(entries, 'Ví dụ lệch nghĩa')['status'], 'blocked')
        self.assertEqual(catalog.lookup(entries, 'Ồ, không?')['ids'], [5905])
        summary = catalog.report(entries)['summary']
        self.assertEqual(summary['corpus_rows'], 178)
        self.assertEqual(summary['sequences'], 140)
        self.assertEqual(summary['blocked_rows'], 1)

    def test_missing(self):
        missing = 'ViSign-v1/BIẾT/region_03/S010/front/BIẾT_region_03_S010.mp4'
        entries = corpus({missing: 'missing'})
        result = catalog.lookup(entries, 'Tôi không biết')
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('missing', str(result['issues']))
        self.assertNotIn('files', result)
        self.assertEqual(catalog.report(entries)['summary']['valid_clips'], 93)
        self.assertEqual(catalog.lookup(entries, 'Câu 1963')['signer'], 'S010_1')

    def test_priority(self):
        report = catalog.report(corpus())
        self.assertEqual(len(report['queue']), 178)
        self.assertEqual(len(report['priorities']), 50)
        self.assertEqual(report['priorities'][2], {'label': 'vâng', 'sentences': 17, 'htv_rows': 1})
