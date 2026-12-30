import json
import re
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from tests.test_motion import signing
from tests.test_pairs import PairCase
from vsl import events, motion, qipedc, qmedia


class EventTests(unittest.TestCase):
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
    def test_each_checked_take_including_a_sentence_has_its_own_draft(self):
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
