# Kiểm tra luật dịch tiếng Việt → VSL

**Kết luận:** VnCoreNLP và bộ chuyển đổi cho đúng thứ tự từ ở 8/8 ví dụ bảng 1.1, 7/7 ví dụ bảng 3.4–3.8, 13/13 dòng có số ở bảng 3.13 và ví dụ luật 128. **Chưa triển khai đầy đủ hệ thống trong luận án.** Còn thiếu nhiều ngữ cảnh rút gọn, thay đồng nghĩa, đánh vần và quy trình duyệt luật mới. Không có bản gốc của toàn bộ 8.025 luật để kiểm từng luật.[21][9]

Nguồn đối chiếu: [luận án Nguyễn Thị Bích Điệp (2023)](../../VSL-DIC/uftai-ve-tai-day30075.pdf). Đã rà bản quét 119 trang bằng OCR tiếng Việt, đọc lại ảnh các bảng vì OCR bỏ sót ô. Số trang dưới đây là **trang in / trang PDF**. Ví dụ được so theo từ, bỏ khác biệt hoa/thường và dấu câu ở đầu ra. Dấu `?`, dấu phẩy và vị trí từ trong đầu vào vẫn có thể quyết định luật.[21]

- `[x]` Đã kiểm tra kết quả nêu trong dòng bằng JVM cục bộ. Không suy rộng thành mọi câu cùng dạng, hay chứng nhận cách ký.
- `[ ]` **Một phần**: có điều kiện hẹp hoặc mới có kết quả chữ. **Thiếu**: chưa có cơ chế đó. **Chưa đối chiếu được**: thiếu nguồn gốc để kết luận.
- Mã chính: [phân tích và chuyển trật tự](../../vsl/grammar.py), [ghép mẫu](../../vsl/compose.py), [phản hồi API](../../vsl/api.py). Kết quả chữ (*gloss*) là chuỗi đơn vị dự kiến trước khi tìm video.

## 1. Rút gọn theo quan hệ ngữ pháp

### Bảng 1.1, tr. 8–10 / 18–20 [21]

Kiểm bằng `test_table_1_1_and_unseen_contexts_on_local_model` trong [test_reductions.py](../../tests/test_reductions.py). Giữ từ nếu không nhận diện được quan hệ. Không áp dụng một danh sách từ cấm cho mọi câu.

- [x] **Công cụ** (`_instrument`, `_predicate`): `viết bằng bút chì` → `viết bút chì`. VnCoreNLP: `viết/V/root · bằng/E/mnr · bút_chì/N/pob`. Giữ công cụ sau động từ; không đảo như tân ngữ. `Tôi đi bằng xe đạp` → `Tôi đi xe đạp`. Quan hệ `mnr → pob` cũng gặp trong so sánh. Chỉ lược khi động từ và cả cụm phương tiện thuộc một nhóm tương thích đã khai báo. Giữ `bằng` trong `Tôi ăn nhiều bằng Anh`, `Tôi không chạy bằng em trai`, `Tôi không bơi bằng thầy giáo` và `Tôi làm bàn bằng gỗ`.
- [x] **Hai hoạt động làm chủ đề + sở hữu** (`_links`): `Ăn và mặc là nhu cầu của mọi người` → `Ăn mặc là nhu cầu mọi người`. Giữ `là`, `mọi người`.
- [x] **Đồng chủ ngữ** (`_coordinated`, `_links`, `_linked_clause`): `Tôi và anh đi học` → `Tôi anh đi học`. Cũng thử `Tôi mua bút và sách`. Khi kết hợp với công cụ và thời gian: `Hôm qua, tôi và bạn đi bằng xe đạp` → `Hôm qua tôi bạn đi xe đạp`. Không tự bỏ `và` giữa hai động từ tự do.
- [x] **Lựa chọn có lặp động từ** (`_links`): `Anh ăn cháo hay ăn cơm?` → `Anh ăn cháo ăn cơm`. Giữ `hay` chỉ thói quen.
- [x] **Nhượng bộ** (`_concession`): `Mặc dầu trời mưa, tôi vẫn đi học` → `trời mưa tôi đi học`. Kiểm vị trí dấu phẩy, hai chủ ngữ và quan hệ `vẫn` với động từ thứ hai. Không xóa `vẫn` đứng riêng.
- [x] **Làm hộ** (`_links`): `Lấy hộ chị quyển sách` → `Lấy chị quyển sách`. Cần người nhận và cụm vật có danh từ chỉ loại. Không áp dụng cho `hộ gia đình`.
- [x] **Làm giúp** (`_links`, `_timed_clause`): `Buổi sáng anh dắt xe giúp tôi ra cổng` → `Buổi sáng anh dắt xe tôi ra cổng`. Giữ `giúp` làm vị ngữ chính.
- [x] **Sở hữu** (`_links`, `_noun`): `Áo của anh màu xanh` → `Áo anh màu xanh`. Không xóa chủ sở hữu.

