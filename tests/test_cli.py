import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

from tests.test_catalog import corpus
from tests.test_news import SAMPLE, color_clip, write_news
from vsl import catalog, video


def cli(*args):
    return subprocess.run([sys.executable, '-m', 'vsl', *args], capture_output=True, text=True)


def frames(path):
    # A single RGB pixel per frame is enough to distinguish the solid-colour test clips.
    data = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-vf', 'scale=1:1',
        '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-',
    ])
    return ['red' if r > b else 'blue' for r, g, b in zip(*[iter(data)] * 3)]


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.red = self.root / 'đỏ một.mp4'
        self.blue = self.root / 'xanh.mp4'
        color_clip(self.red, 'red', 1)
        color_clip(self.blue, 'blue', 1)
        self.hit = catalog.lookup(corpus(), 'Mắt tôi bị đau.')
        self.hit['files'] = [str(self.red), str(self.blue), str(self.red)]
        self.output = self.root / 'result.mp4'
        self.sidecar = self.output.with_suffix('.json')

    def test_render(self):
        video.render(self.hit, self.output)
        self.assertEqual(frames(self.output), ['red'] * 10 + ['blue'] * 10 + ['red'] * 10)
        self.assertAlmostEqual(video.duration(self.output), 3.0)
        streams = subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type',
            '-of', 'csv=p=0', str(self.output),
        ], text=True)
        self.assertEqual(streams.strip(), 'video')
        evidence = json.loads(self.sidecar.read_text())
        self.assertEqual(evidence['ids'], [316])
        self.assertEqual(evidence['files'], self.hit['files'])
        self.assertEqual(evidence['review'], 'unreviewed')
        self.assertIn('CC BY 4.0', evidence['attribution'])
        self.assertIn('zenodo.org', evidence['source'])
        self.assertIn('Parallel-Corpus-Vie-VSL', evidence['corpus'])
        self.assertTrue(evidence['transformation'])

    def test_segment(self):
        video.render(self.hit, self.output)
        table = self.root / 'news.csv'
        write_news(table, dict(SAMPLE, file=self.output.name, sign_start='1', sign_end='1.7'))
        dest = self.root / 'segment.mp4'
        proc = cli('lookup', SAMPLE['text'], '--news', table, '--data', self.root, '--output', dest)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(frames(dest), ['blue'] * 7)
        result = json.loads(dest.with_suffix('.json').read_text())
        self.assertEqual(result['sign'], [1, 1.7])
        self.assertEqual(result['speech'], [0, 0.4])
        self.assertEqual(result['rights_ref'], SAMPLE['rights_ref'])

    def test_reviewed_filename_is_used_verbatim(self):
        table = self.root / 'news.csv'
        name = 'tấm.mp4'
        (self.root / name).write_bytes(self.red.read_bytes())
        for index, raw in enumerate([unicodedata.normalize('NFD', name), ' ' + name]):
            with self.subTest(raw=raw):
                source = self.root / raw
                if source.exists():  # Filesystem treats both names as one file.
                    continue
                source.write_bytes(self.blue.read_bytes())
                write_news(table, dict(SAMPLE, file=raw, sign_start='0', sign_end='1'))
                dest = self.root / f'selected-{index}.mp4'
                proc = cli('lookup', SAMPLE['text'], '--news', table, '--data', self.root,
                           '--output', dest)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(frames(dest), ['blue'] * 10)
                self.assertEqual(json.loads(proc.stdout)['files'], [str(source.resolve())])

    def test_half_open_sign_window_between_frames(self):
        table = self.root / 'news.csv'
        sample = self.root / 'transition.mp4'
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
            'color=red:s=64x48:r=25:d=1[r];color=blue:s=64x48:r=25:d=1[b];'
            '[r][b]concat=n=2:v=1:a=0', '-c:v', 'libx264', str(sample),
        ], check=True)
        for start, end, expected in [('0.03', '1.00', ['red'] * 24),
                                     ('0.02', '1.02', ['red'] * 24 + ['blue'])]:
            with self.subTest(start=start, end=end):
                write_news(table, dict(SAMPLE, file=sample.name, sign_start=start, sign_end=end))
                dest = self.root / f'{start}.mp4'
                proc = cli('lookup', SAMPLE['text'], '--news', table, '--data', self.root,
                           '--output', dest)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(frames(dest), expected)

    def test_no_overwrite(self):
        for target in (self.output, self.sidecar):
            target.write_bytes(b'existing')
            with self.assertRaises(FileExistsError):
                video.render(self.hit, self.output)
            self.assertEqual(target.read_bytes(), b'existing')
            target.unlink()
            self.assertFalse(self.sidecar.exists() or self.output.exists())
        self.blue.write_bytes(b'damaged')
        with self.assertRaises(ValueError):
            video.render(self.hit, self.output)
        self.assertFalse(self.sidecar.exists() or self.output.exists())

    def test_approved_lookup_does_not_depend_on_corrupt_corpus(self):
        table = self.root / 'news.csv'
        write_news(table, dict(SAMPLE, file=self.blue.name, sign_start='0', sign_end='1'))
        (self.root / 'Vie10k.txt').write_bytes(b'wrong corpus')
        (self.root / 'ViSign-v1.dir').write_bytes(b'wrong directory')
        options = ('--data', self.root, '--news', table)
        proc = cli('lookup', SAMPLE['text'], *options, '--output', self.output)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['status'], 'approved')
        self.assertEqual(frames(self.output), ['blue'] * 10)
        fallback = cli('lookup', 'Tôi không biết.', *options)
        self.assertEqual(fallback.returncode, 2)
        self.assertIn('prepare', fallback.stderr)

    @unittest.skipUnless(os.name == 'posix', 'Requires POSIX file size limits')
    def test_failed_report_write_can_be_retried(self):
        table = self.root / 'news.csv'
        write_news(table, dict(SAMPLE, permission='pending'))
        dest = self.root / 'review.json'
        args = ('review', '--data', self.root, '--news', table, '--output', dest)
        program = '''
import resource
from vsl.__main__ import main
resource.setrlimit(resource.RLIMIT_FSIZE, (500, 500))
raise SystemExit(main())
'''
        failed = subprocess.run([sys.executable, '-c', program, *args], capture_output=True)
        self.assertEqual(failed.returncode, 2, failed.stderr)
        self.assertFalse(dest.exists())
        self.assertEqual(cli(*args).returncode, 0)
        data = dest.read_bytes()
        self.assertEqual(json.loads(data)['summary']['blocked_rows'], 1)
        self.assertEqual(cli(*args).returncode, 2)
        self.assertEqual(dest.read_bytes(), data)

    def test_cli(self):
        table = self.root / 'news.csv'
        write_news(table, dict(SAMPLE, permission='pending'))
        options = ('--data', self.root, '--news', table)
        for text, reason in [('Ngoài bảng.', 'not_found'), (SAMPLE['text'], 'blocked')]:
            result = cli('lookup', text, *options, '--output', self.output)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], reason)
            self.assertFalse(self.output.exists() or self.sidecar.exists())
        result = cli('review', *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('permission', json.loads(result.stdout)['queue'][0]['issues'])
        missing = cli('lookup', 'Câu mới', '--data', self.root)
        self.assertEqual(missing.returncode, 2)
        self.assertIn('prepare', missing.stderr)
