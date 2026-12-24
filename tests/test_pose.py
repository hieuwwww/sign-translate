import io
import json
import os
import struct
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from tests.test_catalog import corpus
from tests.test_cli import cli
from vsl import __main__, assets, catalog, video

TEXT = 'Mắt tôi bị đau.'


class PoseCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / 'kết quả.pose'
        self.meta = self.out.with_suffix('.json')

    def invoke(self, rows):
        stdout, stderr = io.StringIO(), io.StringIO()
        argv = ['vsl', 'pose', TEXT, '--output', str(self.out)]
        with patch('sys.argv', argv), patch.object(__main__, '_candidates', return_value=rows), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            try:
                code = __main__.main()
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()


class PoseCommandTests(PoseCase):
    def test_missing_middle(self):
        rows = corpus({assets.member('S010', 'TÔI'): 'missing'})
        code, stdout, stderr = self.invoke(rows)
        self.assertEqual(code, 1, stderr)
        self.assertEqual(json.loads(stdout)['status'], 'blocked')
        self.assertIn('TÔI: missing', json.loads(stdout)['issues'])
        self.assertFalse(self.out.exists() or self.meta.exists())

    def test_arguments_exclude_news_and_require_output(self):
        self.assertIn('pose', cli('--help').stdout)
        self.assertEqual(cli('pose', TEXT).returncode, 2)
        result = cli('pose', TEXT, '--output', self.out, '--news', 'news.csv')
        self.assertIn('--news', result.stderr)

    def test_rollback_does_not_delete_replaced_metadata(self):
        # Both preview formats publish their JSON first. A second writer can replace it.
        movie = self.out.with_suffix('.mp4')
        link = os.link

        def race(source, dest):
            if dest == movie:
                self.meta.unlink()
                self.meta.write_bytes(b'new metadata')
                movie.write_bytes(b'other writer')
            link(source, dest)

        def encode(result, path):
            path.write_bytes(b'preview')
            return result

        with patch.object(video, '_encode', encode), patch('os.link', race):
            with self.assertRaises(FileExistsError):
                video.render(catalog.lookup(corpus(), TEXT), movie)
        self.assertTrue(self.meta.exists())
        self.assertEqual(self.meta.read_bytes(), b'new metadata')
        self.assertEqual(movie.read_bytes(), b'other writer')


class PublicationTests(PoseCase):
    def publish(self, before_preview):
        link = os.link

        def race(source, dest, **kwargs):
            if dest == self.out:
                before_preview()
            link(source, dest, **kwargs)

        def encode(result, path):
            path.write_bytes(b'preview')
            return result

        with patch('os.link', race):
            video.publish({'id': 316}, self.out, encode)

    def test_rollback_preserves_in_place_edits(self):
        def edit():
            self.meta.write_bytes(b'edited in place')
            self.out.write_bytes(b'other preview')

        with self.assertRaises(FileExistsError):
            self.publish(edit)
        self.assertTrue(self.meta.exists())
        self.assertEqual(self.meta.read_bytes(), b'edited in place')
        self.assertEqual(self.out.read_bytes(), b'other preview')

    def test_rollback_preserves_replacement_at_cleanup(self):
        replacement = self.out.parent / 'next.json'
        replacement.write_bytes(b'new owner')

        def concurrent_change(operation):
            def change(path, *args, **kwargs):
                if path == self.meta and replacement.exists():
                    replacement.replace(self.meta)
                return operation(path, *args, **kwargs)
            return change

        # Python 3.10's pathlib caches os.rename and os.unlink at import time.
        with patch.object(Path, 'unlink', concurrent_change(Path.unlink)), \
                patch.object(Path, 'rename', concurrent_change(Path.rename)):
            with self.assertRaises(FileExistsError):
                self.publish(lambda: self.out.write_bytes(b'other preview'))
        self.assertTrue(self.meta.exists())
        self.assertEqual(self.meta.read_bytes(), b'new owner')

    def test_interrupted_publication_can_be_retried(self):
        def interrupt():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.publish(interrupt)
        self.assertFalse(self.meta.exists() or self.out.exists())
        self.publish(lambda: None)
        self.assertEqual(self.out.read_bytes(), b'preview')
        self.assertEqual(json.loads(self.meta.read_bytes()), {'id': 316})

    def test_rollback_keeps_both_versions_if_restore_would_overwrite(self):
        rename = Path.rename

        def compete(src, dest):
            moved = rename(src, dest)
            if src == self.meta:
                self.meta.write_bytes(b'newer')
            return moved

        def edit():
            self.meta.write_bytes(b'edited')
            self.out.write_bytes(b'other preview')

        with patch.object(Path, 'rename', compete), self.assertRaises(OSError) as error:
            self.publish(edit)
        self.assertTrue(self.meta.exists())
        self.assertEqual(self.meta.read_bytes(), b'newer')
        recovered, = self.meta.parent.glob('*/' + self.meta.name)
        self.assertIn(str(recovered), str(error.exception))
        self.assertEqual(recovered.read_bytes(), b'edited')


