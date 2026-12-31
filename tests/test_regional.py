import json
import shutil
from hashlib import sha256
from unittest.mock import patch

from tests.test_pairs import PairCase
from tests.test_qipedc import SAMPLE
from vsl import qipedc, qmedia


class RegionalTests(PairCase):
    def setUp(self):
        super().setUp()
        pin = sha256(json.dumps(SAMPLE, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        self.enterContext(patch.object(qipedc, 'CATALOG_SHA', pin))
        source = self.root / 'dictionary.json'
        source.write_text(json.dumps({'data': [dict(_id=i, word=w, description=d, tl=t, type=k)
                                               for i, w, d, t, k in SAMPLE]}))
        qipedc.prepare(self.root, source)
        self.enterContext(patch.object(qmedia, '_download', side_effect=lambda url, path: shutil.copyfile(self.clip, path)))

    def test_regional_import(self):
        report = qmedia.prepare(self.root, 'local', ['W01122T', 'W03531N'])
        self.assertEqual(report['ready'], 2)
        self.assertNotIn('trái nghĩa', qipedc.load(self.root))
        entries = qipedc.load(self.root, all_regions=True)
        self.assertEqual({k: r['entry']['region'] for k, r in qmedia.load(self.root, entries).items()},
                         {'W01122T': 'T', 'W03531N': 'N'})
        (self.root / qmedia.MEDIA / 'W01122T.mp4').write_bytes(b'broken')
        self.assertEqual(set(qmedia.load(self.root, entries)), {'W03531N'})
