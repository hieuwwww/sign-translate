import unittest
from pathlib import Path

from vsl import compose, grammar, vncorenlp
from tests.test_grammar import parse


class CorpusTests(unittest.TestCase):
    def test_alignment_tracks_sources_and_conflicts_instead_of_guessing(self):
        from vsl import corpus
        tags = ['Tôi/P/2/sub là/V/0/root giáo_viên/N/2/dob',
                'Bạn/P/2/sub là/V/0/root bác_sĩ/N/2/dob',
                'Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob',
                'Bạn/N/2/sub gặp/V/0/root bạn/N/2/dob']
        trees = {' '.join(w.text for w in parse(t)): parse(t) for t in tags}
        source = list(trees) + ['Tôi là giáo viên', 'Bạn là bác sĩ']
        target = ['Tôi giáo viên', 'Bạn bác sĩ', 'Tôi nước uống', 'bạn gặp bạn',
                  'Tôi là giáo viên', 'Bạn là thầy thuốc']
        audit = corpus.report(source, target, trees.get)
        self.assertEqual(audit['total'], 6)
        self.assertEqual(audit['matched'], 2)
        self.assertEqual(audit['holds']['negation'], [3])
        self.assertEqual(audit['holds']['repeated'], [4])
        self.assertEqual(audit['holds']['replacement'], [6])
        self.assertEqual(audit['candidates'][0]['outputs'], {'0 2': [1, 2], '0 1 2': [5]})
        self.assertEqual(audit['candidates'][0]['holds'], [6])
        self.assertEqual(audit['candidates'][0]['distinct'], 2)
        self.assertEqual(audit['differences']['unchanged'], [4, 5])
        with self.assertRaises(ValueError):
            corpus.report(source, target[:-1], trees.get)

    def test_one_nominal_token_can_have_multiple_syllables(self):
        self.assertEqual(grammar.convert('quản gia.', lambda _: parse('quản_gia/N/0/root')).order, [0, 1])

    def test_context_distinguishes_identity_grade_and_quantity(self):
        cases = [
            ('Tôi/P/2/sub là/V/0/root một/M/4/det học_sinh/N/2/dob', 'Tôi một học sinh', {}),
            ('Bây_giờ/P/2/sub là/V/0/root một/M/4/det giờ/Nu/2/dob', 'Bây giờ một giờ', {3: '1'}),
            ('Hiện_giờ/N/2/sub là/V/0/root một/M/4/det giờ/N/2/dob', 'Hiện giờ một giờ', {3: '1'}),
            ('Đó/P/3/sub không/R/3/adv phải/V/0/root lỗi/N/3/dob của/E/4/nmod tôi/P/5/pob',
             'Đó không phải lỗi của tôi', {}),
            ('Tôi/P/2/sub học/V/0/root lớp/N/2/dob chín/M/3/det', 'Tôi học lớp chín', {3: '9'}),
            ('Tôi/P/2/sub học/V/0/root lớp/N/2/dob năm/N/3/nmod', 'Tôi học lớp năm', {3: '5'}),
            ('Tôi/P/2/sub học/V/0/root lớp/N/2/dob năm/N/3/nmod trước/A/3/nmod', 'Tôi học lớp năm trước', {}),
            ('Tôi/P/2/sub học/V/0/root lớp/N/2/dob năm/N/3/nmod 2025/M/4/det', 'Tôi học lớp năm 2025', {}),
            ('Trường/N/4/sub của/E/1/nmod tôi/P/2/pob có/V/0/root ba/M/6/det tầng/N/4/dob',
             'Trường tôi tầng ba', {4: '3'}),
        ]
        for tags, gloss, numbers in cases:
            with self.subTest(tags=tags):
                words = parse(tags)
                result = grammar.convert(' '.join(w.text for w in words), lambda _: words)
                self.assertEqual((result.gloss, result.numbers), (gloss, numbers))

    def test_grade_five_selects_the_digit_sign_instead_of_the_year(self):
        words = parse('Bạn/N/2/sub học/V/0/root lớp/N/2/dob năm/N/3/nmod')
        signs = {('S010', key): None for key in ('BẠN', 'HỌC', 'LỚP', '5', 'NĂM')}
        result = compose.resolve('Bạn học lớp năm', {}, {}, signs, lambda _: words)
        self.assertEqual([p['key'] for p in result['parts']], ['BẠN', 'HỌC', 'LỚP', '5'])

    def test_role_time_precedes_the_subject_but_dates_can_belong_to_nouns(self):
        cases = [
            ('Tôi/P/2/sub là/V/0/root lớp/N/2/dob trưởng/N/3/nmod hôm_nay/N/3/nmod',
             'hôm nay Tôi lớp trưởng', [4, 5, 0, 2, 3]),
            ('Bạn/N/3/sub hôm_nay/N/1/nmod là/V/0/root giáo_viên/N/3/dob',
             'hôm nay Bạn giáo viên', [1, 2, 0, 4, 5]),
            ('Hôm_nay/N/3/tmp tôi/P/3/sub là/V/0/root đội_trưởng/N/3/vmod',
             'Hôm nay tôi đội trưởng', [0, 1, 2, 4, 5]),
            ('Đây/P/2/sub là/V/0/root lịch/N/2/dob hôm_nay/N/3/nmod',
             'Đây là lịch hôm nay', [0, 1, 2, 3, 4]),
            ('Đây/P/2/sub là/V/0/root báo_cáo/N/2/dob hôm_qua/N/3/nmod',
             'Đây là báo cáo hôm qua', [0, 1, 2, 3, 4, 5]),
            ('Mai/Np/2/sub là/V/0/root bạn/N/2/dob của/E/3/nmod tôi/P/4/pob', 'Mai bạn tôi', [0, 2, 4]),
        ]
        for tags, gloss, order in cases:
            with self.subTest(tags=tags):
                words = parse(tags)
                result = grammar.convert(' '.join(w.text for w in words), lambda _: words)
                self.assertEqual((result.gloss, result.order), (gloss, order))

    def test_whole_sign_outranks_omission_of_linking_verb(self):
        tokens = parse('Tôi/P/2/sub là/V/0/root giáo_viên/N/2/dob')
        singles = {('S010', k): None for k in ('TÔI', 'LÀ_GIÁO_VIÊN', 'GIÁO_VIÊN')}
        result = compose.resolve('Tôi là giáo viên', {}, {}, singles, lambda _: tokens)
        self.assertEqual([p['key'] for p in result['parts']], ['TÔI', 'LÀ_GIÁO_VIÊN'])
        del singles['S010', 'LÀ_GIÁO_VIÊN']
        result = compose.resolve('Tôi là giáo viên', {}, {}, singles, lambda _: tokens)
        self.assertEqual([p['key'] for p in result['parts']], ['TÔI', 'GIÁO_VIÊN'])
        self.assertEqual(result['missing'], [])

    def test_keep_missing_content_and_scope_of_negation(self):
        for tags in ('Tôi/P/3/sub không/R/3/adv là/V/0/root bác_sĩ/N/3/dob',
                     'Tôi/P/2/sub là/V/0/root người/N/2/dob biết/V/3/nmod bơi/V/4/vmod',
                     'Tôi/P/2/sub là/V/0/root ai/P/2/dob',
                     'Tôi/P/3/sub không/R/3/adv có/V/0/root nhà/N/3/dob',
                     'Đây/P/2/sub là/V/0/root của/E/2/vmod tôi/P/3/pob',
                     'Tôi/P/3/sub sẽ/R/3/adv đi/V/0/root học/V/3/vmod và/Cc/3/coord làm/V/5/conj',
                     'Một/M/2/det năm/N/3/sub có/V/0/root mấy/L/5/det ngày/N/3/dob'):
            words = parse(tags)
            with self.subTest(tags=tags):
                result = grammar.convert(' '.join(w.text for w in words), lambda _: words)
                self.assertEqual(result.rule, 'literal')
        tokens = parse('Tên/N/4/sub của/E/1/nmod tôi/P/2/pob là/V/0/root Lâm/Np/4/dob')
        result = compose.resolve('Tên của tôi là Lâm', {}, {}, {('S010', 'TÊN'): '', ('S010', 'TÔI'): ''},
                                 lambda _: tokens)
        self.assertEqual(result['missing'], ['Lâm'])

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_unseen_nouns_counts_and_activities_on_local_parser(self):
        nlp = vncorenlp.load(Path('.vsl'))
        pairs = {
            'Ai là lớp trưởng?': 'lớp trưởng ai', 'Bạn là ai?': 'bạn ai',
            'Mẹ của tôi là giáo viên': 'mẹ tôi giáo viên', 'Tôi là học sinh.': 'tôi học sinh',
            'Tôi là một người tốt': 'tôi một người tốt', 'Tên của bạn là gì?': 'tên bạn gì',
            'Bút của tôi': 'bút tôi', 'Tôi gặp bạn của tôi': 'tôi bạn tôi gặp',
            'Tôi không gặp bạn của bạn': 'tôi bạn bạn gặp không',
            'Bây giờ là mấy giờ?': 'bây giờ giờ mấy', 'Bây giờ là 7 giờ.': 'bây giờ 7 giờ',
            'Bây giờ Nam là người lớn.': 'bây giờ nam người lớn',
            'Hôm nay, tôi là lớp trưởng.': 'hôm nay tôi lớp trưởng',
            'Tôi hôm nay là lớp trưởng': 'hôm nay tôi lớp trưởng',
            'Tôi là lớp trưởng hôm nay': 'hôm nay tôi lớp trưởng',
            'Tôi là đội trưởng hôm nay': 'hôm nay tôi đội trưởng',
            'Tôi là lớp trưởng vào ngày mai': 'vào ngày mai tôi lớp trưởng',
            'Tôi là lớp trưởng hôm qua hôm nay': 'tôi là lớp trưởng hôm qua hôm nay',
            'Đây là vé ngày mai': 'đây là vé ngày mai',
            'Tỉ giá hối đoái hôm nay là gì?': 'tỉ giá hối đoái hôm nay gì',
            'Tên của tôi là Mai': 'tên tôi mai',
            '1 năm có mấy mùa?': '1 năm mùa mấy', 'Một tuần có bảy ngày.': 'một tuần ngày bảy',
            'Một ngày có bao nhiêu giờ?': 'một ngày giờ bao nhiêu',
            'Gia đình tôi có 3 người.': 'gia đình tôi người 3',
            'Gia đình bạn có bao nhiêu người?': 'gia đình bạn người bao nhiêu',
            'Mẹ của bạn bao nhiêu tuổi?': 'mẹ bạn tuổi bao nhiêu', 'Bà tôi 60 tuổi': 'bà tôi tuổi 60',
            'Tôi sẽ đi học.': 'tôi đi học', 'Tôi sẽ không đi học.': 'tôi đi học không',
            'Bạn của tôi đã đi làm': 'bạn tôi đi làm', 'Hôm qua tôi đã đi chơi.': 'hôm qua tôi đi chơi',
            'Tôi đang ở Hà Nội': 'tôi ở hà nội', 'Tôi có tin xấu.': 'tôi có tin xấu',
            'Tôi đã có trục trặc.': 'tôi có trục trặc', 'Tôi có hai con mèo': 'tôi con mèo hai có',
            'Tôi học lớp 12.': 'tôi học lớp 12', 'Tôi học 4 môn.': 'tôi học môn 4',
            'Bạn học mấy môn?': 'bạn học môn mấy',
        }
        for text, expected in pairs.items():
            with self.subTest(text=text):
                result = grammar.convert(text, nlp)
                self.assertEqual(result.gloss.casefold(), expected)
                self.assertEqual(len(set(result.order)), len(result.order))
                self.assertTrue(result.numbers.keys() <= set(result.order))
        self.assertEqual(grammar.convert('Một tuần có bảy ngày.', nlp).numbers, {0: '1', 3: '7'})
        self.assertEqual(grammar.convert('Bây giờ là một giờ', nlp).numbers, {3: '1'})
        self.assertEqual(grammar.convert('Tôi là một học sinh', nlp).numbers, {})
        for text in ('Tôi học lớp năm', 'Bạn học lớp năm'):
            result = grammar.convert(text, nlp)
            self.assertEqual((result.gloss, result.numbers), (text, {3: '5'}))
        for text in ('Tôi học năm năm', 'Tôi học lớp năm nay', 'Tôi học lớp năm trước', 'Tôi học lớp năm 2025'):
            result = grammar.convert(text, nlp)
            self.assertEqual((result.gloss, result.numbers), (text, {}))
