import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from tests.test_pose import sample
from vsl import __main__, assets

HAS_POSE = find_spec('pose_format') and find_spec('spoken_to_signed')


def prepare_clips(root, clips):
    """Stand in for the upstream MP4 inventory and external detector only."""
    sequences, inventory, outputs = [], {}, {}
    for idx, ((signer, label), data) in enumerate(clips.items()):
        name = assets.member(signer, label)
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(name.encode())
        sequences.append(([idx + 1], signer, [label]))
        inventory[name] = 'missing' if data is None else ''
        outputs[path.resolve()] = data

    run = subprocess.run

    def detector(cmd, **kwargs):
        if not isinstance(cmd, list) or Path(cmd[0]).name != 'video_to_pose':
            return run(cmd, **kwargs)
        data = outputs[Path(cmd[cmd.index('-i') + 1])]
        Path(cmd[cmd.index('-o') + 1]).write_bytes(data)
        return subprocess.CompletedProcess(cmd, 0, b'', b'')

    out, err = io.StringIO(), io.StringIO()
    with patch('sys.argv', ['vsl', 'prepare-poses', '--data', str(root)]), \
            patch.object(assets, 'sequences', return_value=sequences), \
            patch.object(assets, 'inventory', return_value=inventory), \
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
                    (self.root / assets.member('S010', 'TÔI')).write_bytes(b'new MP4')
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
