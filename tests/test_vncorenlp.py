import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from vsl import rules, vncorenlp


class SyntaxCandidates(unittest.TestCase):
    def test_group_by_both_trees_and_keep_conflicting_evidence(self):
        source = '( (S (NP (P Tôi)) (VP (R không) (V đi)) (. .)) )'
        target = '( (S (NP (P Tôi)) (VP (V đi) (R không)) (. .)) )'
        rows = rules.extract([source, source.replace('đi', 'chơi'), source, source],
                             [target, target.replace('đi', 'chơi'), '(())', '( (S (NP (P Tôi)) (VP (V đi)) (. .)) )'])
        self.assertEqual(rows['empty'], [3])
        self.assertEqual(rows['negation_changes'], [4])
        self.assertEqual(rows['ambiguous_sources'], 1)
        self.assertEqual([item['lines'] for item in rows['rules']], [[1, 2], [4]])
        self.assertIn('(VP (V) (R))', rows['rules'][0]['target'])

    def test_never_truncate_parallel_files_to_shorter_side(self):
        with self.assertRaises(ValueError):
            rules.extract(['(())'], [])


class ParserTests(unittest.TestCase):
    def test_unreadable_model_directory_disables_only_the_parser(self):
        with patch.object(Path, 'resolve', side_effect=PermissionError('no access')), \
                self.assertLogs('vsl.vncorenlp', 'WARNING'):
            self.assertIsNone(vncorenlp.load(Path('offline')))

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar để thử JVM')
    def test_java_loader_failure_allows_startup_without_model(self):
        import jpype
        import jdk4py
        if not jpype.isJVMStarted():
            jpype.startJVM(str(jdk4py.JAVA_HOME/'lib/server/libjvm.so'), '-Xmx2g',
                           classpath=[str(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').resolve())])
        failure = jpype.JClass('java.io.IOException')('cannot initialize parser')
        with patch.object(jpype, 'JClass', side_effect=failure), self.assertLogs('vsl.vncorenlp', 'WARNING'):
            self.assertIsNone(vncorenlp.load(Path('.vsl')))

    def test_mismatched_download_does_not_overwrite_previous_file(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        old, download = folder/'model', folder/'download'
        old.write_bytes(b'old')
        download.write_bytes(b'bad')
        digest = hashlib.sha256(b'new').hexdigest()
        with self.assertRaises(ValueError):
            vncorenlp.fetch(old, download.as_uri(), digest)
        self.assertEqual(old.read_bytes(), b'old')
        download.write_bytes(b'new')
        vncorenlp.fetch(old, download.as_uri(), digest)
        download.unlink()
        vncorenlp.fetch(old, download.as_uri(), digest)
        self.assertEqual(old.read_bytes(), b'new')
        self.assertIsNone(vncorenlp.load(folder))

    def test_reject_dropped_words_multiple_sentences_and_broken_dependencies(self):
        rows = '1\tChúng_tôi\tP\t_\t2\tsub\n2\tđi\tV\t_\t0\troot\n3\t.\tCH\t_\t2\tpunct\n'
        self.assertEqual([w.text for w in vncorenlp.decode('Chúng tôi đi', rows)], ['Chúng tôi', 'đi'])
        self.assertFalse(vncorenlp.decode('Chúng tôi không đi', rows))
        self.assertFalse(vncorenlp.decode('Chúng tôi đi Chúng tôi đi', rows + '\n' + rows))
        for bad in ('9', '1', '0'):
            self.assertFalse(vncorenlp.decode('Chúng tôi đi', rows.replace('2\tsub', bad + '\tsub')))

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar để thử mô hình thật')
    def test_local_model_handles_multiple_requests_without_starting_another_vm(self):
        analyze = vncorenlp.load(Path('.vsl'))
        for text in ('tôi không uống nước', 'Chúng tôi không uống sữa'):
            words = analyze(text)
            self.assertEqual([(w.head, w.rel) for w in words], [(3, 'sub'), (3, 'adv'), (0, 'root'), (3, 'dob')])
            self.assertEqual(' '.join(w.text for w in words), text)
