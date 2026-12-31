import json
import shutil
from unittest.mock import patch

from fastapi.testclient import TestClient

from tests.test_api import sentences
from tests.test_lexicon import prepare_clips
from tests.test_pairs import PairCase
from tests.test_pose import sample
from tests.test_qipedc import SAMPLE
from vsl import api, assets, compose, pose, qipedc, qmedia
from vsl.pose import extract as extract_visign


class RegionalPlayback(PairCase):
    def visign(self, *labels):
        # PairCase's detector probes real MP4s. The tiny ViSign archive has its own detector.
        with patch.object(pose, 'extract', extract_visign):
            code, report = prepare_clips(self.root, {('S010', label): sample(150) for label in labels})
            self.assertEqual(code, 0, report)

    def test_region(self):
        rows = SAMPLE + [['W00110N', 'bạn', '', 'Danh từ', 0], ['W04056N', 'tôi yêu bạn', '', 'Động từ', 0]]
        catalog = qipedc._index(rows, all_regions=True)
        self.enterContext(patch.object(qipedc, 'load', return_value=catalog))
        self.enterContext(patch.object(assets, 'sentences', return_value=sentences()))
        self.visign('BẠN', 'TÔI')
        with patch.object(qmedia, '_download', side_effect=lambda url, path: shutil.copyfile(self.clip, path)):
            qmedia.prepare(self.root, 'local', ['W01122B', 'W01122', 'W01122T', 'W03531N', 'W00110N', 'W04056N'])
        client = self.enterContext(TestClient(api.create_app(self.root)))

        def post(text, region=None, path='translate', **headers):
            data = {'text': text}
            if region is not None:
                data['region'] = region
            return client.post('/api/' + path, json=data, headers={'X-VSL-Playback': 'compose', **headers})

        def metadata(text, region=None):
            r = post(text, region)
            self.assertEqual(r.status_code, 200, r.content[:100])
            return json.loads(r.headers['X-VSL-Metadata'])

        self.assertEqual(metadata('đặc biệt', 'T')['entry'], 'W01122T')
        self.assertEqual(metadata('đặc biệt', 'N')['entry'], 'W01122')
        self.assertEqual(metadata('đặc biệt')['entry'], 'W01122B')
        self.assertEqual(metadata('trái nghĩa', 'N')['entry'], 'W03531N')
        self.assertEqual(metadata('bạn', 'N')['entry'], 'W00110N')
        self.assertEqual(metadata('tôi yêu bạn', 'N')['entry'], 'W04056N')
        self.assertEqual([p['id'] for p in metadata('bạn đặc biệt', 'N')['parts']], ['W00110N', 'W01122'])
        self.assertEqual([p['region'] for p in metadata('tôi đặc biệt', 'T')['parts']], ['Thái Nguyên', 'T'])
        self.assertEqual([e['id'] for e in post('đặc biệt', 'T', 'dictionary').json()['entries']],
                         ['W01122T', 'W01122'])
        self.assertEqual(post('trái nghĩa', 'T', 'dictionary').json()['entries'], [])
        self.assertEqual(post('đặc biệt', 'T', **{'X-VSL-Entry': 'W01122B'}).status_code, 404)
        self.assertEqual(post('đặc biệt', 'X').status_code, 422)
        self.assertEqual(post('Ví dụ bị chặn.', 'T').status_code, 409)
        self.assertEqual(post('Trùng.', 'N').status_code, 409)
        (self.root / qmedia.MEDIA / 'W01122T.pose').write_bytes(b'changed')
        with TestClient(api.create_app(self.root)) as fresh:
            client = fresh
            self.assertEqual(metadata('đặc biệt', 'T')['entry'], 'W01122')

    def test_region_preserves_corpus_order_and_marks_fallback(self):
        rows = sentences()
        rows[164] = 'Bạn chạy.'
        catalog = qipedc._index([('W00110N', 'bạn', '', 'Danh từ', 0)], all_regions=True)
        self.enterContext(patch.object(qipedc, 'load', return_value=catalog))
        self.enterContext(patch.object(assets, 'sentences', return_value=rows))
        self.visign('CHẠY')
        with patch.object(qmedia, '_download', side_effect=lambda url, path: shutil.copyfile(self.clip, path)):
            qmedia.prepare(self.root, 'local', ['W00110N'])
        with TestClient(api.create_app(self.root)) as client:
            r = client.post('/api/translate', json={'text': 'Bạn chạy', 'region': 'N'},
                            headers={'X-VSL-Playback': 'compose'})
            self.assertEqual(r.status_code, 200, r.content[:100])
            meta = json.loads(r.headers['X-VSL-Metadata'])
            self.assertEqual(meta['rule'], 'corpus')
            parts = meta['parts']
            self.assertEqual([(p['label'], p['region']) for p in parts], [('BẠN', 'N'), ('CHẠY', 'Thái Nguyên')])

    def test_punctuation_and_one_sign_corpus_substitution_keep_the_verified_pair(self):
        rows = sentences()
        rows[149] = 'Chạy !'
        catalog = qipedc._index([('W01122T', 'đặc biệt', '', 'Tính từ', 0),
                                 ('W00501', 'chạy', '', 'Động từ', 0)], all_regions=True)
        self.enterContext(patch.object(qipedc, 'load', return_value=catalog))
        self.enterContext(patch.object(assets, 'sentences', return_value=rows))
        with patch.object(qmedia, '_download', side_effect=lambda url, path: shutil.copyfile(self.clip, path)):
            qmedia.prepare(self.root, 'local', ['W01122T', 'W00501'])
        client = self.enterContext(TestClient(api.create_app(self.root)))

        def translate(text):
            r = client.post('/api/translate', json={'text': text, 'region': 'T'})
            self.assertEqual(r.status_code, 200, r.content[:100])
            return r.content, json.loads(r.headers['X-VSL-Metadata'])

        for text, code in [('đặc biệt!', 'W01122T'), ('Chạy!', 'W00501')]:
            with self.subTest(text=text):
                payload, meta = translate(text)
                self.assertEqual(meta['parts'][0]['id'], code)
                self.assertEqual(payload, (self.root / qmedia.MEDIA / f'{code}.pose').read_bytes())
                self.assertIn('video_id', meta)
                self.assertEqual(meta['frames'], len(pose.decode(payload).body))
                mp4 = client.get(f"/api/videos/{meta['video_id']}.mp4")
                self.assertEqual(mp4.content, (self.root / qmedia.MEDIA / f'{code}.mp4').read_bytes())
        self.assertNotIn('video_id', translate('chạy đặc biệt')[1])
        (self.root / qmedia.MEDIA / 'W01122T.pose').write_bytes(b'changed')
        self.assertEqual(client.post('/api/translate', json={'text': 'đặc biệt!', 'region': 'T'}).status_code, 503)

    def test_sentence_variants_cannot_become_phrase_fragments(self):
        for region in 'TN':
            code = 'W04056' + region
            entries = qipedc._index([(code, 'tôi yêu bạn', '', 'Động từ', 0)], all_regions=True)
            result = compose.resolve('tôi yêu bạn tôi yêu bạn', entries, {code: {}}, {}, region=region)
            self.assertEqual(result['parts'], [])
