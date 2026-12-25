import io
import json
import shutil
import sys
import tempfile
import unicodedata
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from tests.test_lexicon import HAS_POSE, prepare_clips
from tests.test_pose import TEXT, sample
from vsl import assets, catalog, qipedc


def sentences():
    texts = [f'Câu {idx}' for idx in range(1, 10001)]
    for idx, text in {
        316: TEXT, 954: 'Cái nào là của bạn ?', 281: 'Tôi không biết .', 5361: 'Tôi không biết .',
        4202: 'Ví dụ bị chặn.', 185: 'Lạnh.', 179: 'Đi ngủ đi.', 6112: 'Tôi biết , tôi biết .',
        150: 'Trùng.', 2320: 'Trùng.',
    }.items():
        texts[idx - 1] = text
    return texts


class ResolutionTests(unittest.TestCase):
    def test_sentence_before_label(self):
        rows = catalog.isolated(Path('offline'), sentences(), None)
        self.assertFalse(any(r.issues for r in rows if r.id != 4202))
        self.assertEqual(catalog.resolve(rows, 'Lạnh')['ids'], [185])
        self.assertEqual(catalog.resolve(rows, 'Tôi không biết')['ids'], [281, 5361])
        self.assertEqual(catalog.resolve(rows, 'Đi ngủ đi')['labels'], ['ĐI', 'NGỦ', 'ĐI'])
        for query in ('Mắt tôi bị đau?', 'Tôi biết', 'Tôi mắt', 'Mat', 'tôi!', 'BÁC_SĨ?'):
            self.assertEqual(catalog.resolve(rows, query)['status'], 'not_found', query)


