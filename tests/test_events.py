import json
import re
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from tests.test_motion import signing
from tests.test_pairs import PairCase
from tests.test_sentence import path, word
from vsl import api, events, motion, qipedc, qmedia, sentence


class EventTests(unittest.TestCase):
    def test_sparse_moving_pair_is_not_a_stationary_edge_detection(self):
        frames, times = signing()
        times *= 2  # 15 Hz: two observations can span a real turn
        frames[:] = frames[0]
        frames[:, 23:, 2] = 0
        frames[2:4, 23:, 2] = frames[8:20, 23:, 2] = frames[25:27, 23:, 2] = 1
        frames[[2, 25, 26], 23:, 1] += 20
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [times[2], times[8]])
        self.assertEqual(draft['fsw'].count('S22a'), 1)

    def test_sparse_lift_and_release_need_a_confirming_point_beyond_the_gap(self):
        frames, times = signing()
        frames[:] = frames[0]
        times *= 2
        frames[:, 23:, 2] = 0
        frames[9:21, 23:, 2] = 1
        frames[[7, 23], 23:, 2] = 1
        frames[[7, 23], 23:, 1] += 75
        self.assertEqual(events.draft(motion.normalized(frames, times), times)['times'], [times[9]])
        # The lower points confirm the direction but must not be transcribed.
        frames[[6, 24], 23:, 2] = 1
        frames[[6, 24], 23:, 1] += 160
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [times[7], times[9], times[23]])
        self.assertNotIn('S22a', draft['fsw'])
        # At full rate a single edge hit among many missing frames is noise.
        self.assertEqual(events.draft(motion.normalized(frames, times / 2), times / 2)['times'], [times[9] / 2])

    def test_sparse_release_with_a_brief_hand_swap_does_not_draw_across_it(self):
        frames, times = signing()
        times *= 2
        frames[:] = frames[0]
        frames[12:, 23:, 2] = 0
        frames[13, 2:23] = frames[0, 23:]  # other hand detected instead
        frames[[13, 14, 16], 23:, 2] = 1
        frames[13, 23:, 1] += 160  # idle wrist on the opposite side
        frames[14, 23:, 1] += 30
        frames[16, 23:, 1] += 80
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [0., times[14]])
        self.assertNotIn('S22a', draft['fsw'])

    def test_brief_reacquisition_after_prolonged_loss_is_not_a_sign_endpoint(self):
        frames, times = signing()
        frames[10:27, 23:, 2] = 0
        # Three frames at 30 Hz, separated by over half a second from the sign.
        frames[27:, 23:, 1] -= 90
        for order in (frames, frames[::-1]):
            track = motion.normalized(order, times)
            draft = events.draft(track, times)
            self.assertEqual(len(draft['times']), 2)
            self.assertTrue((motion.resample(track, times)[:, 1, 2] > 0).all())
        sparse = motion.features(frames[1::2], times[1::2])
        self.assertTrue((sparse[:, 1, 2] > 0).all())
        # A clearly moving wrist is stronger evidence than a brief detection.
        frames[29, 23:, 1] -= 22
        self.assertLess(motion.features(frames[1::2], times[1::2])[-1, 1, 2], -.5)
        # The same three frames near the rest of the movement are supported.
        frames[12:15] = frames[27:]
        frames[27:, 23:, 2] = 0
        self.assertIn(times[12], events.draft(motion.normalized(frames, times), times)['times'])

    def test_brief_observations_supported_by_nearby_hands_survive(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[2, 23:, 2] = 0  # a brief occlusion during the lift
        frames[20:, 23:, 2] = 0
        frames[25:27, 23:, 2] = 1
        frames[25:27, 23:, 0] += 120
        frames[27, 2:23] = frames[26, 23:]  # tracker swaps hands on exit
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [0., times[3], times[25]])
        self.assertNotIn('S22a', draft['fsw'])

    def test_low_sign_requires_wrist_and_finger_motion_in_the_same_run(self):
        frames, times = signing()
        frames[:, 23:, 1] += 180
        track = motion.normalized(frames, times)
        self.assertFalse(events.draft(track, times)['fsw'], 'arm sway alone is not a sign')
        frames[15:, 24:, 1] -= 30
        track = motion.normalized(frames, times)
        self.assertIn('S22a', events.draft(track, times)['fsw'])
        self.assertTrue(motion.resample(track, times)[:, 1, 0].all())
        frames[14:16, 23:, 2] = 0
        self.assertFalse(events.draft(motion.normalized(frames, times), times)['fsw'])

    def test_rest_and_isolated_hits_do_not_extend_the_draft(self):
        frames, times = signing()
        frames[:] = frames[0]
        times = 4 + times * 2
        frames[:, 2:23] = frames[:, 23:]
        frames[:, 2:23, 1] += 180  # idle second hand, still in view
        frames[:, 23:, 2] = 0
        frames[[2, 27, 28], 23:, 2] = 1  # brief edge detections
        frames[10:15, 23:, 2] = frames[20:25, 23:, 2] = 1
        frames[20:25, 23:, 0] += 110
        # An isolated frame inside the gap is below the confidence cut-off.
        frames[17, 23:, 2] = .39
        track = motion.normalized(frames, times)
        draft = events.draft(track, times)
        self.assertEqual(draft['times'], [times[10], times[20]])
        self.assertEqual(draft['fsw'].count('S'), 2)
        self.assertTrue(track[:, 0, 0].all(), 'Trimming must not mutate the source')

    def test_no_signwriting_from_low_rest_or_arrow_across_a_lowered_hand(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[:, 23:, 1] += 180
        self.assertEqual(events.draft(motion.normalized(frames, times), times), {'fsw': '', 'times': []})
        frames[:10, 23:, 1] -= 180
        frames[20:, 23:, 1] -= 180
        frames[20:, 23:, 0] += 80
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [0, times[20]])
        self.assertNotIn('S22a', draft['fsw'])

    def test_low_sign_with_slow_travel_is_not_a_series_of_overlapping_rests(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[:, 23:, 1] += 95
        # A sweep across the abdomen: under .05 shoulder widths per 200 ms,
        # but more than a full event over the uninterrupted low movement.
        for axis in (0, 1):
            sweep = frames.copy()
            sweep[:, 23:, axis] += np.linspace(-15, 15, len(times))[:, None]
            for step in (1, 2):
                with self.subTest(axis=axis, step=step):
                    track = motion.normalized(sweep[::step], times[::step])
                    self.assertIn('S22a', events.draft(track, times[::step])['fsw'])
                    self.assertTrue(motion.resample(track, times[::step])[:, 1, 0].all())

    def test_low_pause_separates_holds_without_erasing_finger_motion(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[10:20, 23:, 1] += 95  # still visible, just below the signing area
        frames[10:20:2, 23:, 0] += 2
        frames[20:, 23:, 0] += 80
        track = motion.normalized(frames, times)
        draft = events.draft(track, times)
        self.assertEqual(draft['times'], [0, times[20]])
        self.assertNotIn('S22a', draft['fsw'])
        for sequence in (False, True):
            with self.assertRaisesRegex(ValueError, 'chuyển động'):
                motion.resample(track, times, sequence=sequence)
        frames[10:20:2, 31, 1] -= 28
        self.assertTrue(events.active_hands(motion.normalized(frames, times), times)[:, 1].all())

    def test_quiet_boundary_is_independent_of_clock_origin(self):
        frames, times = signing()
        times = 2 * times + .5 / 15
        frames[-4:] = frames[-1]
        frames[-4:, 23:, 1] += 95
        track = motion.normalized(frames, times)
        for offset in (0, 1):
            with self.subTest(offset=offset):
                seen = events.active_hands(track, times + offset)
                self.assertFalse(seen[-4:].any(), 'four frames at 15 Hz span exactly 200 ms')
        times[-1] -= .001
        self.assertTrue(events.active_hands(track, times)[-4:, 1].all())
        # A final frame just after the qualifying window is still the same rest.
        times[-4:] = [1.75, 1.85, 1.95, 1.96]
        self.assertFalse(events.active_hands(track, times)[-4:].any())

    def test_still_low_padding_is_not_a_finger_sign_or_a_raised_hold(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[:, 23:, 1] += 95  # low, but above the hard visibility cut-off
        frames[::2, 23:, 0] += 2
        frames[10:20, 23:, 1] -= 120
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'], [times[10]])
        # A low hand actively flexing one finger is not a resting prefix.
        frames[:10:2, 31, 1] -= 28
        draft = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(draft['times'][0], 0.)
        self.assertEqual(draft['times'][-1], times[10])

    def test_draft_does_not_join_stationary_holds_across_capture_outage(self):
        frames, times = signing()
        frames[:15] = frames[0]
        frames[15:] = frames[-1]
        times[15:] += 2
        for distance in (100, 12):
            with self.subTest(distance=distance):
                # The smaller jump is below the event threshold but above the arrow threshold.
                frames[15:, 23:, 0] = frames[0, 23:, 0] + distance
                draft = events.draft(motion.normalized(frames, times), times)
                self.assertEqual(draft['times'], [0, 2.5])
                self.assertNotIn('S22a', draft['fsw'])

    def test_holding_with_pixel_jitter_is_not_repetition(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[::2, 31, 1] += 2
        self.assertEqual(events.draft(motion.normalized(frames, times), times)['times'], [0])
        frames[:, 23:, 0] += np.arange(len(frames))[:, None]
        self.assertGreater(len(events.split(motion.normalized(frames, times))), 1)

    def test_segment_filter_keeps_every_boundary_in_a_possible_complete_reading(self):
        # Two plausible splits (4+5 and 5+4), with both repetitions needed.
        grid = np.zeros((9, 2, 24), dtype=np.float32)
        grid[:, 1] = .5
        viable = sentence.feasible(grid, [(0, 0), (1, 0)])
        intervals = set(zip(*np.nonzero(viable[0])))
        self.assertEqual(intervals, {(0, 4), (0, 5), (4, 9), (5, 9)})
        self.assertFalse(viable[1].any())
        # A cheap fragment cannot stand in for the start or end of a sign.
        grid[3, 0, -1] = .6
        grid[4, 0, 0] = .6
        grid[:4, 0, :] += .12
        self.assertFalse(sentence.feasible(grid, [(0, 0)])[0, 0, 4])

    def test_bounds_do_not_discard_partial_tracking_or_close_alternatives(self):
        rng = np.random.default_rng(83)
        a, b = word(path(-1, -.6)), word(path(.4, .8))
        values = np.stack([a, b, a + .002, word(path(2, 3))])
        values[2, ..., 0] = a[..., 0]
        query = np.concatenate([a, b])
        query[7:15, 0, 0] = 1
        query[:, :, 1:] += rng.normal(0, .025, query[:, :, 1:].shape)
        lower = events.bounds(query, events.project(values))
        cost, union = motion.costs(query[:, None, None], values)
        exact = cost.sum(axis=-1) / np.maximum(1, union.sum(axis=-1))
        self.assertTrue((lower <= exact + 1e-5).all())
        paths = [(0, 1), (2, 1), (1, 0), (0, 3)]
        self.assertEqual(events.shortlist(lower, paths), paths[:2])
        options = {k: {'one': {'text': str(k)}} for k in paths}
        self.assertEqual(sentence.match_sequence(query, sentence.Index(options, values, [])), [])

    def test_word_pruning_preserves_close_matches_and_ties(self):
        query = word(path(-1, .5))
        values = np.stack([query, query, word(path(2, 3)), word(path(-1, .3)), word(path(-.9, .5))])
        candidates = [dict(word=x) for x in ['a', 'b', 'c', 'd', 'e']]
        result = motion.suggest(query, candidates, values, events.project(values))
        self.assertEqual([row['word'] for row in result], ['a', 'b', 'e'])

    def test_turn_and_occlusion(self):
        frames, times = signing()
        frames[15:] = frames[14::-1]
        result = events.draft(motion.normalized(frames, times), times)
        # Image right then left is signer's left then right. Right-hand black arrows.
        arrows = re.findall('S22a0(.)', result['fsw'])
        self.assertRegex(''.join(arrows), '^2+6+$')
        self.assertEqual(len(result['times']), len(result['fsw'].split()))
        self.assertLess(len(result['times']), len(times) // 2)
        self.assertTrue(np.all(np.diff(result['times']) > 0))
        frames[:10] = frames[0]
        frames[10:20, 23:, 2] = 0
        frames[20:] = frames[20]
        result = events.draft(motion.normalized(frames, times), times)
        self.assertNotIn('S22a', result['fsw'])
        self.assertEqual(result['times'], [0, times[20]])

    def test_static_hand_and_change_in_fingers(self):
        frames, times = signing()
        frames[:] = frames[0]
        frames[:, 23:] = frames[:, 23:24]
        frames[15:, 31, 1] -= 30  # index tip
        result = events.draft(motion.normalized(frames, times), times)
        self.assertEqual(result['times'], [0, .5])
        self.assertRegex(result['fsw'], r'^M\d{3}x\d{3}S203\w\w\d{3}x\d{3} M\d{3}x\d{3}S100')
        frames[:, :, :2] = frames[:, :, :2] * 2 + [10, -12]
        self.assertEqual(events.draft(motion.normalized(frames, times), times), result)
        frames[:, 2:23] = frames[:, 23:]
        self.assertEqual(events.draft(motion.normalized(frames, times), times)['fsw'].count('S100'), 2)


class InventoryTests(PairCase):
    def prepare_recordings(self):
        entries = qipedc._index([('D0140', 'bạn ấy yêu tôi', '', 'Câu hỏi', 0),
                                 ('W02110', 'mẹ', '', 'Danh từ', 0)])
        self.enterContext(patch.object(qipedc, 'load', return_value=entries))
        original = self.extract.side_effect

        def detector(mp4, dest):
            item = original(mp4, dest)
            points, _ = signing()
            for i, j in enumerate([11, 12, *range(501, 543)]):
                item.body.data[:, 0, j, :2] = points[:, i, :2]
                item.body.confidence[:, 0, j] = points[:, i, 2]
            with dest.open('wb') as out:
                item.write(out)
            return item

        self.extract.side_effect = detector
        with patch.object(qmedia, '_download', side_effect=lambda url, dest: shutil.copyfile(self.clip, dest)):
            self.assertEqual(qmedia.prepare(self.root, 'local', [])['ready'], 2)
        report = motion.prepare(self.root)
        self.assertEqual((report['usable'], report['drafts']), (1, 2))
        return entries

    def test_cached_words_require_current_pose_and_video_even_at_the_same_size(self):
        entries = self.prepare_recordings()

        def suggestions_after_restart():
            clips = api.dictionary_clips(self.root, entries)
            words, values = motion.load(self.root, {}, clips, entries)
            return [r['id'] for r in motion.suggest(motion.features(*signing()), words, values)]

        self.assertEqual(suggestions_after_restart(), ['W02110'])
        for ext in ('.pose', '.mp4'):
            with self.subTest(ext=ext):
                file = self.root / qmedia.MEDIA / ('W02110' + ext)
                original = file.read_bytes()
                file.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
                try:
                    self.assertEqual(suggestions_after_restart(), [])
                finally:
                    file.write_bytes(original)

    def test_each_checked_take_including_a_sentence_has_its_own_draft(self):
        self.prepare_recordings()
        inventory = self.root / 'signwriting.jsonl'
        records = [json.loads(line) for line in inventory.read_text().splitlines()]
        self.assertEqual({r['id'] for r in records}, {'D0140', 'W02110'})
        for record in records:
            self.assertTrue(record['fsw'].startswith('M'))
            self.assertEqual(record['pose_sha256'], self.pairs.digest(self.root / qmedia.MEDIA / (record['id'] + '.pose')))
        (self.root / qmedia.MEDIA / 'W02110.exclude').touch()
        (self.root / qmedia.MEDIA / 'D0140.pose').write_bytes(b'changed')
        self.assertEqual(motion.prepare(self.root)['drafts'], 0)
        self.assertEqual(inventory.read_text(), '')
