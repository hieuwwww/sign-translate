import io
import json
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from tests.test_pose import sample
from vsl import __main__, assets

HAS_POSE = find_spec('pose_format') and find_spec('spoken_to_signed')


def prepare_clips(root, clips):
    """Exercise real member checks with a tiny archive and a detector keyed by clip bytes."""
    sequences, outputs = [], {}
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w') as z:
        for idx, ((signer, label), data) in enumerate(clips.items()):
            name = assets.member(signer, label)
            source = name.encode()
            z.writestr(name, source)
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if data is not None and not path.exists():
                path.write_bytes(source)
            sequences.append(([idx + 1], signer, [label]))
            outputs[source] = data

    run = subprocess.run

    def detector(cmd, **kwargs):
        if not isinstance(cmd, list) or Path(cmd[0]).name != 'video_to_pose':
            return run(cmd, **kwargs)
        data = outputs[Path(cmd[cmd.index('-i') + 1]).read_bytes()]
        Path(cmd[cmd.index('-o') + 1]).write_bytes(data)
        return subprocess.CompletedProcess(cmd, 0, b'', b'')

    out, err = io.StringIO(), io.StringIO()
    with patch('sys.argv', ['vsl', 'prepare-poses', '--data', str(root)]), \
            patch.object(assets, 'sequences', return_value=sequences), \
            patch.object(assets, 'ZIP_SIZE', len(archive.getvalue())), \
            patch.object(assets, '_pinned', return_value=archive.getvalue()), \
            patch('subprocess.run', side_effect=detector), redirect_stdout(out), redirect_stderr(err):
        try:
            code = __main__.main()
        except SystemExit as exc:
            code = exc.code
    if not out.getvalue():
        raise AssertionError(err.getvalue())
    return code, json.loads(out.getvalue())


@unittest.skipUnless(HAS_POSE, 'uv sync --locked')
class DictionaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'từ điển'
        self.clips = {('S010', 'TÔI'): sample(100), ('S010_1', 'TÔI'): sample(200)}
        self.folder = self.root / 'lexicon/region_03'

    def test_unreadable_member_does_not_stop_preparation(self):
        blocked = self.root / assets.member('S010', 'TÔI')
        original = Path.open

        def deny_read(path, mode='r', *args, **kwargs):
            if path == blocked and mode == 'rb':
                raise PermissionError('unreadable clip')
            return original(path, mode, *args, **kwargs)

        with patch.object(Path, 'open', deny_read):
            code, report = prepare_clips(self.root, self.clips)
        self.assertEqual((code, report['usable']), (2, 1))
        issue, = report['issues']
        self.assertEqual((issue['signer'], issue['label']), ('S010', 'TÔI'))
        self.assertEqual((self.folder / 'S010_1/TÔI.pose').read_bytes(), self.clips['S010_1', 'TÔI'])

    def test_detector_uses_the_bytes_verified_for_the_signer(self):
        from vsl import pose

        first = self.root / assets.member('S010', 'TÔI')
        second = self.root / assets.member('S010_1', 'TÔI')
        extract = pose.extract

        def replace_during_extraction(source, dest):
            original = first.read_bytes()
            first.write_bytes(second.read_bytes())
            try:
                return extract(source, dest)
            finally:
                first.write_bytes(original)

        with patch.object(pose, 'extract', replace_during_extraction):
            code, report = prepare_clips(self.root, self.clips)
        self.assertEqual((code, report['usable']), (0, 2))
        _, retry = prepare_clips(self.root, self.clips)
        self.assertEqual(retry['reused'], 2)
        for (signer, label), expected in self.clips.items():
            actual = (self.folder / signer / f'{label}.pose').read_bytes()
            self.assertTrue(actual == expected, f'Wrong pose for {signer}/{label}')

    def test_wrong_source_is_not_extracted(self):
        first = self.root / assets.member('S010', 'TÔI')
        first.parent.mkdir(parents=True)
        first.write_bytes(assets.member('S010_1', 'TÔI').encode())
        code, report = prepare_clips(self.root, self.clips)
        self.assertEqual((code, report['extracted']), (2, 1))
        self.assertFalse((self.folder / 'S010/TÔI.pose').exists())
        self.assertIn('corrupt', report['issues'][0]['reason'])

    def test_repair(self):
        code, first = prepare_clips(self.root, self.clips)
        self.assertEqual((code, first['extracted']), (0, 2))
        from vsl import lexicon

        _, second = prepare_clips(self.root, self.clips)
        self.assertEqual((second['reused'], second['extracted']), (2, 0))
        dest = self.folder / 'S010/TÔI.pose'
        index = dest.with_suffix('.json')
        for damage in ('wrong clip', 'wrong pair', 'missing index', 'bad index', 'old version', 'source'):
            with self.subTest(damage=damage):
                if damage in ('wrong clip', 'wrong pair'):
                    dest.write_bytes(self.clips['S010_1', 'TÔI'])
                    if damage == 'wrong pair':
                        index.write_bytes((self.folder / 'S010_1/TÔI.json').read_bytes())
                elif damage == 'missing index':
                    index.unlink()
                elif damage == 'bad index':
                    index.write_text('{')
                elif damage == 'old version':
                    index.write_text(index.read_text().replace('0.15.0', '0.14.0'))
                else:
                    record = json.loads(index.read_bytes())
                    record['source_sha256'] = '0' * 64
                    index.write_text(json.dumps(record))
                if damage != 'source':
                    self.assertEqual(set(lexicon.load(self.root)), {('S010_1', 'TÔI')})
                code, repaired = prepare_clips(self.root, self.clips)
                self.assertEqual((code, repaired['extracted'], repaired['reused']), (0, 1, 1))
                self.assertEqual(dest.read_bytes(), self.clips['S010', 'TÔI'])

    def test_partial(self):
        self.clips['S010', 'TÔI'] = sample(100, 'single frame')
        self.clips['S010', 'ĐAU'] = b'broken'
        self.clips['S010', 'MẮT'] = None
        code, report = prepare_clips(self.root, self.clips)
        self.assertEqual(code, 2)
        self.assertEqual((report['readable'], report['usable']), (2, 1))
        self.assertEqual({(i['signer'], i['label']) for i in report['issues']},
                         {('S010', 'TÔI'), ('S010', 'ĐAU'), ('S010', 'MẮT')})
        from vsl import lexicon

        self.assertEqual(set(lexicon.load(self.root)), {('S010_1', 'TÔI')})
        _, retry = prepare_clips(self.root, self.clips)
        self.assertEqual(retry['reused'], 2)
