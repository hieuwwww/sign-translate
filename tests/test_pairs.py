import csv
import subprocess
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from tests.test_lexicon import HAS_POSE
from tests.test_pose import sample
from vsl import video


def movie(path, color='red', *, drop_until=None):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i',
                    f'color=c={color}:s=640x480:r=30:d=1', '-f', 'lavfi', '-i', 'anullsrc=d=1',
                    '-vf', f'select=not(between(n\\,9\\,{drop_until}))' if drop_until else 'null', '-vsync', '0',
                    '-c:v', 'libx264', '-threads', '1', '-c:a', 'aac', str(path)], check=True)


class PairCase(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec('vsl.pairs'), 'Chưa có công cụ nhập cặp MP4–pose')
        from vsl import pairs, pose
        self.pairs = pairs
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip = self.root / ' đoạn ký.mp4'
        movie(self.clip)
        self.table = self.root / 'data.csv'
        self.row = dict(id='p1', source='Nguồn thử', region='Thái Nguyên', permission='allowed',
                        rights_ref='Nội bộ 1', signer='P01', text='Mắt tôi bị đau.', file=self.clip.name,
                        sign_start='0.1', sign_end='0.5', review='pending', reviewer='', review_key='')
        self.missing = set()

        # Only replace the expensive detector. The stream, frame alignment, binary
        # round trip, cache, approval process and resulting HTTP files are real.
        def detector(source, dest):
            from pose_format import Pose
            from pose_format.numpy import NumPyPoseBody
            import numpy as np

            model = Pose.read(sample(234))
            length = len(video.probe(source, decode=True).timestamps)
            frames = np.arange(length) % 20
            model.body = NumPyPoseBody(30, model.body.data[frames], model.body.confidence[frames])
            for name in self.missing:
                c = next(c for c in model.header.components if c.name == name)
                first = model.header.get_point_index(name, c.points[0])
                model.body.confidence[:, :, first:first+len(c.points)] = 0
            with dest.open('wb') as out:
                model.write(out)
            return pose.decode(dest.read_bytes())

        self.extract = self.enterContext(patch.object(pose, 'extract', side_effect=detector))

    def prepare(self, *rows):
        with self.table.open('w', newline='', encoding='utf-8-sig') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(self.row))
            writer.writeheader()
            writer.writerows(rows)
        return self.pairs.prepare(self.root, self.table)

    def approve(self):
        item = self.prepare(self.row)['items'][0]
        self.row.update(review='approved', review_key=item['review_key'], reviewer='R01')
        return self.prepare(self.row)


