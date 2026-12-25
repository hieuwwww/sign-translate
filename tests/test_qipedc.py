import io
import json
import sys
import tempfile
import unicodedata
import unittest
from contextlib import redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from vsl import __main__ as cli


# The pin covers these fields in ID order, independent of server order and display hints.
SAMPLE = [
    ['D0151B', 'ông bà', 'Quan hệ gia đình.', 'Danh từ', 0],
    ['D03671', 'bệnh Đao - Down', '', 'Danh từ', 0],
    ['D0370', 'mệt không?', '', 'Câu hỏi', 0],
    ['D0535B', '6', '', '', 1],
    ['W004151', 'cao (vật)', '', 'Tính từ', 0],
    ['W01122', 'đặc biệt', '', 'Tính từ', 0],
    ['W01122B', 'đặc biệt', '', 'Tính từ', 0],
    ['W01122T', 'đặc biệt', '', 'Tính từ', 0],
    ['W03373B', 'thương yêu', '', 'Động từ', 0],
    ['W03450B', 'thương yêu', '', 'Động từ', 0],
    ['W03531N', 'trái nghĩa', '', 'Tính từ', 0],
]


class DictionaryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec('vsl.qipedc'), 'Thiếu bộ đọc danh mục QIPEDC')
        from vsl import qipedc

        self.q = qipedc
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'download.json'
        self.cache = self.root / 'qipedc/index.json'
        self.rows = [dict(_id=i, word=w, description=d, tl=tl, type=t, i=False, _word='')
                     for i, w, d, tl, t in reversed(SAMPLE)]
        self.source.write_text(json.dumps({'data': self.rows}), encoding='utf-8')
        digest = sha256(json.dumps(SAMPLE, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        pin = patch.object(qipedc, 'CATALOG_SHA', digest)
        pin.start()
        self.addCleanup(pin.stop)

    def test_prepare_and_load(self):
        args = ['vsl', 'prepare-qipedc', '--source', str(self.source), '--data', str(self.root)]
        with patch.object(sys, 'argv', args), redirect_stdout(io.StringIO()) as output, \
                patch.object(self.q, 'urlopen', side_effect=AssertionError('offline')):
            self.assertEqual(cli.main(), 0)
        self.assertEqual(json.loads(output.getvalue()), {'total': 11, 'selected': 9, 'labels': 7})
        self.source.unlink()
        index = self.q.load(self.root)
        self.assertEqual([e['id'] for e in index['đặc biệt']], ['W01122B', 'W01122'])
        self.assertEqual([e['region'] for e in index['đặc biệt']], ['B', None])
        self.assertEqual([e['id'] for e in index['thương yêu']], ['W03373B', 'W03450B'])
        query = self.q.key(unicodedata.normalize('NFD', ' ÔNG_BÀ . '))
        self.assertEqual(index[query], [dict(id='D0151B', word='ông bà', description='Quan hệ gia đình.',
                                             tl='Danh từ', type=0, region='B')])
        self.assertEqual(index['cao (vật)'][0]['id'], 'W004151')
        self.assertEqual(index['bệnh đao - down'][0]['id'], 'D03671')
        self.assertEqual(index['6'][0]['type'], 1)
        self.assertIn('mệt không?', index)
        for word in ('ông', 'bà', 'mệt không', 'trái nghĩa', 'cao', 'ong ba'):
            self.assertNotIn(self.q.key(word), index)

    def test_fetch_only_catalog(self):
        with patch.object(self.q, 'urlopen', return_value=io.BytesIO(self.source.read_bytes())) as fetch:
            self.q.prepare(self.root)
        self.assertEqual(fetch.call_count, 1)
        request = fetch.call_args.args[0]
        self.assertEqual(request.full_url, 'https://qipedc.moet.gov.vn/dictionary/getAll')
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(request.data, b'group=20&text=')
        self.assertEqual(self.cache.read_bytes(), self.source.read_bytes())

    def test_preserve_cache(self):
        before = self.source.read_bytes()
        self.q.prepare(self.root, self.source)
        for broken in [self.rows[1:], self.rows + [self.rows[0]], [{}], [None], 'wrong',
                       [*self.rows[:-1], {**self.rows[-1], 'description': 'Sai nghĩa.'}],
                       [*self.rows[:-1], {**self.rows[-1], '_id': '../oops'}]]:
            self.source.write_text(json.dumps({'data': broken}), encoding='utf-8')
            with self.assertRaises(ValueError):
                self.q.prepare(self.root, self.source)
            self.assertEqual(self.cache.read_bytes(), before)
        with patch.object(self.q, 'urlopen', side_effect=OSError('offline')), self.assertRaises(OSError):
            self.q.prepare(self.root)
        self.assertEqual(self.cache.read_bytes(), before)
        self.cache.write_bytes(before.replace(b'D0151B', b'D0152B'))
        with self.assertRaises(ValueError):
            self.q.load(self.root)
