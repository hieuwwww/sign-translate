import hashlib
import http.client
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from vsl import assets


class Response(io.BytesIO):
    def __init__(self, status, content_range, data):
        super().__init__(data)
        self.status = status
        self.headers = {'Content-Range': content_range}

    def read(self, size=-1):
        if self.status == 200 or size < 0:
            raise AssertionError('Would download the entire archive')
        return super().read(size)


class AssetTests(unittest.TestCase):
    def test_interrupted_range_is_retried_without_accepting_partial_bytes(self):
        def part(data):
            return Response(206, 'bytes 2-4/18209623330', data)

        with assets.ZipWindow(b'previous', 10) as window:
            with patch.object(assets, 'urlopen', side_effect=[
                http.client.IncompleteRead(b'a'), part(b'ab'), part(b'abc'),
            ]):
                window.load(2, 5)
            window.seek(2)
            self.assertEqual(window.read(), b'abc')
            with patch.object(assets, 'urlopen', side_effect=[part(b'a') for _ in range(3)]):
                with self.assertRaises(ValueError):
                    window.load(2, 5)
            window.seek(2)
            self.assertEqual(window.read(), b'abc')

    def test_range(self):
        for status, header, data in [
            (200, None, b''), (206, 'bytes 1-3/18209623330', b'abc'),
            (206, 'bytes 2-4/18209623330', b'ab'),
        ]:
            with self.subTest(header=header), patch.object(
                assets, 'urlopen', return_value=Response(status, header, data)
            ):
                with self.assertRaises(ValueError):
                    assets.fetch_range(2, 5)

    def test_manifest(self):
        files = assets.members()
        self.assertEqual(len(files), 94)
        self.assertIn('ViSign-v1/TÔI/region_03/S010/front/TÔI_region_03_S010.mp4', files)
        self.assertIn('ViSign-v1/TÔI/region_03/S010_1/front/TÔI_region_03_S010_1.mp4', files)

    def test_cache(self):
        # Real ZIP directory at its original byte offset, two different signers.
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('unwanted.mp4', b'different signer')
            z.writestr('chosen.mp4', b'frames')
            start = z.getinfo('chosen.mp4').header_offset
            boundary = archive.tell()
        data = archive.getvalue()
        tail = data[boundary:]
        corpus = 'Tôi.\n'.encode()
        with tempfile.TemporaryDirectory() as folder, patch.multiple(
            assets, ZIP_SIZE=len(data), TAIL_SIZE=len(tail),
            TAIL_SHA=hashlib.sha256(tail).hexdigest(),
            CORPUS_SHA=hashlib.sha256(corpus).hexdigest(),
            members=lambda: ['chosen.mp4'],
        ):
            root = Path(folder)
            (root / 'Vie10k.txt').write_bytes(corpus)

            def remote(begin, end):
                self.assertGreaterEqual(begin, start)
                return data[begin:end]

            with patch.object(assets, 'fetch_range', remote):
                assets.prepare(root)
            clip = root / 'chosen.mp4'
            self.assertEqual(clip.read_bytes(), b'frames')
            self.assertFalse((root / 'unwanted.mp4').exists())
            with patch.object(assets, 'urlopen', side_effect=AssertionError('offline')):
                assets.prepare(root)
                self.assertEqual(assets.inventory(root), {'chosen.mp4': ''})
                clip.write_bytes(b'frXmes')
                self.assertEqual(assets.inventory(root)['chosen.mp4'], 'corrupt')
            with patch.object(assets, 'fetch_range', side_effect=OSError('offline')):
                with self.assertRaises(OSError):
                    assets.prepare(root)
            self.assertEqual(clip.read_bytes(), b'frXmes')
            with patch.object(assets, 'fetch_range', remote):
                assets.prepare(root)
            self.assertEqual(clip.read_bytes(), b'frames')