@unittest.skipUnless(HAS_POSE, 'uv sync --locked')
class PairTests(PairCase):
    def test_review_and_reuse(self):
        first = self.prepare(self.row)
        self.assertEqual((first['extracted'], first['pending'], first['issues']), (1, 1, []))
        self.assertEqual(self.pairs.load(self.root), [])
        self.row.update(review='approved', review_key=first['items'][0]['review_key'], reviewer='R01')
        second = self.prepare(self.row)
        self.assertEqual((second['reused'], second['ready'], self.extract.call_count), (1, 1, 1))
        self.assertEqual(len(self.pairs.load(self.root)), 1)
        for changes in [dict(text='Chữ mới'), dict(sign_start='0.2'), dict(region='Không ghi vùng')]:
            self.prepare(self.row | changes)
            self.assertEqual(self.pairs.load(self.root), [])
        movie(self.clip, 'blue')
        self.assertEqual(self.prepare(self.row)['pending'], 1)
        self.assertEqual(self.pairs.load(self.root), [])

    def test_rights_and_snapshot(self):
        self.approve()
        self.extract.reset_mock()
        for rows in [(self.row | dict(permission='pending'),), (self.row | dict(rights_ref=''),),
                     (self.row, self.row), (self.row | dict(file='../blocked.mp4'),), ()]:
            with patch.object(video, 'probe', side_effect=AssertionError('Opened unapproved input')):
                result = self.prepare(*rows)
            self.assertEqual(bool(result['issues']), bool(rows))
            self.assertEqual(self.pairs.load(self.root), [])
        self.extract.assert_not_called()

    def test_interruption_and_invalid_table_preserve_index(self):
        self.approve()
        old = self.pairs.load(self.root)
        self.table.write_text('id,file\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.pairs.prepare(self.root, self.table)
        self.assertEqual(self.pairs.load(self.root), old)
        self.extract.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.prepare(self.row | dict(sign_start='0.2'))
        self.assertEqual(self.pairs.load(self.root), old)

    def test_concurrent_import_cannot_replace_pending_snapshot(self):
        extract = self.extract.side_effect

        def during_import(source, dest):
            with self.assertRaisesRegex(ValueError, 'đang'):
                self.prepare()
            return extract(source, dest)

        self.extract.side_effect = during_import
        self.assertEqual(self.prepare(self.row)['extracted'], 1)

    def test_quality(self):
        self.missing = {'RIGHT_HAND_LANDMARKS'}
        report = self.approve()
        self.assertEqual(report['ready'], 1)
        item, = report['items']
        self.assertEqual((item['frames'], item['fps']), (12, 30))
        self.assertEqual(item['coverage'], dict(face=1, left=1, right=0, hands=1))
        dest, = (self.root / 'pairs').glob('*.mp4')
        streams = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name',
                                           '-of', 'csv=p=0', str(dest)]).splitlines()
        self.assertEqual(streams, [b'h264'])
        from vsl import pose
        with self.assertRaises(ValueError):
            self.pairs.inspect_clip(dest, pose.decode(sample(234)))
        self.missing.add('FACE_LANDMARKS')
        self.row.update(sign_start='0.2')
        self.assertEqual(self.approve()['pending'], 1)
        self.assertEqual(self.pairs.load(self.root), [])
        self.missing.add('LEFT_HAND_LANDMARKS')
        self.assertTrue(self.prepare(self.row | dict(sign_end='0.6'))['issues'])

    def test_vfr_gap_does_not_extend_selected_interval(self):
        movie(self.clip, drop_until=20)  # PTS jumps from 8/30 to 21/30 s.
        self.row.update(sign_start='0', sign_end='0.3')
        item, = self.approve()['items']
        self.assertEqual(item['frame_range'], [0, 9])
        self.assertEqual(item['frames'], 9)
        clip = self.root / 'pairs' / f"{item['video_sha256']}.mp4"
        self.assertAlmostEqual(video.duration(clip), 0.3)

    def test_vfr_start_inside_gap_cannot_silently_lose_time(self):
        movie(self.clip, drop_until=20)
        self.assertTrue(self.prepare(self.row | dict(sign_start='0.3', sign_end='0.9'))['issues'])

    def test_reimport_replaces_overlong_vfr_pair_before_approval(self):
        movie(self.clip, drop_until=20)
        self.row.update(sign_start='0', sign_end='0.3')
        # Emulate a previous encoder that extended the last frame to the next PTS.
        encode = video.prepare_clip
        with patch.object(video, 'prepare_clip', side_effect=lambda src, out, sign: encode(src, out, [0, 0.7])):
            self.approve()
        self.assertEqual(self.pairs.load(self.root), [])
        fixed = self.prepare(self.row)
        self.assertEqual((fixed['extracted'], fixed['pending'], fixed['ready']), (1, 1, 0))
        self.assertEqual(fixed['items'][0]['frames'], 9)

    def test_vfr_and_corrupt_input(self):
        movie(self.clip, drop_until=9)
        raw = self.clip.read_bytes()
        full = self.row | dict(sign_start='', sign_end='')
        result = self.prepare(full)
        self.assertEqual(result['issues'], [])
        self.assertEqual(result['items'][0]['frames'], 30)
        self.assertEqual(self.clip.read_bytes(), raw)
        for end in ['0.1', 'nan', '2', '']:
            self.assertTrue(self.prepare(self.row | dict(sign_end=end))['issues'])
        self.clip.write_bytes(raw[:100])
        self.assertTrue(self.prepare(full)['issues'])
