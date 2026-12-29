import shutil
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from tests.test_api import sentences
from tests.test_motion import signing
from tests.test_pairs import PairCase
from vsl import api, assets, motion, qipedc, qmedia


class MotherTests(PairCase):
    def setUp(self):
        super().setUp()
        self.entries = qipedc._index([
            ('W02110', 'má (giống: mẹ)', 'Mẹ (thường chỉ dùng để xưng gọi).', 'Danh từ', 0),
            ('W02144', 'má', 'Phần hai bên mặt.', 'Danh từ', 0),
            ('W09999', 'bạn (giống: mẹ)', '', 'Danh từ', 0),
        ])
        self.enterContext(patch.object(qipedc, 'load', return_value=self.entries))
        self.enterContext(patch.object(assets, 'sentences', return_value=sentences()))
        frames, self.times = signing()
        self.frames = frames
        detect = self.extract.side_effect

        def capture(source, dest):
            item = detect(source, dest)
            ids = [11, 12, *range(501, 543)]
            item.body.data[:, 0, ids, :2] = frames[:, :, :2]
            item.body.confidence[:, 0, ids] = frames[:, :, 2]
            with dest.open('wb') as out:
                item.write(out)
            return item

        self.extract.side_effect = capture
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            self.assertEqual(qmedia.prepare(self.root, 'local', [])['ready'], 3)

    def test_pre_alias_index_requires_rebuild_instead_of_suggesting_only_cheek(self):
        media = api.dictionary_clips(self.root, self.entries)
        # v2 included the cheek but skipped the long source label for mother.
        np.savez(self.root / motion.INDEX, version=2, keys=[['W02144', media['W02144'].pose_digest]],
                 values=motion.features(self.frames, self.times)[None])
        with TestClient(api.create_app(self.root)) as client:
            response = client.post('/api/suggest', json={'frames': self.frames.tolist(), 'times': self.times.tolist()})
            self.assertEqual(response.status_code, 503, response.json())
            self.assertIn('prepare-motion', response.json()['message'])

    def test_distinct_labels_same_verified_recording_and_exclusion(self):
        self.assertEqual(motion.prepare(self.root)['usable'], 2)
        client = self.enterContext(TestClient(api.create_app(self.root)))
        query = {'frames': self.frames.tolist(), 'times': self.times.tolist()}
        result = client.post('/api/suggest', json=query).json()['suggestions']
        self.assertEqual({s['word']: s['id'] for s in result}, {'mẹ': 'W02110', 'má': 'W02144'})
        with (self.root / qmedia.MEDIA / 'W02110.exclude').open('x'):
            pass
        with TestClient(api.create_app(self.root)) as other:
            self.assertEqual([s['id'] for s in other.post('/api/suggest', json=query).json()['suggestions']],
                             ['W02144'])
            self.assertEqual(other.post('/api/translate', json={'text': 'mẹ'},
                                        headers={'X-VSL-Playback': 'compose'}).status_code, 404)

    def test_query_alias_does_not_change_manifest_or_other_sense(self):
        import json
        client = self.enterContext(TestClient(api.create_app(self.root)))
        headers = {'X-VSL-Playback': 'compose'}
        for name, code in [('Mẹ', 'W02110'), ('má', 'W02144'), ('má (giống: mẹ)', 'W02110')]:
            with self.subTest(name=name):
                response = client.post('/api/translate', json={'text': name}, headers=headers)
                self.assertEqual(response.status_code, 200)
                meta = json.loads(response.headers['X-VSL-Metadata'])
                self.assertEqual(meta['entry'], code)
                self.assertEqual(response.content, (self.root / qmedia.MEDIA / f'{code}.pose').read_bytes())
                rows = client.post('/api/dictionary', json={'text': name}, headers=headers).json()['entries']
                self.assertEqual([(e['id'], e['paired']) for e in rows], [(code, True)])
        combined = client.post('/api/translate', json={'text': 'mẹ má'}, headers=headers)
        self.assertEqual(combined.status_code, 200)
        self.assertEqual(json.loads(combined.headers['X-VSL-Metadata'])['labels'], ['MẸ', 'MÁ'])
        self.assertNotIn('mẹ', self.entries)
        self.assertEqual(len(qmedia.load(self.root, self.entries)), 3)
