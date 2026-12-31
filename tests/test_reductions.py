import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from tests.test_api import sentences
from tests.test_grammar import parse
from vsl import api, assets, compose, grammar, lexicon, qipedc, vncorenlp


class Reductions(unittest.TestCase):
    def test_instrument(self):
        words = parse('viết/V/0/root bằng/E/1/mnr bút_chì/N/2/pob')
        conversion = grammar.convert('viết bằng bút chì', lambda _: words)
        self.assertEqual((conversion.gloss, conversion.order), ('viết bút chì', [0, 2, 3]))
        self.assertEqual(conversion.words, ['viết', 'bằng', 'bút chì'])

    def test_no_partial_word(self):
        entries = qipedc._index([('W00380', 'bút', '', 'Danh từ', 0), ('W00001', 'chì', '', 'Danh từ', 0)])
        signs = dict.fromkeys(lexicon.keys())
        for tags in ['bút_chì/N/0/root', 'viết/V/0/root bằng/E/1/mnr bút_chì/N/2/pob',
                     'Tôi/P/2/sub mua/V/0/root bút_chì/N/2/dob']:
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            result = compose.resolve(text, entries, {'W00380': {}, 'W00001': {}}, signs, lambda _: words)
            self.assertEqual((result['parts'], result['missing']), ([], ['bút chì']))

    def test_fixed_and_missing_signs_after_reduction(self):
        entries = qipedc._index([('W00194', 'bằng', '', 'Tính từ', 0), ('W00381', 'bút bi', '', 'Danh từ', 0)])
        words = parse('viết/V/0/root bằng/E/1/mnr bút_bi/N/2/pob')
        result = compose.resolve('viết bằng bút bi', entries, {'W00194': {}, 'W00381': {}},
                                 dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual([p['label'] for p in result['parts']], ['VIẾT', 'BÚT BI'])

    def test_coordinate_and_instrument_reductions_keep_source_offsets(self):
        words = parse('Tôi/P/4/sub và/Cc/1/nmod bạn/N/1/nmod đi/V/0/root bằng/E/4/mnr xe_đạp/N/5/pob hôm_qua/N/6/nmod')
        text = 'Tôi và bạn đi bằng xe đạp hôm qua'
        result = grammar.convert(text, lambda _: words)
        self.assertEqual(result.order, [7, 8, 0, 2, 3, 5, 6])
        self.assertEqual(result.words, ['Tôi', 'và', 'bạn', 'đi', 'bằng', 'xe đạp', 'hôm qua'])
        entries = qipedc._index([('W00194', 'bằng', 'Không hơn, không kém.', 'Tính từ', 0),
                                 ('W03959', 'xe đạp', '', 'Danh từ', 0)])
        result = compose.resolve(text, entries, {'W00194': {}, 'W03959': {}}, dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual([p['label'] for p in result['parts']], ['HÔM QUA', 'TÔI', 'BẠN', 'ĐI', 'XE ĐẠP'])

    def test_equality_clip_needs_comparative_evidence_in_a_sentence(self):
        entries = qipedc._index([('W00194', 'bằng', 'Không hơn, không kém.', 'Tính từ', 0),
                                 ('W03959', 'xe đạp', '', 'Danh từ', 0), ('W00381', 'bút bi', '', 'Danh từ', 0),
                                 ('W03224T', 'thầy giáo', '', 'Danh từ', 0)], all_regions=True)
        media = dict.fromkeys(['W00194', 'W03959', 'W00381', 'W03224T'])
        signs = dict.fromkeys(lexicon.keys())
        signs['S010', 'NHANH'] = None
        for text, tags in [
            ('Bạn đi bằng xe đạp không?', 'Bạn/N/2/sub đi/V/0/root bằng/E/2/mnr xe_đạp/N/3/pob không/R/2/adv'),
            ('Tôi viết nhanh bằng bút bi', 'Tôi/P/2/sub viết/V/0/root nhanh/A/2/vmod bằng/E/2/mnr bút_bi/N/4/pob'),
            ('Viết bằng bút bi!', 'Viết/V/0/root bằng/E/1/mnr bút_bi/N/2/pob'),
            ('Tôi đi bằng xe đạp', ''),  # no parser
        ]:
            with self.subTest(text=text):
                result = compose.resolve(text, entries, media, signs, (lambda _: parse(tags)) if tags else None, region='T')
                self.assertEqual((result['parts'], result['missing']), ([], ['bằng']))
                self.assertEqual(result['gloss'], text.rstrip('?!'))
        for tags in ['Tôi/P/2/sub bằng/E/0/root bạn/N/2/pob',
                     'Tôi/P/3/sub không/R/3/adv chạy/V/0/root bằng/E/3/mnr thầy_giáo/N/4/pob']:
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            with self.subTest(text=text):
                result = compose.resolve(text, entries, media, signs, lambda _: words, region='T')
                self.assertEqual([p['label'] for p in result['parts']], [w.text.upper() for w in words])
                self.assertEqual(result['parts'][-2]['id'], 'W00194')

    def test_missing_response_keeps_the_gloss_separate_from_playback(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        entries = qipedc._index([('W00380', 'bút', '', 'Danh từ', 0)])
        words = parse('viết/V/0/root bằng/E/1/mnr bút_chì/N/2/pob')
        with patch.object(assets, 'sentences', return_value=sentences()), patch.object(qipedc, 'load', return_value=entries), \
                patch.object(vncorenlp, 'load', return_value=lambda _: words), TestClient(api.create_app(root)) as client:
            response = client.post('/api/translate', json={'text': 'viết bằng bút chì'},
                                   headers={'X-VSL-Playback': 'compose'})
            self.assertEqual(response.status_code, 404)
            data = response.json()
            self.assertEqual(data.get('gloss'), 'viết bút chì')
            self.assertEqual(data['words'], ['viết', 'bằng', 'bút chì'])
            self.assertIn('bút chì', data['missing'])
            self.assertNotIn('bằng', data['missing'])

    def test_ambiguous_connectives(self):
        for tags in ['Tôi/P/2/sub bằng/E/0/root bạn/N/2/pob', 'Tôi/P/2/sub chạy/V/0/root bằng/E/2/mnr bạn/N/3/pob',
                     'Hai/M/3/dep bằng/E/1/mnr hai/M/0/root', 'Tôi/P/2/sub viết/V/0/root và/Cc/2/coord vẽ/V/3/conj',
                     'Tôi/P/2/sub giúp/V/0/root anh/N/2/dob học/V/2/vmod', 'hộ/N/0/root gia_đình/N/1/nmod',
                     'Mẹ/N/2/sub nhờ/V/0/root tôi/P/2/dob giúp/V/2/vmod em/N/4/dob',
                     'Tôi/P/3/sub hay/Cc/3/adv ăn/V/0/root cơm/N/3/dob', 'Tôi/P/3/sub vẫn/R/3/adv đi/V/0/root',
                     'Tôi/P/3/sub không/R/3/adv mua/V/0/root bút/N/3/dob và/Cc/4/coord sách/N/5/conj']:
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            self.assertEqual(grammar.convert(text, lambda _: words).gloss, text)

    def test_instrument_must_not_disappear_in_special_predicate_orders(self):
        for tags, expected in [
            ('Tôi/P/2/sub đến/V/0/root trường/N/2/loc bằng/E/2/mnr xe_đạp/N/4/pob', 'Tôi đến trường xe đạp'),
            ('Tôi/P/2/sub học/V/0/root lớp/N/2/dob ba/M/3/det bằng/E/2/mnr máy_tính/N/5/pob', 'Tôi học lớp ba máy tính'),
            ('Tôi/P/2/sub có/V/0/root xe/N/2/dob bằng/E/2/mnr gỗ/N/4/pob', 'Tôi có xe bằng gỗ'),
            ('Tôi/P/2/sub chạy/V/0/root bằng/E/2/mnr bố/N/3/pob', 'Tôi chạy bằng bố'),
            ('Viết/V/0/root bằng/E/1/mnr bút_chì/N/2/pob hôm_qua/N/3/nmod', 'hôm qua Viết bút chì'),
        ]:
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, lambda _: words).gloss, expected)

    def test_exclamation_retains_words_even_when_not_reordering(self):
        words = parse('Viết/V/0/root bằng/E/1/mnr bút_chì/N/2/pob')
        result = grammar.convert('Viết bằng bút chì!', lambda _: words)
        self.assertEqual(result.words, ['Viết', 'bằng', 'bút chì'])
        self.assertEqual(result.rule, 'literal')

    def test_exclamation_after_time_comma_keeps_whole_words_and_literal_order(self):
        words = parse('Hôm_qua/N/3/tmp tôi/P/3/sub viết/V/0/root bằng/E/3/mnr bút_chì/N/4/pob')
        text = 'Hôm qua, tôi viết bằng bút chì!'
        result = grammar.convert(text, lambda _: words)
        self.assertEqual(result.words, ['Hôm qua', 'tôi', 'viết', 'bằng', 'bút chì'])
        self.assertEqual((result.rule, result.gloss), ('literal', 'Hôm qua tôi viết bằng bút chì'))
        entries = qipedc._index([('W00380', 'bút', '', 'Danh từ', 0), ('W00194', 'bằng', '', 'Tính từ', 0)])
        result = compose.resolve(text, entries, {'W00380': {}, 'W00194': {}}, dict.fromkeys(lexicon.keys()), lambda _: words)
        self.assertEqual((result['missing'], result['parts']), (['bằng', 'bút chì'], []))
        # A comma after a proper name is not a time separator.
        named = parse('Mai/Np/3/sub tôi/P/3/sub viết/V/0/root')
        self.assertEqual(grammar.convert('Mai, tôi viết!', lambda _: named).gloss, 'Mai, tôi viết')

    def test_manner_edge_alone_does_not_prove_an_instrument(self):
        for tags in ['Tôi/P/3/sub không/R/3/adv bơi/V/0/root bằng/E/3/mnr thầy_giáo/N/4/pob',
                     'Tôi/P/2/sub làm/V/0/root bàn/N/2/dob bằng/E/2/mnr gỗ/N/4/pob',
                     'Tôi/P/2/sub viết/V/0/root bằng/E/2/mnr bút_chì/N/3/pob và/Cc/4/coord bạn/N/5/conj']:
            words = parse(tags)
            text = ' '.join(w.text for w in words)
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, lambda _: words).gloss, text)

    @unittest.skipUnless(Path('.vsl/vncorenlp/VnCoreNLP-1.2.jar').exists(), 'Cần prepare-grammar')
    def test_table_1_1_and_unseen_contexts_on_local_model(self):
        analyze = vncorenlp.load(Path('.vsl'))
        for text, expected in [
            ('Viết bằng bút chì', 'Viết bút chì'),
            ('Ăn và mặc là nhu cầu của mọi người', 'Ăn mặc là nhu cầu mọi người'),
            ('Tôi và anh đi học', 'Tôi anh đi học'),
            ('Anh ăn cháo hay ăn cơm?', 'Anh ăn cháo ăn cơm'),
            ('Mặc dầu trời mưa, tôi vẫn đi học', 'trời mưa tôi đi học'),
            ('Lấy hộ chị quyển sách', 'Lấy chị quyển sách'),
            ('Buổi sáng anh dắt xe giúp tôi ra cổng', 'Buổi sáng anh dắt xe tôi ra cổng'),
            ('Áo của anh màu xanh', 'Áo anh màu xanh'),
            ('Tôi đi bằng xe đạp', 'Tôi đi xe đạp'),
            ('Tôi không đi bằng xe đạp', 'Tôi đi xe đạp không'),
            ('Tôi và bạn đi bằng xe đạp', 'Tôi bạn đi xe đạp'),
            ('Tôi và bạn viết bằng bút bi', 'Tôi bạn viết bút bi'),
            ('Tôi và bạn đi bằng xe đạp hôm qua', 'hôm qua Tôi bạn đi xe đạp'),
            ('Hôm qua, tôi và bạn đi bằng xe đạp', 'Hôm qua tôi bạn đi xe đạp'),
            ('Tôi mua bút và sách bằng tiền', 'Tôi mua bút sách tiền'),
            ('Hôm qua, tôi viết bằng bút máy.', 'Hôm qua tôi viết bút máy'),
            ('Hôm qua, tôi đi học!', 'Hôm qua tôi đi học'),
            ('Hôm qua, tôi uống nước!', 'Hôm qua tôi uống nước'),
            ('Tôi viết bằng bút chì hôm qua', 'hôm qua Tôi viết bút chì'),
            ('Tôi viết bằng bút chì và bút bi', 'Tôi viết bút chì bút bi'),
            ('Tôi viết thư bằng bút mực', 'Tôi thư viết bút mực'),
            ('Tôi cắt giấy bằng kéo', 'Tôi giấy cắt kéo'),
            ('Tôi ăn bằng đũa', 'Tôi ăn đũa'),
            ('Tôi không chạy bằng em trai', 'Tôi không chạy bằng em trai'),
            ('Tôi không chạy bằng thầy giáo', 'Tôi không chạy bằng thầy giáo'),
            ('Tôi không bơi bằng thầy giáo', 'Tôi không bơi bằng thầy giáo'),
            ('Tôi không hát bằng ca sĩ', 'Tôi không hát bằng ca sĩ'),
            ('Tôi làm bàn bằng gỗ', 'Tôi làm bàn bằng gỗ'),
            ('Tôi mua bút và sách', 'Tôi mua bút sách'),
            ('Bạn uống nước hay uống sữa?', 'Bạn uống nước uống sữa'),
            ('Mua hộ tôi quyển vở', 'Mua tôi quyển vở'),
            ('Chiếc áo của chị màu đỏ', 'Chiếc áo chị màu đỏ'),
            ('Tôi uống nước nhé', 'Tôi nước uống'),
            ('Tôi viết và vẽ', 'Tôi viết và vẽ'),
            ('Tôi không có bút chì', 'Tôi không có bút chì'),
            ('Tôi ăn nhiều bằng Anh', 'Tôi ăn nhiều bằng Anh'),
        ]:
            with self.subTest(text=text):
                self.assertEqual(grammar.convert(text, analyze).gloss, expected)