`test_no_partial_word` và `test_missing_response_keeps_the_gloss_separate_from_playback` kiểm độc lập khâu ghép. Với `viết bằng bút chì`, biên từ trước rút gọn là `viết · bằng · bút chì`, thứ tự tiếng sau rút gọn là `0, 2, 3`. Nếu chỉ có `bút` hoặc `chì`, trả `missing: ["bút chì"]` và hiện `viết bút chì`; không phát một phần. Danh mục QIPEDC ghim có `gọt bút chì` và `gọt bút chì (cái)`, không có `bút chì` độc lập.[2] Đã tìm thấy [mục Hải Phòng](https://ngonngukyhieu.org/but-chi-1126/) dẫn VSDIC; chưa nhập vì chưa xác minh quyền trích và chất lượng mẫu.[15]

**Chọn nghĩa khi ghép:** QIPEDC mô tả `W00194` là “Không hơn, không kém.”[2] Khi ghép câu mới, chỉ chọn mã này khi có dấu hiệu so sánh. `Bạn đi bằng xe đạp không?` chưa có luật rút gọn tương ứng: giữ câu chữ, báo thiếu `bằng` thay vì phát ký hiệu so sánh. Với dấu `!`, vẫn giữ trật tự tiếng Việt và biên từ sau trạng ngữ thời gian hợp lệ: `Hôm qua, tôi đi học!` phát `HÔM QUA → TÔI → ĐI HỌC`.

### Bảng 3.3, tr. 47 / 57; tình thái, tr. 8–10 / 18–20 [21]

Các từ trong bảng là ví dụ theo loại từ. Đánh dấu theo độ phủ **cả nhóm**, kể cả khi đã có một ví dụ đúng. Xem thêm `test_contextual_shortening`, `test_recent_action_is_not_reduced_to_an_unmarked_action` và `test_ambiguous_connectives`.

- [ ] **Định từ — một phần.** `_noun` lược `những`, `các` khi là định từ đầu cụm. Còn `mỗi, từng, mọi, cái, mấy`; phân biệt lượng, `mỗi ngày`, từ hỏi `mấy`, danh từ chỉ loại và nhãn cố định.
- [ ] **Phụ từ — một phần.** `_predicate` lược `đã, đang, sẽ` khi bổ nghĩa trực tiếp cho động từ; `_patterns` và `_nominal` xử lý một số cấu trúc `là`. Giữ `vừa` trong `Tôi vừa uống nước`; chưa có luật chung cho `mới, từng, xong, rồi, rất, hơi, khí, quá`.
- [ ] **Tiểu từ tình thái — một phần.** Có điều kiện cho `nhé, ạ, nhỉ` cuối câu kể: `Tôi uống nước nhé` → `Tôi nước uống`. Còn `à, a, á, ấy, chắc, chăng, cho, chứ, có, vậy, đâu, hả, hử` và các cách gắn khác. Không xóa từ hỏi hoặc đại từ chỉ người.
- [ ] **Cảm thán — thiếu.** Chưa phân biệt lời gọi, đáp, cảm thán (`ơi, vâng, dạ, bẩm, thưa, ừ, ôi, trời ơi, ô, ủa, kìa, ái, than ôi, hỡi ôi, eo ôi, ôi giời ơi…`). Dấu `!` giữ trật tự, vẫn lấy biên từ nếu phân tích được.
- [ ] **Trợ từ nhấn mạnh — thiếu.** Chưa có luật tổng quát cho `cả, chính, đích, đúng, chỉ, những, đến, tận, ngay…`. `đến` cũng có thể chỉ chuyển động.
- [ ] **Động từ tình thái — thiếu luật tổng quát.** `nên, cần, phải, cần phải, có thể, bị, được, mắc phải, trông, mong, chúc, ước, cầu, muốn, dám, định, nỡ, thôi, đành…` có thể đổi nghĩa nếu bỏ. `Tôi muốn uống nước` hiện giữ nguyên. Câu đã có trong kho không chứng minh có luật sinh câu mới.
- [ ] **Giới từ chính danh — một phần.** Có cặp `mặc dầu … vẫn` ở trên. Chưa có luật chung cho `tại, bởi, vì, từ, tuy, nếu, dù…` hay bước tính tần suất để quyết định bỏ từ như mô tả ở tr. 47.
- [ ] **Câu mệnh lệnh và nét mặt — thiếu.** `Đi học nhé` và `Đi học đi!` chưa được rút gọn. Chưa sinh biểu cảm để thể hiện câu hỏi, cầu khiến hoặc cảm thán. Có điểm mặt trong video không đồng nghĩa đã truyền đạt đúng sắc thái.

## 2. Năm quy tắc trật tự, tr. 48–49 / 58–59 [21]

Kiểm bằng `test_thesis_examples_with_local_model` và các ca phản ví dụ trong [test_grammar.py](../../tests/test_grammar.py). Khi nhiều luật cùng áp dụng, kiểm cả vị trí của bổ ngữ và phạm vi phủ định.

- [x] **3.4, số đếm** (`_noun`): `Hai quả táo` → `quả táo hai`. Khi tra mẫu số có thể dùng `2`.
- [x] **3.4, số thứ tự**: `Người thứ nhất` → `Người thứ nhất` (`literal`); không đảo như số đếm.
- [x] **3.5, phủ định động từ** (`_predicate`): `Không ăn` → `ăn không`.
- [x] **3.6, câu đơn**: chủ ngữ – động từ – bổ ngữ → chủ ngữ – bổ ngữ – động từ. `Cô ấy ăn táo` → `Cô ấy táo ăn`.
- [x] **3.7, chủ ngữ là từ hỏi**: `Ai ăn táo?` → `táo ăn ai`.
- [x] **3.7, hỏi số lượng trong bổ ngữ**: `Cường ăn mấy quả táo?` → `Cường táo ăn mấy`. Không lược đơn vị đo như `ly` chỉ vì bộ phân tích gán cùng loại.
- [x] **3.8, phủ định cả vị ngữ**: `Cường không ăn táo` → `Cường táo ăn không`. Không ép đảo phủ định kép, câu hỏi phủ định hoặc cụm `không có`.

## 3. Tách từ, phân tích và trích luật

### Bảng 3.9–3.12 và hình 3.2, tr. 49–52 / 59–62 [21]

- [x] **3.9:** đối chiếu biên từ trên 5 câu, bỏ dấu kết câu: `Thái_Nguyên nổi_tiếng là tỉnh có trà ngon nhất Việt_Nam`; `Hôm_nay tôi đi học`; `Con_cái là niềm tự_hào và hạnh_phúc của cha_mẹ`; `Tôi ăn hai quả táo xanh`; `Nhà tôi ở Thái_Nguyên`. Đây là ví dụ tách từ, không phải 5 đáp án dịch.
- [ ] **3.10–3.12 — một phần.** Luận án dùng VietWS và PARSE với nhãn từ loại, cụm từ và mệnh đề. [VnCoreNLP cục bộ](../../vsl/vncorenlp.py) dùng `wseg,pos,parse` và quan hệ phụ thuộc. Có thể kiểm tương đương đầu ra, chưa ánh xạ một-một các cây thành phần `NP/VP/S/SQ…`.
- [x] **Hình 3.2:** giữ `Thái Nguyên`, `nổi tiếng`, `Việt Nam`; khi chuyển dùng mẫu cấu trúc tương ứng luật 128, cho `Thái Nguyên nổi tiếng trà ngon nhất Việt Nam`.

### Bảng 3.13, tr. 52–53 / 62–63 [21]

Đối chiếu theo **STT in trên bảng**; bản quét chuyển từ 6 sang 8, không có dòng 7. Các dòng dùng chung cấu trúc được kiểm riêng bằng `test_thesis_examples_with_local_model`.

- [x] 1. `Bạn tên là gì?` → `Bạn tên gì` (`_patterns`).
- [x] 2. `Tôi tên là Hiếu` → `Tôi tên Hiếu` (`_patterns`).
- [x] 3. `Khế thì chua` → `Khế chua` (`_patterns`).
- [x] 4. `Mít thì ngọt` → `Mít ngọt` (`_patterns`).
- [x] 5. `Tôi 19 tuổi` → `Tôi tuổi 19` (`_nominal`).
- [x] 6. `Tôi không đi` → `Tôi đi không` (`_predicate`).
- [x] 8. `Tôi không chơi` → `Tôi chơi không` (`_predicate`).
- [x] 9. `Tôi thích mèo` → `Tôi mèo thích` (`_predicate`).
- [x] 10. `Ai biết bơi?` → `biết bơi ai` (`_predicate`, giữ chuỗi động từ).
- [x] 11. `Tôi không thích rắn` → `Tôi rắn thích không` (`_predicate`).
- [x] 12. `Một năm có mấy mùa?` → `Một năm mùa mấy` (`_quantity`).
- [x] 13. `Một tuần có mấy ngày?` → `Một tuần ngày mấy` (`_quantity`).
- [x] 14. `Một năm có mấy tháng?` → `Một năm tháng mấy` (`_quantity`).

### Thuật toán, tr. 43–46, 52–55 / 53–56, 62–65 [21]

- [ ] **Bước 1, tập luật — chưa đối chiếu được toàn bộ.** Luận án nêu 8.025 luật và dẫn `BichDiep/rules-VSL`; khi kiểm tra, GitHub trả 404.[9] `prepare-grammar` tái trích **8.039 cặp cấu trúc khác nhau** vào `syntax.json`, có 82 cặp có cây rỗng và 474 cấu trúc nguồn có nhiều đích. Không thể suy ra đã có thêm 14 luật, hay đã chạy hết các luật.
- [ ] **Bước 2 và nhánh không khớp ở bước 7 — thiếu tập chờ.** Chưa lưu câu người dùng và sinh luật mới từ đó. [Báo cáo corpus](../../vsl/corpus.py) chỉ sinh ứng viên ngoại tuyến có dẫn số dòng.
- [ ] **Bước 3 và 5 — thiếu chuẩn hóa đồng nghĩa theo nghĩa từ.** Có bí danh từ điển đã kiểm như `má (giống: mẹ)` → `mẹ`; không thay từ đồng nghĩa hàng loạt trước khi phân tích. Chưa đánh vần tên riêng ngoài kho (tr. 45).
- [x] **Bước 4 và 6 — tách từ, phân tích** theo mô hình phụ thuộc nói trên. Có kiểm tra đối chiếu đủ đầu vào trước khi đổi trật tự.
- [x] **Bước 7 — ví dụ 1, luật 128:** `Bến Tre nổi tiếng là tỉnh có dừa ngon nhất Việt Nam` → `Bến Tre nổi tiếng dừa ngon nhất Việt Nam`. `_patterns` kiểm dạng từ loại và vị trí, không tra cứng tên tỉnh hay sản vật.
- [x] **Bước 7 — ví dụ 2:** câu văn dài bắt đầu bằng `Mũi thuyền in một nét mơ hồ…` trả `literal`, giữ thứ tự từ. Cùng một kết quả chữ không chứng minh đã thực hiện bước đưa vào tập chờ.
- [ ] **Bước 8–9 — một phần.** Có trả chuỗi rút gọn, nhưng rút gọn có điều kiện ngay khi so khớp cấu trúc, chưa có bước rút gọn tổng quát độc lập. [test_grammar_compose.py](../../tests/test_grammar_compose.py) kiểm không cắt đôi một ký hiệu cố định để ép thứ tự mới.

## 4. Đối chứng và giới hạn

- [ ] **Chương 4, tr. 70 / 80:** chưa sinh câu huấn luyện từ thượng danh, hạ danh WordNet. Đây là bước làm giàu dữ liệu, không phải phép đổi trật tự khi dịch.[21]
- [x] **Hình 5.1–5.2, tr. 76 / 86:** `Mít thì ngọt` → `Mít ngọt`, `Tôi đang ăn cơm` → `Tôi cơm ăn`. Hai kết quả từ luật không chứng minh đã cài mô hình căn chỉnh thống kê hay mạng nơ-ron.[21]
- [x] **Quy ước riêng của dự án:** đưa thời gian xác định lên đầu từ cả ba vị trí. `Hôm qua, tôi đi bằng xe đạp`, `Tôi hôm qua đi bằng xe đạp`, `Tôi đi bằng xe đạp hôm qua` cùng cho `hôm qua tôi đi xe đạp`. Không gán quy ước này cho một dòng của bảng 3.4–3.8. Giữ trạng ngữ chưa rõ hoặc ngày gắn với danh từ như `vé ngày mai`.

**So khớp văn bản trên toàn corpus.** Dùng hai tệp cùng phiên bản, giữ số dòng từ 1, chuẩn hóa Unicode, chữ hoa/thường, gạch dưới và dấu câu.[20][19] So với `6e6b0ee`, 30/10.000 dòng đổi đầu ra: 13 mới khớp, 5 mất khớp, 12 vẫn khác. Tổng khớp **2.794 → 2.802**, kể cả câu giữ nguyên. Các dòng 445, 545, 1735, 1991 (`Tôi đi làm bằng xe đạp`) và 2500 (`tin đồn lan truyền bằng miệng`) giữ `bằng` trong bản đích; bộ chuyển đổi lược theo quan hệ phương tiện ở bảng 1.1.[21][19] Đây là so chuỗi trên chính kho dùng để sinh ứng viên, không đo độ chính xác trên câu mới, chất lượng pose hoặc mức dễ hiểu đối với người ký.

### Kiểm tra lại tại gốc dự án

Sau [chuẩn bị VnCoreNLP](../../DOCKER.md#ngữ-pháp-và-vncorenlp-cục-bộ), dùng `Vie10k.txt` trong `.vsl/` và tải `VSL10k.txt` từ nguồn [19] vào `.vsl/`. Nếu chưa tải mô hình, các ca `skipUnless` không phải bằng chứng đã đạt.

```bash
.venv/bin/python -m vsl gloss 'viết bằng bút chì'
.venv/bin/python -m unittest -v tests.test_reductions tests.test_grammar tests.test_grammar_compose tests.test_corpus
.venv/bin/python -m vsl.corpus .vsl/VSL10k.txt > .vsl/corpus-check.json
```

Khi mở thêm một luật: ghi trang hoặc dòng nguồn, kiểm tra cây thật và ít nhất một câu khác cùng cấu trúc, thêm phản ví dụ đa nghĩa/phủ định, chạy lại corpus rồi kiểm ghép với mẫu đủ và thiếu. Giữ ứng viên có nhiều đích ở bước đối chiếu.

## Sources

[2] https://qipedc.moet.gov.vn/dictionary
[9] https://github.com/BichDiep/rules-VSL
[15] https://ngonngukyhieu.org/but-chi-1126
[19] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k.txt
[20] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt
[21] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/uftai-ve-tai-day30075.pdf — Nguyễn Thị Bích Điệp, luận án tiến sĩ, 2023
