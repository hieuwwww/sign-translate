import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from tests.test_motion import signing
from vsl import api, catalog, motion


def path(start, end):
    frames, _ = signing()
    frames[:, 23:, 0] = 320 + 160 * np.linspace(start, end, len(frames))[:, None]
    return frames


def example(*parts):
    frames = np.concatenate(parts)
    return {'frames': frames.tolist(), 'times': (np.arange(len(frames)) / 20).tolist()}


def word(points):
    return motion.features(points, np.arange(len(points)) / 30)


class SentenceTests(unittest.TestCase):
    def test_matching_wrist_endpoints_with_different_fingers_is_not_a_sentence(self):
        points = path(-1, 1)
        refs = api.sentence.directional([('ref', 'tôi', 'yêu', 'bạn', word(points))])
        # Same hand path, different flexion of index, middle and ring fingers.
        points[:, [31, 35, 39], 1] -= 26
        self.assertEqual(api.sentence.recognize(word(points), refs), [])

    def test_no_choice_between_indistinguishable_participants(self):
        query = word(path(-1, 1))
        refs = api.sentence.directional([('a', 'tôi', 'yêu', 'bạn', query),
                                         ('b', 'bạn ấy', 'yêu', 'bạn', query)])
        self.assertEqual(api.sentence.recognize(query, refs), [])

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def client(self, records, words):
        rows = [catalog.Candidate(i, text, 'S010', labels, [], [], issues)
                for i, (text, labels, issues) in enumerate(records, 1)]
        dictionary = [{'id': 'S010:' + label, 'word': label.lower(), 'source': 'ViSign'} for label in words]
        with patch.object(api.assets, 'sentences', return_value=[]), \
                patch.object(catalog, 'isolated', return_value=rows), \
                patch.object(motion, 'load', return_value=(dictionary, np.array([word(p) for p in words.values()]))):
            return self.enterContext(TestClient(api.create_app(self.root)))

    def test_aligns_order_variable_speed_and_preserves_alternatives(self):
        a, b, c = path(-1, -.6), path(-.3, .3), path(.9, .5)
        client = self.client([('Tôi không biết .', ['TÔI', 'BIẾT', 'KHÔNG'], []),
                              ('Tôi không biết à ?', ['TÔI', 'BIẾT', 'KHÔNG'], []),
                              ('Tôi không biết.', ['TÔI', 'BIẾT', 'KHÔNG'], []),
                              ('Không biết tôi .', ['KHÔNG', 'BIẾT', 'TÔI'], []),
                              ('Sai.', ['TÔI', 'BIẾT'], ['quarantined'])], {'TÔI': a, 'BIẾT': b, 'KHÔNG': c})
        response = client.post('/api/sentence', json=example(a[::2], b, c))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers['cache-control'], 'no-store')
        options = response.json()['suggestions']
        self.assertEqual([o['text'] for o in options], ['Tôi không biết.', 'Tôi không biết à?'])
        self.assertEqual(options[0]['labels'], ['TÔI', 'BIẾT', 'KHÔNG'])
        self.assertEqual(options[0]['method'], 'sequence')
        self.assertEqual(client.post('/api/sentence', json=example(c, b, a)).json()['suggestions'][0]['text'], 'Không biết tôi.')
        for wrong in (example(a), example(a, b), example(c, c, c), example(path(2, 3))):
            self.assertEqual(client.post('/api/sentence', json=wrong).json()['suggestions'], [])

    def test_missing_words_cannot_shorten_a_sentence_and_input_is_bounded(self):
        a = path(-1, -.6)
        client = self.client([('Câu thiếu.', ['TÔI', 'BIẾT'], []), ('Tôi.', ['TÔI'], [])], {'TÔI': a})
        data = example(a)
        self.assertEqual(client.post('/api/sentence', json=data).status_code, 503)
        for bad in [dict(data, filename='dap-an.mp4'), dict(data, times=[1]*30), dict(data, times=list(range(30))),
                    dict(data, frames=data['frames'][:-1]), example(*([a]*13)), example(a[:3])]:
            response = client.post('/api/sentence', json=bad)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()['code'], 'invalid_gesture')
            self.assertNotIn('dap-an', response.text)

    def test_slow_start_and_fast_finish_within_each_sign(self):
        left, right = path(-1.2, 1.2), path(1.2, -1.2)
        right[:, 23:, 1] -= 140  # the return sweep is at a different height
        client = self.client([('Đi học.', ['ĐI', 'HỌC'], [])], {'ĐI': left, 'HỌC': right})
        # The hands pass the same positions in order, but accelerate during each sweep.
        ramp = np.round(np.linspace(0, 1, 30) ** 1.7 * 29).astype(int)
        result = client.post('/api/sentence', json=example(left[ramp], right[ramp]))
        self.assertEqual([x['text'] for x in result.json()['suggestions']], ['Đi học.'])
        for bad in (example(right[ramp], left[ramp]), example(left[ramp]), example(left, left)):
            self.assertEqual(client.post('/api/sentence', json=bad).json()['suggestions'], [])

    def test_roles_can_come_from_two_distinct_recordings(self):
        self.assertTrue(hasattr(api, 'sentence'), 'Thiếu bộ giải mã câu')
        a, b, c = path(-1, -.6), path(-.3, .3), path(.9, .5)
        references = api.sentence.directional([
            ('a', 'bạn ấy', 'yêu', 'bạn', word(np.concatenate([a, b]))),
            ('b', 'bạn', 'yêu', 'tôi', word(np.concatenate([b, c]))),
            ('c', 'tôi', 'yêu', 'bạn ấy', word(np.concatenate([c, a])))])
        options = api.sentence.recognize(word(np.concatenate([a, c])), references)
        self.assertEqual(options[0]['text'], 'Bạn ấy yêu tôi.')
        self.assertEqual(options[0]['references'], ['a', 'b'])
        self.assertEqual(options[0]['method'], 'direction')
        self.assertEqual(api.sentence.recognize(word(a), references), [])

    def test_repeated_signs_and_invalid_tracking(self):
        a, b = path(-1, -.6), path(.6, 1)
        client = self.client([('Đi ngủ đi.', ['ĐI', 'NGỦ', 'ĐI'], [])], {'ĐI': a, 'NGỦ': b})
        response = client.post('/api/sentence', json=example(a, b, a))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['suggestions'][0]['text'], 'Đi ngủ đi.')
        a[:, 23:, 2] = 0
        response = client.post('/api/sentence', json=example(a))
        self.assertEqual(response.status_code, 422)
        self.assertIn('bàn tay', response.json()['message'])
