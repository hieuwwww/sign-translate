import json
import shutil
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pose_format import Pose

from tests.test_api import sentences
from tests.test_pairs import PairCase
from tests.test_pose import sample
from vsl import api, assets, compose, lexicon, pose, qipedc, qmedia


class CompositionTests(unittest.TestCase):
    def resolve(self, text):
        entries = qipedc._index([('W00347', 'bơi', '', 'Động từ', 0), ('W03055', 'tác động', '', 'Động từ', 0),
                                 ('W01301', 'tác động', '', 'Danh từ', 0), ('D0151B', 'ông bà', '', 'Danh từ', 0),
                                 ('D0112', 'không có', '', 'Ngữ động từ', 0), ('W04056B', 'tôi yêu bạn', '', 'Động từ', 0),
                                 ('D0001', 'tôi ông', '', 'Cụm từ', 0), ('D0002', 'cây', '', 'Danh từ', 0)])
        media = {e['id']: {} for group in entries.values() for e in group if e['id'] != 'D0002'}
        return compose.resolve(text, entries, media, dict.fromkeys(lexicon.keys()))

    def labels(self, text):
        return [part['label'] for part in self.resolve(text)['parts']]

    def test_negation(self):
        self.assertEqual(self.labels('Tôi  không uống .'), ['TÔI', 'UỐNG', 'KHÔNG'])
        self.assertEqual(self.labels('tôi không uống?'), ['TÔI', 'KHÔNG', 'UỐNG'])
        self.assertEqual(self.labels('tôi không bơi'), ['TÔI', 'KHÔNG', 'BƠI'])
        self.assertEqual(self.labels('tôi không không uống'), ['TÔI', 'KHÔNG', 'KHÔNG', 'UỐNG'])
        self.assertEqual(self.labels('tôi không có nước'), ['TÔI', 'KHÔNG CÓ', 'NƯỚC'])

    def test_negation_never_crosses_sentence_boundaries(self):
        for text in ('Tôi không. Uống.', 'Tôi. Không uống', 'Tôi không uống!'):
            with self.subTest(text=text):
                result = self.resolve(text)
                self.assertEqual([p['label'] for p in result['parts']], ['TÔI', 'KHÔNG', 'UỐNG'])
                self.assertEqual(result['rule'], 'literal')

    def test_segmentation(self):
        self.assertEqual(self.labels('tôi ông bà'), ['TÔI', 'ÔNG BÀ'])
        self.assertEqual(self.labels('chúng tôi uống uống'), ['CHÚNG TÔI', 'UỐNG', 'UỐNG'])
        self.assertEqual(self.labels('họ tôi yêu bạn'), ['HỌ', 'TÔI', 'YÊU', 'BẠN'])
        self.assertEqual({p['signer'] for p in self.resolve('tôi mua')['parts']}, {'S010_1'})

    def test_variants(self):
        parts = self.resolve('tôi tác động')['parts']
        self.assertEqual(len(parts), 2)
        self.assertEqual(parts[-1]['id'], 'W01301')

    def test_missing(self):
        self.assertEqual(self.resolve('tôi XYZ nước')['missing'], ['XYZ'])
        self.assertEqual(self.resolve('tôi cây')['missing'], ['cây'])

    def test_mixed_fps_keeps_signs_and_original(self):
        first, second = [Pose.read(sample(x)) for x in (100, 200)]
        second.body.fps = 15
        second.body.data[..., :2] *= 2
        payload, frames, fps = pose.compose([first, second])
        decoded = pose.decode(payload)
        self.assertEqual((frames, fps), (len(decoded.body), 30))
        self.assertGreaterEqual(frames, 60)
        self.assertEqual(len(second.body), 20)
        self.assertAlmostEqual(decoded.body.data[0, 0, 11, 0], decoded.body.data[-1, 0, 11, 0], places=3)

    def test_transitions_count_towards_frame_limit(self):
        # Three 20-frame signs and two four-frame joins.
        items = [Pose.read(sample(x)) for x in (100, 200, 300)]
        with patch.object(pose, 'MAX_COMPOSE_FRAMES', 68):
            self.assertEqual(pose.compose(items)[1], 68)
        with patch.object(pose, 'MAX_COMPOSE_FRAMES', 67), self.assertRaises(OverflowError):
            pose.compose(items)