@unittest.skipUnless(HAS_POSE and find_spec('fastapi') and find_spec('httpx2'), 'uv sync --locked')
class TranslationTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        clips = {('S010', label): sample(100 + 20 * i) for i, label in enumerate(
            ['MẮT', 'TÔI', 'ĐAU', 'BÁC_SĨ', 'BIẾT', 'KHÔNG', 'LẠNH'])}
        clips.update({('S010_1', 'TÔI'): sample(300), ('S010_1', 'CÁI'): sample(200),
                      ('S010_1', 'BẠN'): sample(220), ('S010', 'ĐI'): sample(120, 'single frame')})
        prepare_clips(self.root, clips)
        shutil.rmtree(self.root / 'ViSign-v1')
        self.assertIsNotNone(find_spec('vsl.api'), 'Thiếu API cục bộ')
        from vsl.api import create_app

        with patch.object(assets, 'sentences', return_value=sentences()):
            app = create_app(self.root)
        self.client = self.enterContext(TestClient(app))

    def post(self, text):
        return self.client.post('/api/translate', json={'text': text})

    def test_dictionary(self):
        from fastapi.testclient import TestClient
        from vsl.api import create_app

        entry = dict(id='D0151B', word='ông bà', description='Quan hệ gia đình.',
                     region='B', tl='Danh từ', type=0)
        with patch.object(qipedc, 'load', return_value={'ông bà': [entry]}):
            app = create_app(self.root)
        # The catalog exists only at startup. Neither pose data nor a network is needed to look up entries.
        with TestClient(app) as client:
            for path in ('/api/dictionary', '/api/dictionary/'):
                query = unicodedata.normalize('NFD', ' ÔNG_BÀ . ')
                result = client.post(path, json={'text': query}, follow_redirects=False)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.headers['cache-control'], 'no-store')
                self.assertEqual(result.json(), {'source': 'QIPEDC', 'entries': [entry]})
            for text in ('ông', 'bà', 'ông bà?', 'Chào ông bà Bowman.', 'ong ba', 'à' * 500):
                result = client.post('/api/dictionary', json={'text': text})
                self.assertEqual(result.json(), {'source': 'QIPEDC', 'entries': []})
            for bad in ({'text': '  \n'}, {'text': 3}, {'text': 'á' * 501}, {'text': 'ông bà', 'file': 'a'}):
                self.assertEqual(client.post('/api/dictionary', json=bad).status_code, 422)

    def test_dictionary_unavailable(self):
        from fastapi.testclient import TestClient
        from vsl.api import create_app

        cache = self.root / 'qipedc/index.json'
        cache.parent.mkdir()
        cache.write_bytes(b'{"data":[]}')
        with patch.object(assets, 'sentences', return_value=sentences()), TestClient(create_app(self.root)) as broken:
            for client in (self.client, broken):
                result = client.post('/api/dictionary', json={'text': 'cấp cứu'})
                self.assertEqual(result.status_code, 503)
                self.assertIn('QIPEDC', result.json()['message'])
                self.assertNotIn(str(self.root), result.text)
                self.assertEqual(client.post('/api/translate', json={'text': TEXT}).status_code, 200)

    def test_trailing_slashes_do_not_redirect(self):
        for method, path, body in [('GET', '/api/health/', None), ('POST', '/api/translate/', {'text': TEXT})]:
            with self.subTest(path=path):
                result = self.client.request(method, path, json=body, follow_redirects=False)
                self.assertEqual(result.status_code, 200)
                self.assertNotIn('location', result.headers)
                if body:
                    self.assertEqual(json.loads(result.headers['x-vsl-metadata'])['ids'], [316])
                else:
                    self.assertEqual(result.json()['usable'], 10)

    def test_sentence(self):
        from pose_format import Pose

        self.assertEqual(self.client.get('/api/health').json()['usable'], 10)
        r = self.post(unicodedata.normalize('NFD', '  MẮT tôi bị đau . '))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['content-type'], 'application/pose')
        self.assertEqual(r.headers['cache-control'], 'no-store')
        header = r.headers['x-vsl-metadata']
        self.assertTrue(header.isascii())
        self.assertNotIn(str(self.root), header)
        meta = json.loads(header)
        self.assertEqual(meta['ids'], [316])
        self.assertEqual(meta['kind'], 'sentence')
        self.assertEqual(meta['status'], 'preview')
        self.assertEqual(meta['signer'], 'S010')
        self.assertEqual(meta['region'], 'Thái Nguyên')
        self.assertEqual(meta['labels'], ['MẮT', 'TÔI', 'ĐAU'])
        self.assertIn('CC BY 4.0', meta['attribution'])
        result = Pose.read(r.content)
        self.assertEqual(len(result.body), meta['frames'])
        self.assertEqual(result.body.fps, meta['fps'])

    def test_labels(self):
        for text, label, signer in [('bác sĩ', 'BÁC_SĨ', 'S010'), ('BÁC_SĨ', 'BÁC_SĨ', 'S010'),
                                    ('tôi', 'TÔI', 'S010'), ('Cái', 'CÁI', 'S010_1')]:
            meta = json.loads(self.post(text).headers['x-vsl-metadata'])
            self.assertEqual((meta['ids'], meta['kind'], meta['labels'], meta['signer']),
                             ([], 'label', [label], signer))

    def test_errors(self):
        for malformed in ({}, {'text': 123}, {'text': '  \n'}, {'text': 'ố' * 501},
                          {'text': 'mắt', 'file': '/tmp/file.pose'}, ['tôi']):
            result = self.client.post('/api/translate', json=malformed)
            self.assertEqual(result.status_code, 422)
            self.assertIn('message', result.json())
        self.assertEqual(self.post('á' * 500).status_code, 404)
        self.assertEqual(self.post('Đi').status_code, 503)
        self.assertEqual(self.post('Đi ngủ đi.').status_code, 503)
        dest = self.root / 'lexicon/region_03/S010/TÔI.pose'
        dest.write_bytes(sample(999))
        self.assertEqual(self.post('tôi').status_code, 503)
        dest.unlink()
        for text, status, code in [('Xin chào.', 404, 'not_found'), ('Ví dụ bị chặn.', 409, 'blocked'),
                                   ('Trùng.', 409, 'ambiguous'), (TEXT, 503, 'unavailable')]:
            r = self.post(text)
            self.assertEqual((r.status_code, r.json()['code']), (status, code))
            self.assertNotIn(str(self.root), r.text)
        self.assertIn('S010', r.json()['message'])
        self.assertIn('TÔI', r.json()['message'])
        self.assertEqual(self.post('mắt').status_code, 200)

    def test_missing_corpus(self):
        from fastapi.testclient import TestClient
        from vsl.api import create_app

        with TestClient(create_app(self.root)) as client:
            self.assertEqual(client.get('/api/health').json()['status'], 'unavailable')
            self.assertEqual(client.post('/api/translate', json={'text': 'Mắt'}).status_code, 503)

    def test_parallel(self):
        repeated = 'Tôi biết, tôi biết.'
        texts = [TEXT, repeated, 'Cái nào là của bạn?']
        with redirect_stdout(io.StringIO()) as output, ThreadPoolExecutor(max_workers=4) as pool:
            baseline = {text: self.post(text) for text in texts}
            for text, response in zip(texts * 3, pool.map(self.post, texts * 3)):
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, baseline[text].content)
            self.assertIs(sys.stdout, output)
        meta = json.loads(baseline[repeated].headers['x-vsl-metadata'])
        self.assertEqual(meta['labels'], ['TÔI', 'BIẾT', 'TÔI', 'BIẾT'])
