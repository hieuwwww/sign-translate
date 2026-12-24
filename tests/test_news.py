import csv
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_catalog import corpus
from vsl import catalog, news, video


SAMPLE = {
    'id': 'clip-1', 'source': 'Local test', 'permission': 'allowed', 'rights_ref': 'internal-1',
    'region': 'Thái Nguyên', 'signer': 'P1', 'text': 'Một câu mới.', 'file': 'clip.mp4',
    'speech_start': '0', 'speech_end': '0.4', 'sign_start': '0.8', 'sign_end': '1.8',
    'review': 'approved', 'reviewer': 'R1',
}


def write_news(path, *rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=SAMPLE.keys())
        writer.writeheader()
        writer.writerows(rows)


def color_clip(path, color='red', seconds=2):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
                    f'color=c={color}:s=64x48:r=10:d={seconds}', '-c:v', 'libx264',
                    str(path)], check=True)


class NewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        root = Path(folder.name)
        cls.table = root / 'data' / 'samples.csv'
        cls.table.parent.mkdir()
        color_clip(cls.table.with_name('clip.mp4'))
        (root / 'outside.mp4').write_bytes(cls.table.with_name('clip.mp4').read_bytes())
        cls.table.with_name('link.mp4').symlink_to(root / 'outside.mp4')
        cls.table.with_name('bad.mp4').write_bytes(b'broken')

    def load(self, *rows):
        write_news(self.table, *rows)
        return news.read_news(self.table)

    def test_new_sentence(self):
        entries = self.load(SAMPLE)
        result = catalog.lookup(entries, 'Một câu mới')
        self.assertEqual(result['status'], 'approved')
        self.assertEqual(result['ids'], ['clip-1'])
        self.assertEqual(result['source'], 'Local test')
        self.assertEqual(result['reviewer'], 'R1')
        self.assertEqual(result['rights_ref'], 'internal-1')
        self.assertEqual(result['speech'], [0, 0.4])
        self.assertEqual(result['sign'], [0.8, 1.8])
        self.assertEqual(catalog.report(entries)['summary']['valid_segments'], 1)

    def test_precedence(self):
        text = 'Tôi không biết.'
        row = dict(SAMPLE, text=text)
        result = catalog.lookup(corpus() + self.load(row), text)
        self.assertEqual(result['kind'], 'continuous')
        self.assertNotIn('warning', result)
        pending = self.load(dict(row, review='pending'))
        self.assertEqual(pending[0].file_status, ['unchecked'])
        self.assertEqual(catalog.lookup(corpus() + pending, text)['ids'], [281, 5361])

    def test_rejected(self):
        for column, value, reason in [
            ('permission', 'denied', 'permission'), ('rights_ref', '', 'rights_ref'),
            ('reviewer', '', 'reviewer'), ('review', 'pending', 'review'),
            ('region', 'Hải Phòng', 'region'), ('source', '', 'source'), ('signer', '', 'signer'),
            ('file', '../outside.mp4', 'path'), ('file', 'link.mp4', 'path'),
            ('file', 'bad.mp4', 'invalid_video'), ('file', 'none.mp4', 'missing'),
            ('speech_end', '2.01', 'speech'), ('sign_end', '3', 'sign'),
            ('sign_start', 'NaN', 'sign'), ('speech_end', 'inf', 'speech'),
            ('speech_start', '-1', 'speech'), ('sign_start', '1.8', 'sign'),
            ('sign_end', 'oops', 'sign'),
        ]:
            with self.subTest(column=column, value=value):
                entries = self.load(dict(SAMPLE, **{column: value}))
                hit = catalog.lookup(entries, SAMPLE['text'])
                self.assertEqual(hit['status'], 'blocked')
                self.assertIn(reason, hit['issues'])
                report = catalog.report(entries)
                self.assertIn(reason, report['queue'][0]['issues'])
                self.assertEqual(report['summary']['valid_segments'], 0)

    def test_ambiguous(self):
        row = dict(SAMPLE, text='Tôi không biết.')
        two = self.load(row, dict(row, id='clip-2'))
        result = catalog.lookup(corpus() + two, row['text'])
        self.assertEqual(result['status'], 'ambiguous')
        self.assertEqual(result['ids'], ['clip-1', 'clip-2'])
        self.assertNotIn('files', result)

    def test_truncated_faststart_falls_back_to_complete_clips(self):
        path = self.table.with_name('short.mp4')
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
            'testsrc2=s=128x96:r=25:d=4', '-c:v', 'libx264', '-movflags', '+faststart', str(path),
        ], check=True)
        path.write_bytes(path.read_bytes()[:path.stat().st_size // 4])
        self.assertEqual(video.duration(path), 4.0)  # Header survived the truncation.
        text = 'Tôi không biết.'
        samples = self.load(dict(SAMPLE, text=text, file=path.name, sign_start='2', sign_end='3'))
        self.assertEqual(catalog.report(samples)['summary']['valid_segments'], 0)
        self.assertIn('invalid_video', samples[0].issues)
        self.assertEqual(catalog.lookup(corpus() + samples, text)['ids'], [281, 5361])

    def test_window_with_no_frames_is_blocked(self):
        # The 10 fps file contains no frame starting inside this 10 ms interval.
        samples = self.load(dict(SAMPLE, sign_start='0.02', sign_end='0.03'))
        self.assertIn('sign', samples[0].issues)
        self.assertEqual(catalog.lookup(samples, SAMPLE['text'])['status'], 'blocked')
