import unittest
from pathlib import Path

from vsl import grammar, vncorenlp


def parse(tags):
    """Compact transcripts of the model's wseg,pos,parse output, without final punctuation."""
    return [vncorenlp.Token(surface.replace('_', ' '), pos, int(head), rel)
            for surface, pos, head, rel in (field.split('/') for field in tags.split())]


class GrammarTests(unittest.TestCase):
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
