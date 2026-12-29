import unittest
from itertools import product
from pathlib import Path

from vsl import grammar, vncorenlp


def parse(tags):
    """Compact transcripts of the model's wseg,pos,parse output, without final punctuation."""
    return [vncorenlp.Token(surface.replace('_', ' '), pos, int(head), rel)
            for surface, pos, head, rel in (field.split('/') for field in tags.split())]


class GrammarTests(unittest.TestCase):
    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_time_position_matrix_with_local_model(self):
        analyze = vncorenlp.load(Path('.vsl'))
        times = ('hôm qua', 'hôm nay', 'ngày mai', 'tuần trước', 'tuần sau', 'năm ngoái',
                 'sáng nay', 'tối qua', 'sáng mai', 'mỗi ngày', 'hôm kia', 'bây giờ')
        clauses = [('tôi', 'uống', 'nước'), ('tôi', 'mua', 'sách'), ('chúng tôi', 'uống', 'sữa'),
                   ('tôi', 'ăn', 'cơm'), ('bạn', 'uống', 'trà')]
        for time, (subject, verb, obj), negated in product(times, clauses, (False, True)):
            action = ('không ' if negated else '') + verb
            target = f'{time} {subject} {obj} {verb}' + (' không' if negated else '')
            for text in (f'{time} {subject} {action} {obj}', f'{time}, {subject} {action} {obj}.',
                         f'{subject} {time} {action} {obj}', f'{subject} {action} {obj} {time}'):
                with self.subTest(text=text):
                    result = grammar.convert(text, analyze)
                    self.assertEqual(result.gloss, target)
                    self.assertEqual(result.rule, 'negative' if negated else 'object')
                    self.assertEqual(sorted(result.order), list(range(len(target.split()))))

    def test_recovery_cannot_omit_a_pronoun_or_accept_different_dependencies(self):
        # The first token straddles a pronoun/time boundary, as in “tôi tối qua”.
        first = parse('tôi_tối/N/4/tmp qua/V/1/nmod bạn/N/4/sub uống/V/0/root nước/N/4/dob')
        sentence = 'tôi tối qua bạn uống nước'
        result = grammar.convert(sentence, lambda text: first if text == sentence else [])
        self.assertEqual((result.rule, result.gloss), ('literal', sentence))
        misattached = parse('Sáng_mai/N/3/tmp tôi/P/1/nmod mua/V/0/root quyển/Nc/3/dob sách/N/4/nmod')
        different = parse('tôi/P/2/sub mua/V/0/root quyển/Nc/4/nmod sách/N/2/dob')
        sentence = 'Sáng mai tôi mua quyển sách'
        self.assertEqual(grammar.convert(sentence, lambda text: misattached if text == sentence else different).rule,
                         'literal')

    def test_comparison_does_not_become_a_time_of_action(self):
        self.check('Tôi/P/2/sub ăn/V/0/root cơm/N/2/dob sớm/A/3/nmod hơn/A/4/amod hôm_qua/N/3/tmp',
                   'Tôi ăn cơm sớm hơn hôm qua', 'literal')
        self.check('Tôi/P/2/sub uống/V/0/root nước/N/2/dob ít/A/3/nmod hơn/A/4/amod hôm_qua/N/4/amod',
                   'Tôi uống nước ít hơn hôm qua', 'literal')

    def test_ambiguous_modifiers_are_not_detached_as_time(self):
        self.check('Tôi/P/2/sub mua/V/0/root hoa/N/2/dob mai/N/3/nmod', 'Tôi hoa mai mua', 'object')
        self.check('Tôi/P/2/sub làm/V/0/root bài_tập/N/2/dob hai/M/5/det giờ/Nu/3/nmod',
                   'Tôi làm bài tập hai giờ', 'literal')
        self.check('Tôi/P/2/sub đặt/V/0/root đồng_hồ_báo_thức/N/2/dob lúc/N/3/nmod bảy/M/6/det giờ/Nu/4/nmod',
                   'Tôi đặt đồng hồ báo thức lúc bảy giờ', 'literal')
        self.check('Tôi/P/2/sub đặt/V/0/root bàn/N/2/dob lúc/N/2/tmp bảy/M/5/det giờ/Nu/3/nmod',
                   'Tôi đặt bàn lúc bảy giờ', 'literal')

    def test_whole_question_phrase_follows_the_verb(self):
        self.check('Bây_giờ/P/3/tmp bạn/N/3/sub muốn/V/0/root cái/N/3/dob gì/P/4/nmod',
                   'Bây giờ bạn muốn cái gì', 'literal', '?')
        self.check('Bạn/N/2/sub mua/V/0/root cái/N/2/dob gì/P/3/nmod hôm_qua/N/2/tmp',
                   'hôm qua Bạn mua cái gì', 'question', '?')
        self.check('Bạn/N/2/sub mua/V/0/root cái/Nc/2/dob nào/P/3/nmod', 'Bạn mua cái nào', 'literal', '?')
        self.check('Bạn/N/2/sub mua/V/0/root cái/N/2/dob nào/P/3/nmod hôm_qua/N/2/tmp',
                   'hôm qua Bạn mua cái nào', 'question', '?')
        self.check('Bạn/N/2/sub chọn/V/0/root quyển/Nc/2/dob sách/N/3/nmod nào/P/3/nmod',
                   'Bạn chọn quyển sách nào', 'literal', '?')
        self.check('Bạn/N/2/sub thích/V/0/root màu/N/2/dob gì/P/3/nmod', 'Bạn màu thích gì', 'question', '?')

    def test_question_about_a_date_keeps_the_object_and_time_separate(self):
        for time, relation, head in [('ngày', 'nmod', 4), ('tuần', 'nmod', 3), ('hôm', 'tmp', 4)]:
            with self.subTest(time=time):
                self.check(f'Bạn/N/2/sub uống/V/0/root nước/N/2/dob {time}/N/3/{relation} nào/P/{head}/nmod',
                           f'Bạn nước uống {time} nào', 'question', '?')
        self.check('Bạn/N/2/sub mua/V/0/root vé/N/2/dob ngày/N/3/nmod nào/P/4/nmod',
                   'Bạn mua vé ngày nào', 'literal', '?')
        self.check('Bạn/N/2/sub mua/V/0/root sách/N/2/dob ngày/N/3/tmp nào/P/4/nmod',
                   'Bạn mua sách ngày nào', 'literal')

    def test_time_first_from_each_position_keeps_original_syllable_indices(self):
        for tags, order in (
            ('hôm_qua/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob', [0, 1, 2, 4, 3]),
            ('tôi/P/3/sub hôm_qua/N/3/tmp uống/V/0/root nước/N/3/dob', [1, 2, 0, 4, 3]),
            ('tôi/P/2/sub uống/V/0/root nước/N/2/dob hôm_qua/N/3/nmod', [3, 4, 0, 2, 1]),
            ('tôi/P/2/sub uống/V/0/root nước/N/2/dob hôm_qua/N/2/tmp', [3, 4, 0, 2, 1]),
        ):
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            with self.subTest(text=text, relation=words[-1].rel):
                result = grammar.convert(text, lambda _: words)
                self.assertEqual((result.rule, result.gloss, result.order), ('object', 'hôm qua tôi nước uống', order))

    def test_whole_time_phrases_do_not_change_counts_or_negation(self):
        words = parse('Hai/M/2/det ngày/N/5/tmp trước/A/2/nmod tôi/P/5/sub mua/V/0/root '
                      'chín/M/7/det quả/Nc/5/dob táo/N/7/nmod')
        result = grammar.convert('Hai ngày trước tôi mua chín quả táo', lambda _: words)
        self.assertEqual(result.gloss, 'Hai ngày trước tôi quả táo chín mua')
        self.assertEqual(result.numbers, {0: '2', 5: '9'})
        self.check('Sáng/N/4/tmp nay/P/1/det tôi/P/4/sub uống/V/0/root nước/N/4/dob',
                   'Sáng nay tôi nước uống', 'object')
        self.check('Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob tuần/N/4/nmod trước/A/4/nmod',
                   'tuần trước Tôi nước uống không', 'negative')
        self.check('Hôm_qua/N/3/tmp ai/P/3/sub uống/V/0/root nước/N/3/dob',
                   'Hôm qua nước uống ai', 'question', '?')

    def test_temporal_digits_use_source_offsets_even_without_a_reorder(self):
        for tags, numbers in (
            ('Hai/M/2/det ngày/N/0/root trước/A/2/nmod', {0: '2'}),
            ('Chín/M/2/det ngày/N/0/root trước/A/2/nmod', {0: '9'}),
            ('Chín/M/2/det ngày/N/5/tmp trước/A/2/nmod tôi/P/5/sub đi/V/0/root', {0: '9'}),
            ('Tôi/P/2/sub uống/V/0/root nước/N/2/dob hai/M/5/det năm/N/2/tmp trước/A/5/nmod', {3: '2'}),
            ('Tôi/P/2/sub uống/V/0/root nước/N/2/dob lúc/N/2/tmp chín/M/6/det giờ/Nu/4/nmod', {4: '9'}),
            ('Năm_ngoái/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob', {}),
            ('tám/M/2/det giờ/Nu/0/root mười_lăm/N/2/nmod', {}),
        ):
            with self.subTest(tags=tags):
                words = parse(tags)
                text = ' '.join(w.text for w in words)
                self.assertEqual(grammar.convert(text, lambda _: words).numbers, numbers)

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_relative_counts_survive_parser_word_boundaries(self):
        analyze = vncorenlp.load(Path('.vsl'))
        counts = [('hai', '2'), ('năm', '5'), ('chín', '9')]
        for (word, digit), unit in product(counts, ('ngày', 'tuần', 'tháng', 'năm')):
            time = f'{word} {unit} trước'
            for sentence, offset in ((f'{time} tôi uống nước', 0), (f'tôi {time} uống nước', 1),
                                     (f'tôi uống nước {time}', 3)):
                with self.subTest(sentence=sentence):
                    result = grammar.convert(sentence, analyze)
                    self.assertEqual((result.gloss, result.numbers), (f'{time} tôi nước uống', {offset: digit}))
        result = grammar.convert('tôi không uống nước chín ngày trước', analyze)
        self.assertEqual((result.gloss, result.numbers), ('chín ngày trước tôi nước uống không', {4: '9'}))
        for s in ('tôi uống nước chín hôm qua', 'tôi uống nước chín ngày mai', 'tôi uống nước chín ngày trước đó',
                  'tôi uống nước chín ngày trước hôm qua', 'tôi uống nước chín giờ', 'tôi mua vé ngày mai'):
            with self.subTest(text=s):
                self.assertEqual(grammar.convert(s, analyze).numbers, {})

    def test_overlapping_count_needs_the_same_object_and_verb_in_the_new_parse(self):
        sentence = 'Tôi uống nước chín ngày trước'
        first = parse('Tôi/P/2/sub uống/V/0/root nước_chín/N/2/dob ngày_trước/N/3/nmod')
        wrong = parse('Tôi/P/2/sub uống/V/0/root nước/N/2/tmp')
        result = grammar.convert(sentence, lambda text: first if text == sentence else wrong)
        self.assertEqual((result.rule, result.numbers), ('literal', {}))

    def test_relative_week_keeps_the_whole_weekday_and_its_ordinal(self):
        for suffix in ('thứ/N/3/nmod hai/M/6/det tuần/N/3/tmp trước/A/6/nmod',
                       'thứ/N/3/nmod tư/M/4/det tuần/N/3/nmod trước/A/6/nmod',
                       'thứ_bảy/N/3/nmod tuần/N/4/nmod trước/A/4/nmod',
                       'chủ_nhật/N/3/nmod tuần/N/3/nmod trước/A/3/nmod'):
            words = parse('Tôi/P/2/sub uống/V/0/root nước/N/2/dob ' + suffix)
            day = ' '.join(w.text for w in words[3:])
            with self.subTest(day=day):
                result = grammar.convert(f'Tôi uống nước {day}', lambda _: words)
                self.assertEqual((result.gloss, result.numbers), (f'{day} Tôi nước uống', {}))
        self.check('Tôi/P/2/sub gặp/V/0/root người/N/2/dob thứ/N/3/nmod hai/M/4/det',
                   'Tôi người thứ hai gặp', 'object')
        for tags in ('Tôi/P/2/sub mua/V/0/root cuốn/Nc/2/dob sách/N/3/nmod thứ/N/3/nmod hai/M/7/det '
                     'tuần/N/3/tmp trước/A/7/nmod',
                     'Tôi/P/2/sub uống/V/0/root ly/N/2/dob nước/N/3/nmod thứ/N/3/nmod hai/M/7/det '
                     'tuần/N/3/tmp trước/A/7/nmod'):
            self.check(tags, ' '.join(w.text for w in parse(tags)), 'literal')

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_weekdays_with_local_model(self):
        analyze = vncorenlp.load(Path('.vsl'))
        for day in ('thứ hai', 'thứ ba', 'thứ tư', 'thứ năm', 'thứ sáu', 'thứ bảy', 'chủ nhật'):
            for week in ('tuần trước', 'tuần này', 'tuần sau'):
                time = f'{day} {week}'
                for text in (f'{time}, tôi uống nước', f'tôi {time} uống nước', f'tôi uống nước {time}'):
                    with self.subTest(text=text):
                        result = grammar.convert(text, analyze)
                        self.assertEqual((result.gloss, result.numbers), (f'{time} tôi nước uống', {}))

    def test_time_does_not_split_a_noun_or_override_uncertainty(self):
        self.check('Tôi/P/2/sub nhớ/V/0/root hôm_qua/N/2/dob', 'Tôi hôm qua nhớ', 'object')
        self.check('Tôi/P/2/sub mua/V/0/root vé/N/2/dob ngày_mai/N/3/nmod', 'Tôi vé ngày mai mua', 'object')
        self.check('Tôi/P/2/sub xem/V/0/root tin_tức/N/2/dob hôm_nay/N/3/nmod', 'Tôi tin tức hôm nay xem', 'object')
        self.check('Hôm_qua/N/3/tmp Lan/Np/3/sub gặp/V/0/root Mai/Np/3/dob', 'Hôm qua Lan Mai gặp', 'object')
        for tags in (
            'Hôm_qua/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob hôm_nay/N/4/nmod',
            'Hôm_qua/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob và/Cc/3/coord ăn/V/5/conj cơm/N/6/dob',
            'Hôm_qua/N/4/tmp tôi/P/4/sub vừa/R/4/adv uống/V/0/root nước/N/4/dob',
            'Hôm_qua/N/4/tmp tôi/P/4/sub không/R/4/adv có/V/0/root nước/N/4/dob',
            'Hôm_qua/N/3/tmp bạn/N/3/sub đi/V/0/root lúc_nào/P/3/dob',
            'Tôi/P/2/sub thích/V/0/root ngày_mai/N/2/tmp',
        ):
            with self.subTest(tags=tags):
                self.check(tags, ' '.join(w.text for w in parse(tags)), 'literal')

    def test_time_inside_a_name_does_not_block_a_real_time_or_negation(self):
        self.check('Nguyễn_Thị_Mai/Np/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob',
                   'Nguyễn Thị Mai nước uống không', 'negative')
        self.check('Nguyễn_Thị_Mai/Np/2/sub uống/V/0/root nước/N/2/dob hôm_qua/N/3/nmod',
                   'hôm qua Nguyễn Thị Mai nước uống', 'object')
        self.check('Hôm_qua/N/3/tmp tôi/P/3/sub gặp/V/0/root Thanh_Mai/Np/3/dob',
                   'Hôm qua tôi Thanh Mai gặp', 'object')
        self.check('Tôi/P/2/sub gặp/V/0/root Mai_Anh/Np/2/dob hôm_qua/N/2/tmp',
                   'hôm qua Tôi Mai Anh gặp', 'object')

    def test_dates_on_classifier_and_ticket_objects_stay_with_the_noun(self):
        self.check('Tôi/P/2/sub muốn/V/0/root một/M/4/det tấm/Nc/2/dob vé/N/4/nmod ngày_mai/N/4/nmod',
                   'Tôi tấm vé ngày mai một muốn', 'object')
        self.check('Tôi/P/2/sub mua/V/0/root tấm/Nc/2/dob vé/N/3/nmod ngày_mai/N/3/nmod',
                   'Tôi tấm vé ngày mai mua', 'object')
        self.check('Tôi/P/2/sub mua/V/0/root vé/N/2/dob tàu/N/3/nmod ngày_mai/N/3/tmp',
                   'Tôi mua vé tàu ngày mai', 'literal')
        self.check('Tôi/P/2/sub đọc/V/0/root một/M/4/det tờ/Nc/2/dob báo/N/4/nmod hôm_qua/N/4/tmp',
                   'Tôi đọc một tờ báo hôm qua', 'literal')
        self.check('Ngày_mai/N/3/tmp tôi/P/3/sub mua/V/0/root vé/N/3/dob', 'Ngày mai tôi vé mua', 'object')
        self.check('Tôi/P/2/sub mua/V/0/root hai/M/4/det cuốn/Nc/2/dob sách/N/4/nmod tuần/N/4/tmp trước/A/6/nmod',
                   'tuần trước Tôi cuốn sách hai mua', 'object')

    def test_comma_must_end_the_entire_leading_time(self):
        words = parse('Hôm_qua/N/3/tmp tôi/P/3/sub uống/V/0/root nước/N/3/dob')
        for text in ('Hôm qua, tôi uống nước.', 'Hôm qua , tôi uống nước', 'Hôm qua,tôi uống nước'):
            with self.subTest(text=text):
                result = grammar.convert(text, lambda _: words)
                self.assertEqual((result.gloss, result.order), ('Hôm qua tôi nước uống', [0, 1, 2, 4, 3]))
        for text in ('Hôm, qua tôi uống nước', 'Hôm qua tôi, uống nước', 'Hôm qua, tôi uống, nước',
                     'Hôm qua tôi uống, nước', 'Hôm qua. tôi uống nước', 'Hôm qua, tôi uống nước!'):
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, lambda _: words).rule, 'literal')

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_time_with_local_model(self):
        analyze = vncorenlp.load(Path('.vsl'))
        examples = {
            'hôm qua tôi uống nước': 'hôm qua tôi nước uống',
            'Hôm qua, tôi đã uống nước.': 'hôm qua tôi nước uống',
            'Tôi hôm qua uống nước': 'hôm qua tôi nước uống',
            'Tôi uống nước hôm qua': 'hôm qua tôi nước uống',
            'Ngày mai tôi sẽ mua sách': 'ngày mai tôi sách mua',
            'Tôi mua sách ngày mai': 'ngày mai tôi sách mua',
            'Hôm qua chúng tôi kiểm tra điện thoại': 'hôm qua chúng tôi điện thoại kiểm tra',
            'Tuần trước mẹ tôi uống sữa': 'tuần trước mẹ tôi sữa uống',
            'Tối qua tôi uống trà': 'tối qua tôi trà uống',
            'Sáng mai tôi mua sách': 'sáng mai tôi sách mua',
            'Hôm qua tôi đã không uống nước': 'hôm qua tôi nước uống không',
            'Tôi hôm qua không uống nước': 'hôm qua tôi nước uống không',
            'Tôi chưa uống nước hôm qua': 'hôm qua tôi nước uống chưa',
            'Tôi uống nước sáng nay': 'sáng nay tôi nước uống',
            'tôi sáng nay mua sách': 'sáng nay tôi sách mua',
            'sáng mai, tôi mua sách.': 'sáng mai tôi sách mua',
            'chúng tôi tuần sau không uống sữa': 'tuần sau chúng tôi sữa uống không',
            'tôi hôm kia đã ăn cơm': 'hôm kia tôi cơm ăn',
            'bạn uống trà hôm qua': 'hôm qua bạn trà uống',
            'bạn uống trà mỗi ngày': 'mỗi ngày bạn trà uống',
            'bạn bây giờ uống trà': 'bây giờ bạn trà uống',
            'tuần trước bạn uống trà': 'tuần trước bạn trà uống',
            'tôi tối qua uống nước': 'tối qua tôi nước uống',
            'Sáng hôm qua tôi uống nước': 'sáng hôm qua tôi nước uống',
            'Năm nay tôi mua sách': 'năm nay tôi sách mua',
            'Tôi uống nước mỗi buổi sáng': 'mỗi buổi sáng tôi nước uống',
            'Tôi uống nước vào ngày mai': 'vào ngày mai tôi nước uống',
            'Tôi uống nước sáng hôm qua': 'sáng hôm qua tôi nước uống',
            'Buổi sáng hôm qua, tôi uống nước.': 'buổi sáng hôm qua tôi nước uống',
            'Tôi buổi sáng hôm qua không uống nước': 'buổi sáng hôm qua tôi nước uống không',
            'Tôi uống nước buổi sáng hôm qua': 'buổi sáng hôm qua tôi nước uống',
            'Tôi uống nước vào buổi tối hôm nay': 'vào buổi tối hôm nay tôi nước uống',
            'Tôi uống nước buổi chiều ngày mai': 'buổi chiều ngày mai tôi nước uống',
            'Tôi uống nước buổi trưa hôm kia': 'buổi trưa hôm kia tôi nước uống',
            'Tôi uống nước sáng hôm kia': 'sáng hôm kia tôi nước uống',
            'Buổi sáng hôm qua tôi uống nước hôm nay': 'buổi sáng hôm qua tôi uống nước hôm nay',
            'Tôi uống nước hai tuần trước': 'hai tuần trước tôi nước uống',
            'Tôi uống nước vào thứ hai tuần sau': 'vào thứ hai tuần sau tôi nước uống',
            'Thứ Hai tuần trước, tôi không uống nước': 'thứ hai tuần trước tôi nước uống không',
            'Tôi uống nước sáng thứ hai tuần trước': 'sáng thứ hai tuần trước tôi nước uống',
            'Tôi uống nước hôm thứ hai tuần trước': 'hôm thứ hai tuần trước tôi nước uống',
            'Tôi uống nước thứ 2 tuần trước': 'thứ 2 tuần trước tôi nước uống',
            'Tôi uống nước thứ hai tháng trước': 'tôi uống nước thứ hai tháng trước',
            'Tôi uống nước từ hôm qua': 'tôi uống nước từ hôm qua',
            'Tôi đã mua hai quả táo hôm qua': 'hôm qua tôi quả táo hai mua',
            'Hôm qua bạn mua mấy quả táo?': 'hôm qua bạn táo mua mấy',
            'Ai uống nước hôm qua?': 'hôm qua nước uống ai',
            'Tôi uống nước mỗi ngày': 'mỗi ngày tôi nước uống',
            'Tôi uống nước lúc tám giờ': 'lúc tám giờ tôi nước uống',
            'Tôi đi hôm qua': 'hôm qua tôi đi',
            'Hôm qua tôi uống nước lúc 8 giờ': 'hôm qua tôi uống nước lúc 8 giờ',
            'Hôm qua bạn uống nước không?': 'hôm qua bạn uống nước không',
            'Hôm qua bạn có uống nước không?': 'hôm qua bạn có uống nước không',
            'Hôm qua tôi uống nước vì trời nóng': 'hôm qua tôi uống nước vì trời nóng',
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, analyze).gloss.casefold(), expected)

    def test_adjectival_clause_after_reporting_verb_is_not_a_simple_object(self):
        for tags in (
            'Tôi/P/2/sub biết/V/0/root bạn/N/2/dob vui/A/3/nmod',
            'Tôi/P/3/sub không/R/3/adv biết/V/0/root bạn/N/3/dob lạnh/A/4/nmod',
            'Tôi/P/2/sub nghĩ/V/0/root bạn/N/2/dob vui/A/3/nmod',
            'Tôi/P/2/sub nghe/V/0/root bạn/N/2/dob mệt/A/3/nmod',
            'Tôi/P/2/sub nói/V/0/root bạn/N/2/dob đẹp/A/3/nmod',
        ):
            with self.subTest(tags=tags):
                self.check(tags, ' '.join(w.text for w in parse(tags)), 'literal')
        self.check('Tôi/P/2/sub biết/V/0/root quả/Nc/2/dob táo/N/3/nmod xanh/A/3/nmod',
                   'Tôi quả táo xanh biết', 'object')
        self.check('Bạn/N/2/sub biết/V/0/root một/M/4/det người/N/2/dob tốt/A/4/nmod',
                   'Bạn người tốt một biết', 'object')

    def test_time_and_manner_questions_are_not_declarative_objects(self):
        for tags in (
            'Bạn/N/2/sub đi/V/0/root lúc_nào/P/2/dob',
            'Bạn/N/2/sub mua/V/0/root sách/N/2/dob lúc_nào/P/3/det',
            'Bạn/N/3/sub không/R/3/adv đi/V/0/root lúc_nào/P/3/dob',
            'Bạn/N/2/sub học/V/0/root bao_lâu/P/2/dob',
            'Bạn/N/2/sub làm/V/0/root thế_nào/P/2/dob',
        ):
            original = ' '.join(word.text for word in parse(tags))
            for punctuation in ('', '?'):
                with self.subTest(text=original + punctuation):
                    self.check(tags, original, 'literal', punctuation)

    def test_recent_action_is_not_reduced_to_an_unmarked_action(self):
        self.check('Tôi/P/3/sub vừa/R/3/adv uống/V/0/root nước/N/3/dob', 'Tôi vừa uống nước', 'literal')
        self.check('Bạn/N/3/sub vừa/R/3/adv nói/V/0/root gì/P/3/dob', 'Bạn vừa nói gì', 'literal', '?')

    def test_question_preserves_a_measure_even_if_tagged_as_classifier(self):
        self.check('Tôi/P/2/sub uống/V/0/root mấy/L/4/det ly/Nc/2/dob sữa/N/4/nmod',
                   'Tôi ly sữa uống mấy', 'question', '?')

    def test_clocks_and_nested_quantities_are_not_simple_counts(self):
        self.check('tám/M/2/det giờ/Nu/0/root mười_lăm/N/2/nmod', 'tám giờ mười lăm', 'literal')
        self.check('một/M/2/det nhóm/N/0/root hai/M/4/det người/N/2/nmod', 'một nhóm hai người', 'literal')

    def check(self, tags, expected, rule, punctuation=''):
        words = parse(tags)
        text = ' '.join(w.text for w in words) + punctuation
        result = grammar.convert(text, lambda _: words)
        self.assertEqual(result.gloss, expected)
        self.assertEqual(result.rule, rule)

    def test_object_before_verb_and_negative_last(self):
        self.check('tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob', 'tôi nước uống không', 'negative')
        self.check('Chúng_tôi/P/3/sub không/R/3/adv kiểm_tra/V/0/root điện_thoại/N/3/dob',
                   'Chúng tôi điện thoại kiểm tra không', 'negative', '.')
        self.check('Chị/N/4/sub ấy/P/1/det không/R/4/adv uống/V/0/root cà_phê/N/4/dob',
                   'Chị ấy cà phê uống không', 'negative')
        self.check('Tôi/P/3/sub chưa/R/3/adv đọc/V/0/root sách/N/3/dob', 'Tôi sách đọc chưa', 'negative')
        self.check('Không/R/2/adv ăn/V/0/root', 'ăn Không', 'negative')
        self.check('Tôi/P/2/sub uống/V/0/root nước/N/2/dob nước/N/3/nmod', 'Tôi nước nước uống', 'object')
        self.check('Tôi/P/3/sub không/R/3/adv biết/V/0/root bơi/V/3/vmod', 'Tôi biết bơi không', 'negative')

    def test_number_inside_phrase_not_ordinal(self):
        self.check('Hai/M/2/det quả/Nc/0/root táo/N/2/nmod', 'quả táo Hai', 'number')
        self.check('Người/N/0/root thứ/N/1/nmod nhất/M/2/det', 'Người thứ nhất', 'literal')
        self.check('Tôi/P/0/root 19/M/3/det tuổi/N/1/nmod', 'Tôi tuổi 19', 'number')
        self.check('Tôi/P/2/sub ăn/V/0/root hai/M/4/det quả/Nc/2/dob táo/N/4/nmod xanh/A/4/nmod',
                   'Tôi quả táo xanh hai ăn', 'object')
        self.check('Hai/M/2/det người/N/3/sub uống/V/0/root nước/N/3/dob', 'người Hai nước uống', 'object')

    def test_interrogatives_keep_the_whole_predicate(self):
        self.check('Ai/P/2/sub ăn/V/0/root táo/N/2/dob', 'táo ăn Ai', 'question', '?')
        self.check('Ai/P/2/sub biết/V/0/root bơi/V/2/vmod', 'biết bơi Ai', 'question', '?')
        self.check('Cường/Np/2/sub ăn/V/0/root mấy/L/4/det quả/Nc/2/dob táo/N/4/nmod',
                   'Cường táo ăn mấy', 'question', '?')
        self.check('Tại_sao/X/3/dep bạn/N/3/sub uống/V/0/root nước/N/3/dob',
                   'bạn nước uống Tại sao', 'question', '?')
        self.check('Bạn/N/2/sub uống/V/0/root mấy/L/4/det cốc/N/2/dob nước/N/4/nmod',
                   'Bạn cốc nước uống mấy', 'question', '?')

    def test_contextual_shortening(self):
        self.check('Bạn/N/3/sub tên/N/1/nmod là/V/0/root gì/P/3/dob', 'Bạn tên gì', 'question', '?')
        self.check('Tôi/P/3/sub tên/N/3/sub là/V/0/root Hiếu/Np/3/dob', 'Tôi tên Hiếu', 'reduced')
        self.check('Khế/N/3/sub thì/C/3/dep chua/A/0/root', 'Khế chua', 'reduced')
        self.check('Một/M/2/det năm/N/3/sub có/V/0/root mấy/L/5/det mùa/N/3/dob',
                   'Một năm mùa mấy', 'question', '?')
        self.check('Tôi/P/3/sub đã/R/3/adv đọc/V/0/root sách/N/3/dob', 'Tôi sách đọc', 'object')
        self.check('Tôi/P/2/sub mua/V/0/root những/L/4/det quyển/Nc/2/dob sách/N/4/nmod',
                   'Tôi quyển sách mua', 'object')

    def test_no_partial_rules_or_crossing_boundaries(self):
        words = parse('Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob')
        for text in ('Tôi không uống nước?', 'Tôi không uống nước!', 'Tôi không. uống nước.',
                     'Tôi không uống nước,', 'Tôi không uống nước sữa', 'Tôi chẳng uống nước'):
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, lambda _: words).rule, 'literal')
        self.assertEqual(grammar.convert('Tôi không uống nước', lambda _: []).rule, 'literal')
        for tags in ('Tôi/P/4/sub không/R/4/adv không/R/4/adv uống/V/0/root',
                     'Tôi/P/3/sub không/R/3/adv muốn/V/0/root uống/V/3/vmod nước/N/4/dob',
                     'Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob và/Cc/3/coord ăn/V/5/conj cơm/N/6/dob',
                     'Tôi/P/3/sub không/R/3/adv nhìn/V/0/root được/R/3/adv gì/P/3/dob',
                     'Tôi/P/3/sub không/R/3/adv uống/V/0/root nước/N/3/dob ở/E/4/loc nhà/N/5/pob'):
            with self.subTest(tags=tags):
                original = ' '.join(w.text for w in parse(tags))
                self.check(tags, original, 'literal')

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_thesis_examples_with_local_model(self):
        analyze = vncorenlp.load(Path('.vsl'))
        examples = {
            'Hai quả táo': 'quả táo hai', 'Người thứ nhất': 'người thứ nhất', 'Không ăn': 'ăn không',
            'Cô ấy ăn táo.': 'cô ấy táo ăn', 'Ai ăn táo?': 'táo ăn ai',
            'Cường ăn mấy quả táo?': 'cường táo ăn mấy', 'Cường không ăn táo.': 'cường táo ăn không',
            'Bạn tên là gì?': 'bạn tên gì', 'Tôi tên là Hiếu': 'tôi tên hiếu', 'Khế thì chua': 'khế chua',
            'Mít thì ngọt': 'mít ngọt', 'Tôi 19 tuổi': 'tôi tuổi 19', 'Tôi không đi': 'tôi đi không',
            'Tôi không chơi': 'tôi chơi không', 'Tôi thích mèo': 'tôi mèo thích', 'Ai biết bơi?': 'biết bơi ai',
            'Tôi không thích rắn': 'tôi rắn thích không', 'Một năm có mấy mùa?': 'một năm mùa mấy',
            'Một tuần có mấy ngày?': 'một tuần ngày mấy', 'Một năm có mấy tháng?': 'một năm tháng mấy',
            'Bến Tre nổi tiếng là tỉnh có dừa ngon nhất Việt Nam': 'bến tre nổi tiếng dừa ngon nhất việt nam',
        }
        for text, target in examples.items():
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, analyze).gloss.casefold(), target)
