import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from tests.test_api import sentences
from tests.test_grammar import parse
from tests.test_lexicon import prepare_clips
from tests.test_pose import sample
from vsl import api, assets, compose, lexicon, pose, qipedc, vncorenlp


class SignOrderTests(unittest.TestCase):
    def test_comma_does_not_hide_a_day_after_a_daypart(self):
        words = parse('Buổi/N/5/tmp sáng/N/1/nmod hôm_qua/N/1/nmod tôi/P/5/sub uống/V/0/root nước/N/5/dob')
        entries = qipedc._index([('W00368B', 'buổi sáng', '', 'Danh từ', 0)])
        result = compose.resolve('Buổi sáng hôm qua, tôi uống nước.', entries, {'W00368B': {}},
                                 dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual(result['missing'], [])
        self.assertEqual([p.get('key') or p['id'] for p in result['parts']],
                         ['W00368B', 'HÔM_QUA', 'TÔI', 'NƯỚC', 'UỐNG'])

    def test_comma_after_valid_time_does_not_hide_a_fixed_phrase_or_missing_marker(self):
        words = parse('Hôm_qua/N/4/tmp tôi/P/4/sub vừa/R/4/adv uống/V/0/root nước/N/4/dob')
        result = compose.resolve('Hôm qua, tôi vừa uống nước.', {}, {}, dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual((result['parts'], result['missing']), ([], ['vừa']))
        words = parse('Hôm_qua/N/4/tmp tôi/P/4/sub không/R/4/adv có/V/0/root nước/N/4/dob')
        entries = qipedc._index([('D0112', 'không có', '', 'Ngữ động từ', 0)])
        result = compose.resolve('Hôm qua, tôi không có nước.', entries, {'D0112': {}},
                                 dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual([p['label'] for p in result['parts']], ['HÔM QUA', 'TÔI', 'KHÔNG CÓ', 'NƯỚC'])
        self.assertEqual(result['rule'], 'literal')

    def resolve(self, tags, punctuation=''):
        entries = qipedc._index([
            ('W02757B', 'quả táo', '', 'Danh từ', 0), ('D0531', '2', '', 'Số từ', 0),
            ('D0538', '9', '', 'Số từ', 0), ('W00616', 'chín', '', 'Tính từ', 0),
            ('W03669B', 'trước', '', 'Tính từ', 0),
            ('D0112', 'không có', '', 'Ngữ động từ', 0), ('D0457', 'nước mắm', '', 'Danh từ', 0),
            ('W00001', 'nước mắm', '', 'Danh từ', 0), ('W00001B', 'nước mắm', '', 'Danh từ', 0),
            ('W00002', 'không nghe lời', '', 'Động từ', 0), ('W00003', 'không nghe', '', 'Động từ', 0),
        ])
        media = {e['id']: {} for group in entries.values() for e in group}
        words = parse(tags)
        text = ' '.join(w.text for w in words) + punctuation
        return compose.resolve(text, entries, media, dict.fromkeys(lexicon.keys()), analyze=lambda _: words)

    def test_object_preserves_dictionary_variant_and_repeated_words(self):
        result = self.resolve('Chúng_tôi/P/3/sub không/R/3/adv uống/V/0/root nước_mắm/N/3/dob')
        self.assertEqual([p['label'] for p in result['parts']], ['CHÚNG TÔI', 'NƯỚC MẮM', 'UỐNG', 'KHÔNG'])
        self.assertEqual(result['parts'][1]['id'], 'W00001B')
        repeated = self.resolve('Tôi/P/2/sub uống/V/0/root nước/N/2/dob nước/N/3/nmod')
        self.assertEqual([p['label'] for p in repeated['parts']], ['TÔI', 'NƯỚC', 'NƯỚC', 'UỐNG'])

    def test_numbers_select_digits_not_adjectives(self):
        for number, code in [('Hai', 'D0531'), ('Chín', 'D0538')]:
            result = self.resolve(f'{number}/M/2/det quả/Nc/0/root táo/N/2/nmod')
            self.assertEqual([p['id'] for p in result['parts']], ['W02757B', code])
            self.assertEqual(result['rule'], 'number')
        ripe = self.resolve('quả/Nc/0/root táo/N/1/nmod chín/A/1/nmod')
        self.assertEqual([p['id'] for p in ripe['parts']], ['W02757B', 'W00616'])

    def test_elapsed_days_select_number_signs(self):
        for count, code in [('Hai', 'D0531'), ('Chín', 'D0538')]:
            with self.subTest(count=count):
                result = self.resolve(f'{count}/M/2/det ngày/N/5/tmp trước/A/2/nmod '
                                      'tôi/P/5/sub uống/V/0/root nước/N/5/dob')
                self.assertEqual([p.get('key') or p['id'] for p in result['parts']],
                                 [code, 'NGÀY', 'W03669B', 'TÔI', 'NƯỚC', 'UỐNG'])

    def test_time_first_keeps_chosen_signs_digit_and_missing_word(self):
        result = self.resolve('Tôi/P/3/sub đã/R/3/adv mua/V/0/root chín/M/5/det quả/Nc/3/dob '
                              'táo/N/5/nmod hôm_qua/N/5/tmp')
        self.assertEqual([p.get('key') or p['id'] for p in result['parts']],
                         ['HÔM_QUA', 'TÔI', 'W02757B', 'D0538', 'MUA'])
        self.assertEqual(result['rule'], 'object')
        missing = self.resolve('Sáng/N/4/tmp nay/P/1/det tôi/P/4/sub uống/V/0/root nước/N/4/dob')
        self.assertEqual((missing['missing'], missing['parts']), (['Sáng', 'nay'], []))

    def test_keep_fixed_sign_if_an_order_would_split_it(self):
        for tags, expected in [
            ('Tôi/P/3/sub không/R/3/adv có/V/0/root nước/N/3/dob', ['TÔI', 'KHÔNG CÓ', 'NƯỚC']),
            ('Tôi/P/3/sub không/R/3/adv nghe/V/0/root lời/N/3/dob', ['TÔI', 'KHÔNG NGHE LỜI']),
        ]:
            result = self.resolve(tags)
            self.assertEqual([p['label'] for p in result['parts']], expected)
            self.assertEqual(result['rule'], 'literal')

    def test_reduce_only_marked_words_and_do_not_play_incomplete_sentence(self):
        result = self.resolve('Tôi/P/3/sub đã/R/3/adv uống/V/0/root nước/N/3/dob')
        self.assertEqual([p['label'] for p in result['parts']], ['TÔI', 'NƯỚC', 'UỐNG'])
        result = self.resolve('Tôi/P/3/sub đã/R/3/adv uống/V/0/root XYZ/N/3/dob')
        self.assertEqual((result['parts'], result['missing']), ([], ['XYZ']))

    def test_loaded_parser_rejecting_input_does_not_guess_an_order(self):
        result = compose.resolve('tôi không uống', {}, {}, dict.fromkeys(lexicon.keys()), analyze=lambda _: [])
        self.assertEqual(result['rule'], 'literal')
        self.assertEqual([p['label'] for p in result['parts']], ['TÔI', 'KHÔNG', 'UỐNG'])

    def test_missing_recency_marker_prevents_playing_a_different_sentence(self):
        result = self.resolve('Tôi/P/3/sub vừa/R/3/adv uống/V/0/root nước/N/3/dob')
        self.assertEqual((result['missing'], result['parts']), (['vừa'], []))


class PlaybackTest(unittest.TestCase):
    def test_time_positions_and_comma_play_identical_pose_sequences(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        keys = ['HÔM_QUA', 'TÔI', 'NƯỚC', 'UỐNG']
        clips = {('S010', label): sample(100 + 50*i) for i, label in enumerate(keys)}
        prepare_clips(root, clips)
        expected, _, _ = pose.compose([pose.decode(data) for data in clips.values()])
        examples = {
            'Hôm qua, tôi uống nước.': 'Hôm_qua/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob',
            'Tôi hôm qua uống nước': 'Tôi/P/3/sub hôm_qua/N/3/tmp uống/V/0/root nước/N/3/dob',
            'Tôi uống nước hôm qua': 'Tôi/P/2/sub uống/V/0/root nước/N/2/dob hôm_qua/N/3/nmod',
        }
        analyze = Mock()
        with patch.object(assets, 'sentences', return_value=sentences()), patch.object(qipedc, 'load', return_value={}), \
                patch.object(vncorenlp, 'load', return_value=analyze), TestClient(api.create_app(root)) as client:
            for text, tags in examples.items():
                with self.subTest(text=text):
                    analyze.return_value = parse(tags)
                    response = client.post('/api/translate', json={'text': text}, headers={'X-VSL-Playback': 'compose'})
                    self.assertEqual(response.status_code, 200)
                    meta = json.loads(response.headers['X-VSL-Metadata'])
                    self.assertEqual((meta['rule'], meta['labels']), ('object', ['HÔM QUA', 'TÔI', 'NƯỚC', 'UỐNG']))
                    self.assertEqual([p['key'] for p in meta['parts']], keys)
                    self.assertEqual(response.content, expected)

    def test_api_still_plays_b5_negation_when_model_access_is_denied(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        prepare_clips(root, {('S010', label): sample(x) for label, x in
                             [('TÔI', 100), ('KHÔNG', 150), ('UỐNG', 200)]})
        stat = Path.stat

        def deny_jar(path, *args, **kwargs):
            if path.name == vncorenlp.JAR:
                raise PermissionError('no access')
            return stat(path, *args, **kwargs)

        with patch.object(assets, 'sentences', return_value=sentences()), patch.object(qipedc, 'load', return_value={}), \
                patch.object(Path, 'stat', deny_jar), self.assertLogs('vsl.vncorenlp', 'WARNING'):
            app = api.create_app(root)
        with TestClient(app) as client:
            response = client.post('/api/translate', json={'text': 'Tôi không uống'},
                                   headers={'X-VSL-Playback': 'compose'})
            self.assertEqual(response.status_code, 200)
            meta = json.loads(response.headers['X-VSL-Metadata'])
            self.assertEqual((meta['rule'], meta['labels']), ('negative', ['TÔI', 'UỐNG', 'KHÔNG']))

    def test_api_loads_parser_once_and_reorders_pose_bytes_after_exact_lookup(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        markers = {'TÔI': 100, 'KHÔNG': 150, 'UỐNG': 200, 'NƯỚC': 250, 'BIẾT': 300}
        prepare_clips(root, {('S010', label): sample(x) for label, x in markers.items()})
        shutil.rmtree(root / 'ViSign-v1')
        analyze = Mock(return_value=parse('Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob'))
        with patch.object(assets, 'sentences', return_value=sentences()), patch.object(qipedc, 'load', return_value={}), \
                patch.object(vncorenlp, 'load', return_value=analyze) as load, TestClient(api.create_app(root)) as client:
            def post(text, mode='compose'):
                return client.post('/api/translate', json={'text': text}, headers={'X-VSL-Playback': mode})

            self.assertEqual(post('Ví dụ bị chặn.').status_code, 409)
            self.assertEqual(post('Tôi không uống nước', 'paired').status_code, 404)
            self.assertEqual(json.loads(post('Tôi không biết.').headers['X-VSL-Metadata'])['kind'], 'sentence')
            analyze.assert_not_called()
            for text in ('Tôi không uống nước', 'Tôi không uống nước.'):
                response = post(text)
                self.assertEqual(response.status_code, 200)
                meta = json.loads(response.headers['X-VSL-Metadata'])
                self.assertEqual(meta['labels'], ['TÔI', 'NƯỚC', 'UỐNG', 'KHÔNG'])
                self.assertEqual([p['key'] for p in meta['parts']], meta['labels'])
                self.assertEqual((meta['rule'], meta['signer']), ('negative', 'S010'))
                self.assertNotIn('video_id', meta)
                # Each source has a distinct face-to-shoulder offset. Sample the middle of each sign.
                decoded = pose.decode(response.content)
                face = decoded.header.get_point_index('FACE_LANDMARKS', '0')
                data = decoded.body.data[10::24, 0, :, 0]
                self.assertEqual((data[:, face] - data[:, 11]).tolist(), [0, 150, 100, 50])
            load.assert_called_once_with(root)
            self.assertEqual(analyze.call_count, 2)
