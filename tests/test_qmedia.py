import shutil
import unittest
from unittest.mock import patch

from tests.test_pairs import PairCase
from vsl import qipedc, qmedia


class QMediaTests(PairCase):
    def setUp(self):
        super().setUp()
        self.entries = qipedc._index([('W01122B', 'đặc biệt', '', 'Tính từ', 0),
                                      ('W01122', 'đặc biệt', '', 'Tính từ', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=self.entries))
        self.download = self.enterContext(patch.object(qmedia, '_download', side_effect=self.fetch))
        self.folder = self.root / 'qipedc/media'

    def fetch(self, url, path):
        shutil.copyfile(self.clip, path)

    def test_resume(self):
        first = qmedia.prepare(self.root, 'local', ['W01122B'])
        self.assertEqual(first['ready'], 1, first)
        retry = qmedia.prepare(self.root, 'local', [])
        self.assertEqual((retry['reused'], retry['extracted']), (1, 1))
        self.assertEqual(self.download.call_count, 2)
        self.assertEqual(self.extract.call_count, 2)
        self.assertEqual(set(qmedia.load(self.root, self.entries)), {'W01122B', 'W01122'})
        (self.folder / 'W01122.pose').write_bytes(b'broken')
        (self.folder / 'W01122B.json').write_text('{')
        self.assertEqual(qmedia.load(self.root, self.entries), {})
        self.assertEqual(qmedia.prepare(self.root, 'local', [])['extracted'], 2)
        (self.folder / 'W01122.exclude').touch()
        self.assertEqual(set(qmedia.load(self.root, self.entries)), {'W01122B'})

    def test_rights(self):
        for ref, ids in [('  ', []), ('local', ['W01122B', 'W01122N'])]:
            with self.assertRaises(ValueError):
                qmedia.prepare(self.root, ref, ids)
        self.download.assert_not_called()

    def test_quality(self):
        self.missing.add('FACE_LANDMARKS')
        report = qmedia.prepare(self.root, 'local', ['W01122'])
        self.assertEqual(report['pending'], 1)
        self.assertTrue((self.folder / 'W01122.pose').is_file())
        self.assertEqual(qmedia.load(self.root, self.entries), {})
        self.missing.update(['LEFT_HAND_LANDMARKS', 'RIGHT_HAND_LANDMARKS'])
        report = qmedia.prepare(self.root, 'local', ['W01122B'])
        self.assertEqual(len(report['issues']), 1)
        self.assertFalse((self.folder / 'W01122B.json').exists())

    def test_network_failure_does_not_stop_batch(self):
        def intermittent(url, path):
            if url.endswith('B.mp4'):
                raise OSError('offline')
            self.fetch(url, path)
        self.download.side_effect = intermittent
        report = qmedia.prepare(self.root, 'local', [])
        self.assertEqual(report['issues'][0]['id'], 'W01122B')
        self.assertEqual(set(qmedia.load(self.root, self.entries)), {'W01122'})
