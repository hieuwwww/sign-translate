import json
import unittest
from hashlib import sha256
from importlib.util import find_spec
from unittest.mock import patch

from tests.test_api import sentences
from tests.test_lexicon import HAS_POSE
from tests.test_pairs import PairCase, movie
from tests.test_pose import TEXT, sample
from vsl import assets


@unittest.skipUnless(HAS_POSE and find_spec('fastapi') and find_spec('httpx2'), 'uv sync --locked')
class PairedAPI(PairCase):
    def setUp(self):
        super().setUp()
        self.raw = sample(140)
        from vsl import lexicon, video
        self.mp4 = self.root / assets.member('S010', 'BÁC_SĨ')
        self.mp4.parent.mkdir(parents=True)
        video.prepare_clip(self.clip, self.mp4, [0, 20 / 30])
        for label in ('MẮT', 'TÔI', 'ĐAU', 'BÁC_SĨ'):
            self.binary = self.root / f'lexicon/region_03/S010/{label}.pose'
            self.binary.parent.mkdir(parents=True, exist_ok=True)
            self.binary.write_bytes(self.raw)
            record = lexicon._metadata('S010', label, sha256(self.mp4.read_bytes()).hexdigest(),
                                       sha256(self.raw).hexdigest())
            self.binary.with_suffix('.json').write_text(json.dumps(record))

    def client(self):
        from fastapi.testclient import TestClient
        from vsl.api import create_app
        with patch.object(assets, 'sentences', return_value=sentences()):
            return self.enterContext(TestClient(create_app(self.root)))

    def post(self, client, text):
        return client.post('/api/translate', json={'text': text}, headers={'X-VSL-Playback': 'paired'})

    def test_raw_pair(self):
        client = self.client()
        result = self.post(client, 'bác sĩ')
        meta = json.loads(result.headers['X-VSL-Metadata'])
        self.assertIn('video_id', meta)
        self.assertRegex(meta['video_id'], '^[a-f0-9]{64}$')
        self.assertEqual(result.content, self.raw)
        self.assertEqual(meta['coverage']['face'], 1)
        self.assertEqual(meta['frames'], 20)
        url = f"/api/videos/{meta['video_id']}.mp4"
        partial = client.get(url, headers={'Range': 'bytes=3-100'})
        self.assertEqual(partial.status_code, 206)
        self.assertEqual(partial.content, self.mp4.read_bytes()[3:101])
        self.assertEqual(client.get('/api/videos/unknown.mp4').status_code, 404)
        movie(self.mp4, 'blue')
        self.assertNotEqual(client.get(url).status_code, 200)
        self.mp4.unlink()
        self.assertEqual(self.post(client, 'bác sĩ').content, self.raw)
        self.assertEqual(self.post(self.client(), 'bác sĩ').status_code, 200)
        self.binary.write_bytes(sample(4))
        self.assertEqual(self.post(client, 'bác sĩ').status_code, 503)
        self.extract.assert_not_called()

    def test_approved_pair(self):
        self.approve()
        client = self.client()
        result = self.post(client, TEXT)
        meta = json.loads(result.headers['X-VSL-Metadata'])
        self.assertEqual((meta['status'], meta['kind'], meta['signer']), ('approved', 'continuous', 'P01'))
        self.assertEqual(meta['labels'], [TEXT])
        self.assertNotIn('rights_ref', meta)
        self.assertNotIn(str(self.root), str(meta))
        self.assertEqual(meta['frames'], 12)
        url = f"/api/videos/{meta['video_id']}.mp4"
        self.assertEqual(client.get(url).status_code, 200)
        other = self.row | dict(id='p2', signer='P02')
        other['review_key'] = self.prepare(self.row, other)['items'][1]['review_key']
        self.prepare(self.row, other)
        self.assertEqual(self.post(self.client(), TEXT).status_code, 409)
        self.row['text'] = 'Ví dụ bị chặn.'
        self.approve()
        current = self.client()
        self.assertEqual(self.post(current, self.row['text']).status_code, 409)
        self.assertEqual(current.get(url).status_code, 404)
        self.assertEqual(self.post(current, TEXT).status_code, 200)

    def test_broken_index(self):
        client = self.client()
        legacy = client.post('/api/translate', json={'text': TEXT})
        self.assertEqual(self.post(client, TEXT).content, legacy.content)
        self.assertNotIn('video_id', json.loads(self.post(client, TEXT).headers['X-VSL-Metadata']))
        folder = self.root / 'pairs'
        folder.mkdir()
        (folder / 'index.json').write_text('{"records": []}')
        broken = self.client()
        self.assertEqual(self.post(broken, TEXT).status_code, 503)
        self.assertEqual(broken.post('/api/translate', json={'text': TEXT}).status_code, 200)
        self.extract.assert_not_called()