def sample(marker, fault=None):
    """A MediaPipe skeleton with raised wrists and a distinct face position per sign."""
    import numpy as np
    from pose_format import Pose
    from pose_format.numpy import NumPyPoseBody
    from pose_format.pose_header import PoseHeader, PoseHeaderDimensions
    from pose_format.utils.holistic import holistic_components

    header = PoseHeader(0.2, PoseHeaderDimensions(640, 480, 1000), holistic_components())
    shape = (0 if fault == 'empty' else 20, 1, header.total_points())
    data = np.zeros((*shape, 3), dtype=np.float32)
    conf = np.ones(shape, dtype=np.float32)
    for side, x in [('LEFT', 100), ('RIGHT', 300)]:
        for point, y in [('SHOULDER', 150), ('HIP', 450), ('ELBOW', 200), ('WRIST', 80)]:
            data[:, 0, header.get_point_index('POSE_LANDMARKS', f'{side}_{point}'), :2] = x, y
        if fault == 'no hands':
            start = header.get_point_index(f'{side}_HAND_LANDMARKS', 'WRIST')
            conf[:, 0, start:start + 21] = 0
    data[:, 0, header.get_point_index('FACE_LANDMARKS', '0'), 0] = marker
    if fault == 'nan':
        data[0, 0, 0, 0] = np.nan
    if fault == 'confidence':
        conf[0, 0, 0] = np.nan
    if fault == 'negative':
        conf[0, 0, 0] = -0.1
    if fault == 'overconfident':
        conf[0, 0, 0] = 1.5
    if fault == 'single frame':
        conf[:] = 0
        conf[10] = 1
    if fault == 'short span':
        for side in ['LEFT', 'RIGHT']:
            wrist = header.get_point_index('POSE_LANDMARKS', f'{side}_WRIST')
            conf[:, 0, wrist] = 0
            conf[10, 0, wrist] = 1
    if fault == 'hands outside span':
        for side in ['LEFT', 'RIGHT']:
            wrist = header.get_point_index('POSE_LANDMARKS', f'{side}_WRIST')
            conf[:5, 0, wrist] = conf[15:, 0, wrist] = 0
            start = header.get_point_index(f'{side}_HAND_LANDMARKS', 'WRIST')
            conf[5:15, 0, start:start + 21] = 0
    fps = {'fps': 0, 'capped to one frame': 1}.get(fault, 30)
    body = NumPyPoseBody(fps, data, conf)
    buffer = io.BytesIO()
    Pose(header, body).write(buffer)
    if fault == 'version':
        return struct.pack('<f', 1.0) + buffer.getvalue()[4:]
    if fault == 'component':
        return buffer.getvalue().replace(b'POSE_LANDMARKS', b'BODE_LANDMARKS', 1)
    if fault == 'point':
        return buffer.getvalue().replace(b'LEFT_SHOULDER', b'LEFT_SHOULDEX', 1)
    if fault == 'trailing':
        return buffer.getvalue() + b'junk'
    return buffer.getvalue()[:-5] if fault == 'truncated' else buffer.getvalue()


