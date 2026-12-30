import shutil
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from tests.test_api import sentences
from tests.test_pairs import PairCase
from vsl import api, assets, motion, qipedc, qmedia


def signing():
    frames = np.zeros((30, 44, 3))
    frames[:, 0] = [400, 180, 1]
    frames[:, 1] = [240, 180, 1]
    frames[:, 23:, 0] = np.linspace(260, 360, 30)[:, None]
    frames[:, 23:, 1] = 200 - np.arange(21) * 3
    frames[:, 23:, 2] = 1
    return frames, np.arange(30) / 30


class MotionTests(PairCase):
    def test_word_prefers_the_signed_core_but_still_rejects_a_fragment(self):
        query = motion.features(*signing())
        lift, core, fragment = np.stack([query] * 3)
        # A has a different approach/release. B has a sustained mismatch.
        lift[:4, 1, 1] += .36
        lift[-4:, 1, 1] -= .36
        core[4:-4, 1, 1] += .12
        fragment[:8, 1, 1] += 1
        fragment[-8:, 1, 1] += 1
        rows = [dict(word=w) for w in 'abc']
        values = np.stack([lift, core, fragment])
        for projection in (None, motion.events.project(values)):
            result = motion.suggest(query, rows, values, projection)
            self.assertEqual([row['word'] for row in result], ['a', 'b'])

    def test_word_distinguishes_an_edge_on_hand_from_a_wider_palm(self):
        frames, times = signing()
        query = motion.features(frames, times)
        shifted = frames.copy()
        shifted[:, 23:, 0] += 13
        # The other candidate matches the wrist exactly but spreads the
        # index and little fingers. The centroid of all fingers is unchanged.
        frames[:, [29, 31], 0] += 11
        frames[:, [41, 43], 0] -= 11
        values = np.stack([motion.features(shifted, times), motion.features(frames, times)])
        result = motion.suggest(query, [{'word': 'a'}, {'word': 'b'}], values)
        self.assertEqual(result[0]['word'], 'a')

    def test_rest_padding_and_edge_hits_do_not_shift_signing_phases(self):
        frames, times = signing()
        padding = np.repeat(frames[:1], 12, axis=0)
        padding[:, 23:, 1] += 95
        padding[::2, 23:, 0] += 2
        for rest in ('low', 'isolated'):
            if rest == 'isolated':
                padding[:, 23:, 2] = 0
                padding[3, 23:, 2] = 1
                padding[3, 23:, 0] += 170
            padded = np.concatenate([padding, frames, padding[::-1]])
            clock = np.arange(len(padded)) / 30
            for sequence in (False, True):
                with self.subTest(rest=rest, sequence=sequence):
                    expected = motion.features(frames, times, sequence=sequence)
                    observed = motion.features(padded, clock, sequence=sequence)
                    np.testing.assert_allclose(observed, expected, atol=1e-6)

    def test_invariance(self):
        frames, times = signing()
        expected = motion.features(frames, times)
        frames[:, :, :2] = frames[:, :, :2] * 2.1 + [43, -80]
        np.testing.assert_allclose(expected, motion.features(frames, times * 1.7 + 5), atol=1e-5)
        # Missing hands may have arbitrary coordinates, never treat them as measurements.
        frames[:, 2:23, :2] = 100
        np.testing.assert_allclose(expected, motion.features(frames, times), atol=1e-5)
        # Sway throughout the gesture must not change the hand path relative to the shoulders.
        frames[:, :, 0] += np.linspace(-120, 120, len(times))[:, None]
        np.testing.assert_allclose(expected, motion.features(frames, times), atol=1e-5)

    def test_missing_hands(self):
        frames, times = signing()
        with self.assertRaises(ValueError):
            motion.features(np.repeat(frames[:1], 30, axis=0), times)
        with self.assertRaises(ValueError):
            motion.features(frames, times[::-1])
        frames[:, 23:, 2] = 0
        with self.assertRaises(ValueError):
            motion.features(frames, times)

    def test_disconnected_holds_are_not_motion(self):
        for gap in ('missing', 'lowered'):
            frames, times = signing()
            if gap == 'missing':
                frames[10:20, 23:, 2] = 0
            else:
                frames[10:20, 23:, 1] += 180
            for sequence in (False, True):
                with self.subTest(gap=gap, sequence=sequence):
                    # Real travel on either side remains observable even after a tracking loss.
                    self.assertTrue(motion.features(frames, times, sequence=sequence)[:, 1, 0].any())
                    holds = frames.copy()
                    holds[:10] = frames[0]
                    holds[20:] = frames[-1]
                    with self.assertRaisesRegex(ValueError, 'chuyển động'):
                        motion.features(holds, times, sequence=sequence)

    def test_gap_sampling_does_not_invent_intermediate_wrists(self):
        for start, stop in ((10, 20), (7, 21)):
            frames, times = signing()
            frames[start:stop, 23:, 2] = 0
            # Both runs have genuine motion. The middle positions were never seen.
            left = (frames[start - 1, 23, 0] - 320) / 160
            right = (frames[stop, 23, 0] - 320) / 160
            for sequence in (False, True):
                with self.subTest(start=start, sequence=sequence):
                    hand = motion.features(frames, times, sequence=sequence)[:, 1]
                    x = hand[hand[:, 0] > 0, 1]
                    self.assertLess(x.min(), left)
                    self.assertGreater(x.max(), right)
                    self.assertFalse(((x > left + 1e-6) & (x < right - 1e-6)).any(), x)
                    # In a compressed sequence the gap need not be at the midpoint.
                    visible = np.flatnonzero(hand[:, 0])
                    cut = np.searchsorted(x, (left + right) / 2)
                    self.assertGreater(visible[cut] - visible[cut - 1], 1)

    def test_pauses_do_not_displace_observed_endpoints_in_a_short_sentence(self):
        frames, times = signing()
        frames[10:20, 23:, 2] = 0
        # A brief peak at each end of the pause must not be smoothed away
        # to make room for empty frames on the sentence grid.
        frames[[9, 20], 23:, 1] -= 80
        hand = motion.features(frames, times, sequence=True)[:, 1]
        peaks = np.flatnonzero(hand[:, 2] < -.37)
        self.assertEqual(len(peaks), 2)
        self.assertFalse(hand[peaks[0] + 1:peaks[1], 0].any())
        self.assertEqual(hand[:, 0].sum(), 20)

    def test_one_finger_motion_survives_but_jitter_and_a_single_spike_do_not(self):
        frames, times = signing()
        frames[:] = frames[0]
        for sequence in (False, True):
            with self.subTest(sequence=sequence):
                jitter = frames.copy()
                jitter[::2, 31, 1] -= 2
                with self.assertRaisesRegex(ValueError, 'chuyển động'):
                    motion.features(jitter, times, sequence=sequence)
                jitter[4, 31, 1] -= 160
                with self.assertRaisesRegex(ValueError, 'chuyển động'):
                    motion.features(jitter[:8], times[:8], sequence=sequence)
                flex = frames.copy()
                flex[::2, 31, 1] -= 28
                hand = motion.features(flex, times, sequence=sequence)[:, 1]
                self.assertGreater(np.ptp(hand[:, 10]), .15)

    def test_partial_tracking_at_lower_frame_rate(self):
        # A raised hand briefly obscured near the mouth. Dropping alternate
        # frames loses the final lowering motion and shifts the last visible peak.
        f, t = signing()
        f, t = f[:23], t[:23]
        f[:, 23:, 0] = 320 + 160 * np.interp(np.arange(23), [0, 6, 11, 16, 19, 22], [-.49, -.54, -.27, -.17, -.02, -.03])[:, None]
        f[:, 23:, 1] += 160 * np.interp(np.arange(23), [0, 6, 11, 16, 19, 22], [.84, .16, -.64, -.84, -.21, -.20])[:, None] - 20
        f[11:19, 23:, 1] += np.arange(21) * 9
        f[19:, 23:, 1] -= np.arange(21) * 4
        f[[7, 8, 9, 10, 12, 13, 15, 18, 20, 22], 23:, 2] = 0
        index = motion.features(f, t)[None]
        result = motion.suggest(motion.features(f[::2], t[::2]), [{'word': 'uống'}], index)
        self.assertEqual(result, [{'word': 'uống'}])

    def test_suggestions(self):
        entries = qipedc._index([('D0151B', 'ông bà', '', 'Danh từ', 0), ('D0151', 'ông bà', '', 'Danh từ', 0),
                                 ('W04056B', 'tôi yêu bạn', '', 'Động từ', 0), ('D0370', 'mệt không?', '', 'Câu hỏi', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=entries))
        self.enterContext(patch.object(assets, 'sentences', return_value=sentences()))
        frames, times = signing()
        original = self.extract.side_effect

        def detector(mp4, dest):
            item = original(mp4, dest)
            for source, target in [(0, 11), (1, 12), *zip(range(2, 44), range(501, 543))]:
                item.body.data[:, 0, target, :2] = frames[:, source, :2]
                item.body.confidence[:, 0, target] = frames[:, source, 2]
            with dest.open('wb') as out:
                item.write(out)
            return item

        self.extract.side_effect = detector
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            self.assertEqual(qmedia.prepare(self.root, 'local', [])['ready'], 4)
        self.assertEqual(motion.prepare(self.root)['usable'], 2)
        client = self.enterContext(TestClient(api.create_app(self.root)))

        def post(points, t=times):
            return client.post('/api/suggest', json={'frames': points.tolist(), 'times': t.tolist()})

        response = post(frames, times * 0.8).json()
        self.assertTrue(response['signwriting']['fsw'].startswith('M'))
        results = response['suggestions']
        self.assertEqual([r['word'] for r in results], ['ông bà'])
        self.assertEqual(results[0]['id'], 'D0151B')
        self.assertEqual(client.get('/api/videos/' + results[0]['video_id'] + '.mp4').status_code, 200)
        self.assertEqual(post(frames[:, :-1]).status_code, 422)
        self.assertEqual(post(frames, times * 30).status_code, 422)
        self.assertEqual(post(frames[:1]).status_code, 422)
        flex = np.repeat(frames[:1], len(times), axis=0)
        flex[::2, 31, 1] -= 28
        finger = post(flex)
        self.assertEqual(finger.status_code, 200, finger.text)
        self.assertGreater(len(finger.json()['signwriting']['times']), 1)
        interrupted = frames.copy()
        interrupted[:15] = frames[0]
        interrupted[15:] = frames[-1]
        for clock in (times + 2 * (times >= .5), times * .2 + .3 * (times >= .5)):
            with self.subTest(gap=clock[15] - clock[14]):
                rejected = post(interrupted, clock)
                self.assertEqual(rejected.status_code, 422)
                self.assertIn('gián đoạn', rejected.json()['message'])
        # Move the shoulders exactly as far as the visible hand: no actual sign.
        sway = frames.copy()
        sway[:, :2, 0] += np.linspace(-50, 50, len(times))[:, None]
        rejected = post(sway)
        self.assertEqual(rejected.status_code, 422, rejected.json())
        self.assertIn('chuyển động', rejected.json()['message'])
        frames[:, 23:, 0] += 320
        self.assertEqual(post(frames).json()['suggestions'], [])
        for code in ['D0151', 'D0151B']:
            (self.root / qmedia.MEDIA / f'{code}.exclude').touch()
        empty = self.enterContext(TestClient(api.create_app(self.root)))
        self.assertEqual(empty.post('/api/suggest', json={'frames': frames.tolist(), 'times': times.tolist()}).status_code, 503)

    def test_rejects_legacy_clip_centered_index(self):
        entries = qipedc._index([('D0151B', 'ông bà', '', 'Danh từ', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=entries))
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            qmedia.prepare(self.root, 'local', [])
        media = api.dictionary_clips(self.root, entries)
        keys = [['D0151B', media['D0151B'].pose_digest]]
        for version in (1, 3, 4):  # clip-centred, untrimmed edges or interpolation over gaps
            with self.subTest(version=version):
                np.savez(self.root / motion.INDEX, version=version, keys=keys, values=motion.features(*signing())[None])
                candidates, _ = motion.load(self.root, {}, media, entries)
                self.assertEqual(candidates, [])