class CompositionAPI(PairCase):
    def test_sentences_tagged_as_verbs_are_for_whole_lookup_only(self):
        sentences_by_id = {'D0139': 'tôi yêu bạn ấy', 'W04056B': 'tôi yêu bạn'}
        entries = qipedc._index([(code, text, '', 'Động từ', 0) for code, text in sentences_by_id.items()] +
                                [('D0151B', 'ông bà', '', 'Danh từ', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=entries))
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            self.assertEqual(qmedia.prepare(self.root, 'local', [])['ready'], 3)
        with patch.object(assets, 'sentences', return_value=sentences()):
            client = self.enterContext(TestClient(api.create_app(self.root)))
        headers = {'X-VSL-Playback': 'compose'}
        for code, text in sentences_by_id.items():
            with self.subTest(code=code):
                whole = client.post('/api/translate', json={'text': text}, headers=headers)
                self.assertEqual(json.loads(whole.headers['X-VSL-Metadata'])['entry'], code)
                longer = client.post('/api/translate', json={'text': 'ông bà ' + text}, headers=headers)
                self.assertEqual(longer.status_code, 404)
                self.assertIn(text, longer.json()['message'])

    def test_api(self):
        entries = qipedc._index([('W01122B', 'đặc biệt', '', 'Tính từ', 0), ('W01122', 'đặc biệt', '', 'Tính từ', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=entries))
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            self.assertEqual(qmedia.prepare(self.root, 'local', [])['ready'], 2)
        with patch.object(assets, 'sentences', return_value=sentences()):
            client = self.enterContext(TestClient(api.create_app(self.root)))
        headers = {'X-VSL-Playback': 'compose'}

        def post(text, **extra):
            return client.post('/api/translate', json={'text': text}, headers=headers | extra)

        self.assertEqual(post('Ví dụ bị chặn.').status_code, 409)
        self.assertEqual(post('đặc biệt', **{'X-VSL-Entry': 'other'}).status_code, 404)
        self.assertEqual(post('đặc biệt lạ').status_code, 404)
        self.assertIn('lạ', post('đặc biệt lạ').json()['message'])
        self.assertEqual(post('đặc biệt ' * 20).status_code, 422)
        group = client.post('/api/dictionary', json={'text': 'đặc biệt'}, headers=headers).json()['entries']
        self.assertTrue(all(e['paired'] for e in group))
        for code, extra in [('W01122B', {}), ('W01122', {'X-VSL-Entry': 'W01122'})]:
            result = post('đặc biệt', **extra)
            meta = json.loads(result.headers['X-VSL-Metadata'])
            self.assertEqual(meta['entry'], code)
            self.assertEqual(len(pose.decode(result.content).body), 30)
            partial = client.get(f"/api/videos/{meta['video_id']}.mp4", headers={'Range': 'bytes=1-16'})
            self.assertEqual((partial.status_code, partial.content), (206, (self.root/qmedia.MEDIA/f'{code}.mp4').read_bytes()[1:17]))
        joined = post('đặc biệt đặc biệt')
        self.assertNotIn('video_id', json.loads(joined.headers['X-VSL-Metadata']))
        self.assertGreaterEqual(len(pose.decode(joined.content).body), 60)
        (self.root/qmedia.MEDIA/'W01122B.pose').write_bytes(b'corrupt')
        self.assertEqual(post('đặc biệt').status_code, 503)
        self.assertEqual(post('đặc biệt đặc biệt').status_code, 503)