@unittest.skipUnless(find_spec('pose_format') and find_spec('spoken_to_signed'), 'uv sync --locked')
class PoseExportTests(PoseCase):
    def export(self, fault=None):
        rows = [r for r in corpus() if r.id == 316]
        rows[0].files = ['MẮT.mp4', 'TÔI.mp4', 'ĐAU.mp4']
        markers = {'MẮT.mp4': 100, 'TÔI.mp4': 200, 'ĐAU.mp4': 300}
        run = subprocess.run

        def extractor(cmd, *args, **kwargs):
            if not isinstance(cmd, list) or Path(cmd[0]).name != 'video_to_pose':
                return run(cmd, *args, **kwargs)
            name = Path(cmd[cmd.index('-i') + 1]).name
            path = Path(cmd[cmd.index('-o') + 1])
            path.write_bytes(sample(markers[name], fault if name == 'TÔI.mp4' else None))
            return subprocess.CompletedProcess(cmd, 0, b'', b'')

        # Replace only the expensive external detector, keeping real binary I/O and stitching.
        with patch('subprocess.run', side_effect=extractor):
            return self.invoke(rows)

    def test_order_and_metadata(self):
        from pose_format import Pose

        code, stdout, stderr = self.export()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(json.loads(stdout)['output'], str(self.out))
        result = Pose.read(self.out.read_bytes())
        x = result.body.data[:, 0, result.header.get_point_index('FACE_LANDMARKS', '0'), 0]
        self.assertLess(x[0], x[len(x) // 2])
        self.assertLess(x[len(x) // 2], x[-1])
        meta = json.loads(self.meta.read_text())
        self.assertEqual(meta['files'], ['MẮT.mp4', 'TÔI.mp4', 'ĐAU.mp4'])
        self.assertEqual(meta['ids'], [316])
        self.assertEqual(meta['signer'], 'S010')
        self.assertEqual(meta['status'], 'preview')
        self.assertIn('CC BY 4.0', meta['attribution'])
        self.assertIn('MediaPipe', meta['transformation'])
        self.assertEqual(meta['frames'], len(x))
        self.assertEqual(meta['fps'], 30)
        for name in ['mediapipe', 'spoken-to-signed', 'pose-format']:
            self.assertTrue(meta['versions'][name])

    def test_viewer_keeps_hands_and_torso_inside_one_fixed_frame(self):
        from pose_format import Pose

        code, _, stderr = self.export()
        self.assertEqual(code, 0, stderr)
        pose = Pose.read(self.out.read_bytes())
        visible = pose.body.data[pose.body.confidence > 0, :2]
        self.assertGreater(visible.min(), 0)
        self.assertLess(visible.max(), pose.header.dimensions.width)
        # The actor's proportions must survive the single viewport adjustment.
        def point(name):
            index = pose.header.get_point_index('POSE_LANDMARKS', name)
            return pose.body.data[0, 0, index]

        shoulder = point('LEFT_SHOULDER')
        self.assertAlmostEqual(1.5 * (point('RIGHT_SHOULDER')[0] - shoulder[0]),
                               point('LEFT_HIP')[1] - shoulder[1], places=3)

    def test_bad_pose_blocks_whole_sentence(self):
        for fault in ['truncated', 'version', 'empty', 'fps', 'nan', 'confidence', 'no hands',
                      'negative', 'overconfident', 'component', 'point', 'trailing',
                      'single frame', 'short span', 'hands outside span', 'capped to one frame']:
            with self.subTest(fault=fault):
                self.out = self.out.with_name(f'{fault}.pose')
                self.meta = self.out.with_suffix('.json')
                code, _, stderr = self.export(fault)
                self.assertEqual(code, 2, stderr)
                self.assertIn('TÔI', stderr)
                self.assertFalse(self.out.exists() or self.meta.exists())

    def test_readable_shortened_output_is_not_published(self):
        from pose_format import Pose

        write = Pose.write

        def shorten(pose, stream):
            if not isinstance(stream, io.BytesIO):
                pose = Pose(pose.header, pose.body[:-4])
            write(pose, stream)

        with patch.object(Pose, 'write', shorten):
            code, _, stderr = self.export()
        self.assertEqual(code, 2, stderr)
        self.assertIn('ghép', stderr)
        self.assertFalse(self.out.exists() or self.meta.exists())

    def test_underreported_frame_count_is_not_published(self):
        from pose_format import Pose

        write = Pose.write

        def corrupt_count(pose, stream):
            write(pose, stream)
            if not isinstance(stream, io.BytesIO):
                header = io.BytesIO()
                pose.header.write(header)
                stream.seek(header.tell() + 4)  # v0.2: FPS, frame count, people, tensors
                stream.write(struct.pack('<I', len(pose.body) - 4))

        with patch.object(Pose, 'write', corrupt_count):
            code, _, stderr = self.export()
        self.assertEqual(code, 2, stderr)
        self.assertIn('ghép', stderr)
        self.assertFalse(self.out.exists() or self.meta.exists())

    def test_corrupt_stitched_file_is_not_published(self):
        from pose_format import Pose

        write = Pose.write

        def damage(pose, stream):
            write(pose, stream)
            if not isinstance(stream, io.BytesIO):
                stream.truncate(stream.tell() - 8)

        with patch.object(Pose, 'write', damage):
            code, _, stderr = self.export()
        self.assertEqual(code, 2, stderr)
        self.assertIn('ghép', stderr)
        self.assertFalse(self.out.exists() or self.meta.exists())

    def test_collision(self):
        self.meta.write_bytes(b'previous')
        code, _, stderr = self.export()
        self.assertEqual(code, 2, stderr)
        self.assertIn(self.meta.name, stderr)
        self.assertEqual(self.meta.read_bytes(), b'previous')
        self.assertFalse(self.out.exists())
        self.meta.unlink()
        link = os.link

        def concurrent_writer(source, dest):
            if dest == self.out:
                self.out.write_bytes(b'other')
            link(source, dest)

        with patch('os.link', side_effect=concurrent_writer):
            self.assertEqual(self.export()[0], 2)
        self.assertEqual(self.out.read_bytes(), b'other')
        self.assertFalse(self.meta.exists())
