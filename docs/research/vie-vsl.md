# Từ tiếng Việt đến video ký hiệu Việt Nam: nên khôi phục phần nào?

Khảo sát ngày 24/12/2026 · Kho `sign-translate`, commit `209dadf` · Chiều dịch: tiếng Việt viết → chuỗi nhãn ký hiệu (gloss) → video hoặc pose.[241]

**Đề xuất:** thử dùng lại giao diện [sign/translate](https://github.com/sign/translate) và phần [ghép pose](https://github.com/sign-language-processing/spoken-to-signed-translation) từ mã nguồn gốc.[124][125]
Viết lại phần xử lý tiếng Việt, liên kết nghĩa với ký hiệu và chọn biến thể theo vùng. Thử ViT5-base cùng luật kiểm tra nghĩa trước khi huấn luyện mô hình mới.[213]

**Lý do:** trên 943 dòng có thể kiểm tra cả hai tầng, ViT5-base khớp văn bản đích ở 886 dòng.[213][217][219]
Trong đó chỉ **63 dòng** có mọi từ khớp trực tiếp với nhãn của QIPEDC, ViSign-v1 và phần VieSign-1182 của VieSign-10K; cho phép ghép các từ liền nhau nâng con số này lên 83.[86][113][112]
Đây là kiểm tra dữ liệu, chưa phải tỷ lệ video dịch đúng.

**Phạm vi phiên bản đầu:** ký hiệu miền Bắc. Dùng Thái Nguyên làm mốc kiểm tra riêng; giữ địa phương của từng biến thể. Các phép đo gộp vùng bên dưới chỉ dùng để đối chiếu.

**Chiến lược dữ liệu đã chọn (C):** dùng kho hiện có và bổ sung câu ký liên tục sau khi được phép. Mẫu người dùng xác nhận là [Thời sự 19h ngày 22/12/2026](https://vtvgo.vn/watch/59Fj).[371] Xem [đầu mối và hai lời nhắn cho kho nghiên cứu](vsl-contacts.md).

Bốn bảng dùng ngay cho nghiên cứu:

- [visign-thai-nguyen.csv](visign-thai-nguyen.csv): 140 chuỗi thư mục ứng với 178 dòng trong corpus; 92 chuỗi từ ba đơn vị trở lên.[224][113] Mỗi chuỗi dùng một thư mục người ký và góc chính diện.
- [vsl-media-gaps.csv](vsl-media-gaps.csv): 50 nhãn còn thiếu thường gặp nhất, số dòng chỉ thiếu nhãn đó và gợi ý nơi tra tiếp. “Thiếu” chỉ có nghĩa là chưa khớp nguyên nhãn trong ba danh mục trên.[86][113][112]
- [vsl-media-candidates.csv](vsl-media-candidates.csv): 17 ảnh WebP động tìm được cho 12 trong 50 nhãn, có đường dẫn trang gốc, vùng, phân loại và thời lượng. Cần duyệt nghĩa trước khi đưa vào từ điển, nhất là `cô` và `mình`.[246][259]
- [vsl-news-gaps.csv](vsl-news-gaps.csv): so số câu chỉ thiếu một nhãn khi dùng kho Thái Nguyên với số dòng có cụm chữ đó trong lời thoại **HTV**. Đây là gợi ý tìm mẫu khi khảo sát VTV, chưa có nhãn ký hiệu nào được bổ sung từ bản tin.[132][297]

## 1. Những gì còn lấy lại được trong dự án cũ

GitNexus chưa có chỉ mục cho kho này, nên khảo sát dựa vào `git ls-tree HEAD`, `git cat-file`, `git ls-files`, mã C#, Excel và các bảng Access. Nhánh `master` và `origin/master` cùng ở `209dadf`; ba thư mục con là gitlink `160000` trống, không có `.gitmodules` và thiếu cả ba commit trong cơ sở dữ liệu Git cục bộ.[241]

| Thư mục | SHA trong Git | Kết quả tra upstream lúc khảo sát |
|---|---|---|
| `pose` | `9040894a47b6432f1227e1b2dbdc7f94ea36707b` | Có commit tương ứng.[65] |
| `translate` | `016dd16af3531b3e4a3c3c993c80bc95752cb4dd` | GitHub trả 422 ở `sign/translate`.[148] |
| `spoken-to-signed-translation` | `8832dd9099417cce7a8ca94808ba066f7aca38bd` | GitHub trả 422 ở upstream.[149] |

[DOCKER.md](../../DOCKER.md) mô tả Angular/nginx, Flask chuyển câu thành pose, FastAPI/VnCoreNLP phân tích tiếng Việt và công cụ `convert_vsl_to_lexicon.py` dùng `labels.csv` cùng thư mục `haf`.[234]
[docker-compose.yml](../../docker-compose.yml) tham chiếu các thư mục đang thiếu nên chưa chạy được stack cũ từ bản clone này.[235]
Nếu còn máy cũ, ưu tiên tìm cả thư mục `.git` của hai dự án con, `assets/vsl_lexicon`, `VnCoreNLP`, `labels.csv`, `.pose` và các image Docker cũ.

### Từ điển và luật còn trong kho

| Tài nguyên cục bộ | Kiểm kê trực tiếp | Cách dùng |
|---|---|---|
| `VSL-DIC/bin/Debug/db.accdb` | `Dictionary`: 6.176 dòng, 6.045 nhãn chuẩn hóa khác rỗng; `Synonym`: 61; `Ignore`: 78; `Missing`: 2.240; `Sentence`: 10.000.[236] | Dùng làm nguồn đề xuất nghĩa, từ loại và trường hợp thiếu. Các bảng trên không có đường dẫn video/pose tương ứng. |
| `VSL-DIC/từ điển ngôn ngữ kí hiệu 7000 từ.xlsx` | 7.034 dòng, 4.341 nhãn riêng. `mèo`: 4358 TP.HCM, 4359 Bình Dương, 4360 Hà Nội.[239] | Giữ cả biến thể vùng. Không thấy hyperlink đến media. |
| [Form1.cs](../../VSL-DIC/Form1.cs#L101-L114), [TachNode.cs](../../VSL-DIC/TachNode.cs#L107-L183) | Mã C# đọc cây, bỏ các từ trong `Ignore`, tra ID và tạo riêng cột câu rút gọn.[238][237] | Làm mốc so sánh; đây không phải mã FastAPI/VnCoreNLP đã thất lạc. |

Hai lỗi dễ gặp khi nhập lại dữ liệu:

1. **Không nối các bảng bằng số dòng hoặc ID trần.** Sau khi chuẩn hóa về các cụm chữ/số, chỉ 4.251/10.000 câu tiếng Việt trong `Sentence` (xếp theo `ID`) khớp đúng dòng `Vie10k.txt`.[236][216]
   Trong Access, `mèo` là ID 110, `Con mèo` là 3029; trong QIPEDC, `con mèo` có ba ID `W00772*`.[236][86]
2. **Không nhập mọi cặp trong `Synonym` như từ đồng nghĩa.** Nối `Synonym.ID_DIC` với `Dictionary.ID` có `một → 1`, `hai → 2`, `gì → cái gì`, nhưng cũng có `cấp 2 → việc làm`, `dựa → trường ptcs`.[236][240] Cần kiểm tra từng nghĩa; `một` không phải lúc nào cũng chỉ số lượng.

Trong `TachNode.xuly`, mỗi lần gặp `mấy`, `không`, `gì`, `ai`, chương trình ghi đè lên cùng một biến `will_move_last_str` và chỉ thêm lại giá trị cuối.[237]
Trên corpus công khai, 152 câu nguồn chứa cả `không` và `gì`; 79 câu đích không còn chữ `không`. Ví dụ dòng 1461: “Tôi không nhìn được gì” → “Tôi nhìn được gì”.[216][217]
Đây là nhóm cần người ký kiểm tra phủ định và nét mặt; chưa thể kết luận cả 79 câu sai hay được sinh từ đoạn mã C# này.

## 2. Nguồn video và pose

### Thái Nguyên: hai nguồn cần phân biệt

Trang 43–44 luận án của **Nguyễn Thị Bích Điệp** (2023) nhắc tài liệu nội bộ CLB người khiếm thính Thái Nguyên, các trung tâm giáo dục tại Thái Nguyên, Hà Nội, Hải Phòng và công trình của TS Cao Thị Xuân Mỹ.[233]
VSL-Lexicon có 6.176 đơn vị từ vựng, nhưng khi đó chỉ có **200 mô hình diễn họa FBX**.[233]
Không thấy kho video hay FBX tương ứng trong bản `VSL-Lexicon.rar` công khai.[17]

**[ViSign-v1](https://zenodo.org/records/23457803)** của Hoang Diep Nguyen và cộng sự là một nguồn khác: Zenodo ghi CC BY 4.0, 261 mục từ, 12 người ký, 3.357 lượt ký × 3 góc = 10.071 MP4.[113]
`region_03` là Thái Nguyên: 4 người ký, 1.327 lượt, 3.981 MP4, 254 mục từ có clip chính diện.[132]
Chưa có bằng chứng đây là bộ tài liệu CLB trong luận án.

Cách dùng [bảng Thái Nguyên](visign-thai-nguyen.csv):

1. Lấy `visign_gloss_inventory.csv` và `region_metadata.csv` từ `ViSign-v1.zip`; bảng ghép `Vietnamese term` với `Folder name`.[132]
   Tham chiếu câu theo số dòng **từ 1** trong bản `f57558c` của `Parallel-Corpus-Vie-VSL`; `|` phân cách các dòng có cùng chuỗi.[224]
2. Giữ nguyên `thu_muc_nguoi_ky` là `S010` hoặc `S010_1`, tách `thu_tu_thu_muc` theo khoảng trắng và giữ nguyên dấu và `_`. Với mỗi mục `F` và thư mục `S`, tra `ViSign-v1/{F}/region_03/{S}/front/{F}_region_03_{S}.mp4`.[132]
   Ưu tiên `S010` nếu đủ cả chuỗi, nếu thiếu dùng toàn bộ chuỗi từ `S010_1`.
3. Đợt khảo sát ban đầu giải mã sáu MP4 của `S010`: `MẮT` 47 khung, `TÔI` 40, `ĐAU` 48, `BIẾT` 48, `KHÔNG` 39 và `KHÔNG_BIẾT` 28; đều H.264, 1920×1080, 30 fps.[132]

**Kết quả chạy [CLI](../../README.md):** FFmpeg đã giải mã **94/94** clip cần cho 140 chuỗi, tổng cộng 4.583 khung hình.[132]
Trong 178 dòng, công cụ cách ly dòng 4202; 177 dòng còn lại tương ứng **158 câu tra cứu khác nhau** sau chuẩn hóa.[216][217]
Đây là số câu có thể xem mẫu ghép. Chưa có câu ký liền được duyệt trong lần đo này.

| Dòng | Tiếng Việt | Thứ tự nhãn trong corpus | Kiểm tra được |
|---|---|---|---|
| 316 | Mắt tôi bị đau. | MẮT TÔI ĐAU | MP4 ghép đủ 135 khung, 4,50 giây.[216][217][132] |
| 281, 5361 | Tôi không biết. | TÔI BIẾT KHÔNG | MP4 ghép đủ 127 khung, khoảng 4,23 giây.[216][217][132] |

**Giới hạn hình ảnh:** ở clip gốc `S010/front` của `MẮT`, vùng mặt đã bị làm mờ và che một phần ngón tay khi tay đưa lên mắt (quan sát tại khung 23, đếm từ 0).[132]
Khi duyệt câu này, cần thêm mẫu rõ vị trí tay so với mắt. Không thể dùng hình đã làm mờ để xác nhận nét mặt của người ký.

**Vì sao cần giữ câu nguồn?** Dòng 281 “Tôi không biết.” và dòng 5596 “Tôi không biết à?” có cùng chuỗi `TÔI BIẾT KHÔNG` sau khi bỏ dấu câu, nhưng cây đích phân biệt câu kể và câu hỏi (`S` và `SQ`).[216][217][219]
Ngay trong thư mục `S010` có cả mục 197 `KHÔNG_BIẾT` (tiếng Anh: *Don't know*) và hai mục rời `BIẾT`, `KHÔNG`.[132]
Với câu kể, nên nhờ người ký so sánh `TÔI KHÔNG_BIẾT` với `TÔI BIẾT KHÔNG` và một bản ký liền. Với câu hỏi, cần xác định thêm nét mặt và phạm vi nghi vấn. Lưu loại câu và vị trí phủ định từ đầu, trước khi rút gọn văn bản.

CSV chỉ nhóm **chuỗi tra cứu**, không nhóm câu đồng nghĩa. Ví dụ dòng 4202 là cả một câu báo giá phòng nhưng đích chỉ có `Không`; không nên lấy làm mẫu dịch dù tra đủ tệp.[216][217]

### QIPEDC và kho pose có sẵn

- [Từ điển QIPEDC](https://qipedc.moet.gov.vn/dictionary), `POST /dictionary/getAll`, dữ liệu form `group=20`, `text=`: 4.362 ID, 3.315 nhãn nguyên văn, 3.314 nhãn sau chuẩn hóa. Đọc từ trường `word`; không đếm mỗi biến thể vùng như một nghĩa mới.[38][85][86]
- [Dự án datheobc123](https://github.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/tree/75cba1d0d65ae190ad9268ec05310b3ec7b4017a) cung cấp bảng ánh xạ `test.json` với 4.360 ID và liên kết [pose_format.zip](https://drive.google.com/file/d/1--kB4G0R-iYWNw-WOa45FrboKPbWPvwE/view?usp=sharing).[194][201]
  Đã đọc bảng kê ZIP 3.426.678.619 byte: **4.374 tệp `.pose`**, trong đó có tên tệp trùng cả 4.362 ID QIPEDC; không coi 12 tệp dư là 12 từ mới.[189][86]
  `test.json` thiếu `W04072` và `W04073` so với danh mục đang truy cập.[201][86]
- Trong 4.362 mục trùng ID có 416 cặp cùng CRC và kích thước giải nén; đây là dấu hiệu để kiểm lại tệp trùng, chưa so sánh byte cho mọi cặp.[189]
  Đã đọc ba tệp `W00772*` bằng `pose-format` 0.15.0, có thân, mặt, hai bàn tay và tọa độ thân trong không gian. Pose miền Trung và Nam của riêng mục này **trùng từng byte**.[189]

| `con mèo` | ID | MP4 gốc và pose đã đọc |
|---|---|---|
| Bắc | [W00772B](https://qipedc.moet.gov.vn/videos/W00772B.mp4) | 100 khung, MP4 1280×720.[87][189] |
| Trung | [W00772T](https://qipedc.moet.gov.vn/videos/W00772T.mp4) | 87 khung, MP4 1280×720.[89][189] |
| Nam | [W00772N](https://qipedc.moet.gov.vn/videos/W00772N.mp4) | 87 khung, MP4 1280×720.[88][189] |

Ví dụ thực tế: dòng 9 là “Con mèo ăn cá” → “Mèo ăn cá”, nhưng dòng 549 giữ “Tôi có hai con mèo”.[216][217]
`mèo` và `con mèo` nên cùng trỏ đến nghĩa con vật trong hai ngữ cảnh trên. Không xóa `con` trên mọi câu, không dùng chung ID với `mèo cào` hay `con cú mèo`.[86]

**Vì sao thêm từ đồng nghĩa trước đây ít cải thiện?** Trong các dòng hợp lệ, có 14 dòng chứa lá `mèo`, nhưng chỉ dòng 9 thiếu duy nhất `mèo`. Nếu thêm riêng cách gọi `mèo → con mèo`, số dòng đủ nhãn khi tra từng lá chỉ tăng từ 757 lên 758.[217][219]
Ví dụ dòng 7 còn thiếu `thích`, dòng 8 thiếu `gì`, dòng 549 thiếu `hai`. Có thể tra tiếp `thích`, `Cái gì` và `Số 2` theo ngữ cảnh; khi đã ghép `con mèo` thành một cụm thì không phát thêm ký hiệu `con`.[229][132]

Đã mở được `con mèo` và [con cá](https://qipedc.moet.gov.vn/videos/W00737B.mp4) bản Bắc của QIPEDC, cùng `ĂN` của ViSign-v1 tại Hải Phòng (`region_02/S008`).[87][212][132]
Ba clip này đến từ hai nguồn. Có cả **[mẫu nguyên câu “Con mèo ăn cá”](https://ngonngukyhieu.org/con-meo-an-ca-44)** ở TP.HCM dưới dạng WebP động để đối chiếu chuyển động; nên ưu tiên mẫu liền mạch đúng vùng khi được phép.[117][134]

### Các nguồn bổ sung

| Nguồn | Đã kiểm tra và cách dùng |
|---|---|
| **[VieSign-10K](https://zenodo.org/records/23610105)**, Thang Cap Pham Dinh, CC BY 4.0 | Trang công bố 10.515 video/3.659 lớp; ZIP thực tế có 6.344 MP4 + 4.209 WebM = 10.553 tệp. Chỉ tính 7.664 ID/1.182 lớp có `Meaning` trong `ISLR_447_all_rows.csv` và khớp tên tệp. Có 4.208 ID toàn ZIP trùng QIPEDC, 1.816 ID trùng trong phần 7.664; cần kiểm nội dung và nguồn gốc trước khi cộng kho.[112][131][86] |
| **Từ điển Ngôn ngữ ký hiệu** | Sitemap có 12.101 URL từ, 144 URL câu. Không suy ra số từ khác nhau hoặc số video tải được. `con mèo` có bản Hà Nội, TP.HCM và miền Trung; từng gặp lỗi 403 khi truy cập trực tiếp Vimeo.[4][137][119] Bản miền Trung có trang riêng.[138] |
| **ngonngukyhieu.org** | Có `mèo`, `con mèo` và câu nguyên mẫu.[116][118][117] Có WebP động cho 12 nhãn trong bảng thiếu, gồm `có thể` ở TP.HCM và `thích` ở Bình Dương.[231][232] Không nối bằng đường dẫn bỏ dấu: `co-the-3874` là `có thể`, `co-the-4299` là `cơ thể`.[225][226] |
| **Multi-VSL** | Dữ liệu đa góc, 84.764 dòng nhãn số, 1.000 lớp. Chưa xác nhận đủ bảng nối lớp số với từ tiếng Việt để dùng cho chiều dịch này.[127][133] |
| **VSL400** | 74.259 clip, 400 lớp. Cần làm thủ tục truy cập và ký thỏa thuận sử dụng dữ liệu.[31][146] |
| **VSL-GH** | 300 câu khám sức khỏe theo biến thể TP.HCM, 4.200 lượt quay từ hai góc. README ghi sẽ phát hành video khi công bố; có JSON với mốc gloss. Trong 4.200 bản ghi có 2.092 trường `gloss_sequence` chỉ chứa chuỗi rỗng, cần đọc thêm `gloss_frame_boundaries`.[128][115] |
| **KhangCN/Video_VSL** | Danh mục 8.025 MP4 nhưng chỉ 133 thư mục nhãn; phù hợp xem nhiều mẫu cùng từ hơn là mở rộng số từ. Đã kiểm tra mẫu `meo`.[129][90] |

**Điều kiện sử dụng.** Corpus của Bích Điệp giới hạn cho nghiên cứu và giáo dục, yêu cầu trích dẫn.[220]
Hai bản ghi Zenodo ViSign-v1 và VieSign-10K ghi CC BY 4.0; ghi công tác giả, dẫn nguồn và nêu biến đổi khi trích pose.[113][112]
Cần xác nhận riêng các tệp trùng nguồn và phạm vi dùng của dữ liệu bên thứ ba. Chưa xác minh được quyền tải hàng loạt, huấn luyện, trích hoặc phân phối lại video QIPEDC, hai từ điển web hay kho pose trên Drive.[38][189][194]

## 3. Đo độ phủ và chọn từ nên bổ sung

**Mẫu số.** Corpus của Bích Điệp có 10.000 cặp.[224]
Đọc từng dòng `VSL10k_phantich.txt`, lấy lá bằng regex `\([^\s()]+ ([^()]+)\)`, chuẩn hóa Unicode NFC, `casefold`, đổi `_` thành khoảng trắng và gộp khoảng trắng.[219]
Trong mỗi lá, giữ các cụm chữ/số bằng `[^\W_]+`, nối bằng khoảng trắng, bỏ lá rỗng và coi mỗi lá còn lại là một đơn vị kể cả khi có nhiều âm tiết.
Loại 82 cây `(())` và 56 dòng khác có chuỗi lá lệch văn bản đích sau cùng phép chuẩn hóa; còn **9.862 dòng, 53.998 lượt, 4.533 đơn vị khác nhau**.[217][219]

Chuẩn hóa nhãn từ điển bằng NFC, `casefold`, đổi `_` thành khoảng trắng và gộp khoảng trắng, giữ nguyên chú thích nghĩa. Một dòng “đủ nhãn” khi mọi đơn vị đều có trong danh mục; đếm theo dòng, chưa gộp các câu lặp. Kết quả sau là phép đo của khảo sát từ các danh mục có video và hai từ điển văn bản trong kho.[86][112][113]

| Danh mục | Nhãn riêng | Lượt tra được / 53.998 | Dòng đủ nhãn / 9.862 |
|---|---:|---:|---:|
| Access `Dictionary`[236] | 6.045 | 35.220 · 65,22% | 1.600 · 16,22% |
| Excel `remove dup`[239] | 4.341 | 33.710 · 62,43% | 1.357 · 13,76% |
| QIPEDC `word` | 3.314 | 10.646 · 19,72% | 83 · 0,84% |
| ViSign-v1 `Vietnamese term` | 261 | 19.057 · 35,29% | 183 · 1,86% |
| VieSign-1182 `Meaning` | 1.182 | 12.223 · 22,64% | 98 · 0,99% |
| Hai bộ Zenodo | 1.356 | 25.177 · 46,63% | 476 · 4,83% |
| **Ba danh mục video: QIPEDC + hai bộ Zenodo** | **3.871** | **28.688 · 53,13%** | **757 · 7,68%** |
| Ba danh mục + nhãn `test.json` chưa duyệt | 4.026 | 29.512 · 54,65% | 804 · 8,15% |
| Ba danh mục + 12 nhãn WebP chưa duyệt, không thêm `test.json` | 3.883 | 31.377 · 58,11% | 1.075 · 10,90% |
| Hợp tất cả nhãn văn bản (Access, Synonym, Excel) và ba danh mục video | 7.384 | 40.839 · 75,63% | 2.833 · 28,73% |

**Khớp cụm có tác dụng nhưng chưa đủ.** Thử mọi đoạn lá liền nhau, chọn các đoạn không chồng nhau phủ nhiều lá nhất bằng quy hoạch động. Với ba danh mục video nguyên bản, độ phủ tăng từ 53,13% lên **56,17%**, từ 757 lên **941 dòng** (9,54%).[86][112][113]
Nếu thêm nhãn `test.json` chưa duyệt, đạt 57,72% và 1.005 dòng nhưng có rủi ro chọn sai nghĩa: `2` trong JSON có thể trỏ đến biểu thức `2 < 6` thay vì riêng số 2.[201][86]

Độ phủ **chuỗi nhãn** có thể thấp vì `mèo` khác `con mèo`, hoặc cao giả tạo vì trùng chữ nhưng sai nghĩa, khác vùng, clip thiếu tay hoặc pose không dùng được. Không tính đánh vần là khớp từ. Access và Excel không chứng minh có media.[236][239]

### Dùng bảng thiếu để tránh quay lại từ đã có

Trong [vsl-media-gaps.csv](vsl-media-gaps.csv), `luot` là số lần xuất hiện của nhãn chưa có trong ba danh mục gốc; `so_dong` đếm mỗi dòng một lần. `dong_chi_thieu_nhan_nay` đếm các dòng mà tập nhãn thiếu chỉ còn đúng nhãn này. `dong_vi_du` là số dòng đầu tiên, tính từ 1; xếp theo lượt giảm dần, khi bằng nhau dùng thứ tự gặp đầu tiên.[217][219]
Bốn cột cuối là cờ có nhãn nguyên văn sau chuẩn hóa ở Access, Excel, `Synonym` và `test.json`.[236][239][201]

- **Tra lại trước khi quay:** `một` 934 lượt, `gì` 370, `với` 363.[219]
  Kiểm tra số `1`/`Số 1`, `Cái gì` và `D0166` (`cùng / với (giới từ)`) theo nghĩa trong từng câu.[86][113]
- **Ưu tiên theo số dòng có thể hoàn thành:** `nó` 67, `vâng` 61, `gì` 48, `có thể` 48, `đó` 46.[217][219]
  Xác định cách chỉ người/vật, lịch sự, loại câu và vùng trước khi gán mỗi nhãn một clip. Tách tên riêng `Nam` khỏi các nghĩa khác của `nam`.
- **Trần mô phỏng:** nếu xử lý đúng mọi lần gặp 50 nhãn đầu, giữ nguyên cách khớp từng lá, độ phủ sẽ thành 39.175/53.998 lượt (72,55%) và 2.513/9.862 dòng (25,48%).[217][219] Đây là giả định lý tưởng, không phải kết quả sau khi quay 50 video.

### Đã tìm lại được gì trong 50 nhãn?

Dùng các phần cuối đường dẫn từ sitemap của `tudienngonngukyhieu.com` để **tìm ứng viên** cho 50 nhãn, rồi tra `wp-json/wp/v2/posts` của `ngonngukyhieu.org` theo tham số `slug`. Trong 178 tên đường dẫn thử, nhận được 108 bản ghi; chỉ 17 bản ghi khớp tiêu đề tiếng Việt có dấu sau chuẩn hóa.[4][225][226]
Đã kiểm tra cấu trúc RIFF/WebP cho cả 17 tệp: đếm khung `ANMF` và cộng thời gian hiển thị của chúng cho một vòng lặp. [Bảng ứng viên](vsl-media-candidates.csv) ghi đường dẫn gốc của từng tệp, không sao chép hình ảnh. `hang_thieu` nối với `hang` trong bảng 50 nhãn; `nam_tai_lieu` và `phan_loai_nguon` là thông tin do trang gốc ghi.[245][247][248]

| Nhãn | Biến thể tìm được | Gợi ý thẩm định |
|---|---|---|
| `đó`, `có thể`, `thích` | Bình Dương, TP.HCM, Bình Dương, theo thứ tự.[245][225][229] | Đối chiếu từ chỉ vị trí với cách chỉ đối tượng trong hội thoại. |
| `đừng`, `nhiều` | `đừng` có bản Hải Phòng và Bình Dương; `nhiều` có bản Bình Dương.[247][248][249] | Giữ cả hai biến thể, thử trong câu mệnh lệnh phủ định. |
| `xin`, `nữa` | `xin` ở Cần Thơ và Bình Dương; `nữa` ở Bình Dương.[250][251][252] | Phân biệt yêu cầu, cách nói lịch sự và cụm cố định. |
| `bây giờ`, `chắc chắn` | `bây giờ` ở Hà Nội; `chắc chắn` ở Hà Nội và TP.HCM.[253][257][258] | Kiểm tra nghĩa trong câu, vì nhãn phân loại có thể khác giữa các nguồn. |
| `gặp` | Hà Nội, Bình Dương và TP.HCM.[254][255][256] | Đối chiếu hướng tay và vai người tham gia. |
| `cô`, `mình` | Hải Phòng ghi `cô` ở nhóm gia đình; Bình Dương ghi `mình` ở nhóm bộ phận cơ thể.[246][259] | Không tự dùng cho đại từ trong “Cô ấy đã khóc” (192) hay “Mình không rảnh” (295).[216] |

Nếu chỉ so chữ, 12 nhãn này xuất hiện 2.689 lần và giúp thêm 318 dòng đủ nhãn. Đây là phép đo gộp nhiều vùng, chưa kiểm định nghĩa hoặc quyền sử dụng; không nâng số liệu cơ sở của ba danh mục ban đầu.[217][219]

### Bản tin có thể bổ sung những gì cho phiên bản miền Bắc?

**Ưu tiên lấy câu ký liền mạch và ngữ cảnh của cụm từ.** Trong lời thoại HTV có nhiều ví dụ cho `có thể`, nhưng rất ít cho `vâng`.[295][296][294]
Việc một từ xuất hiện trong lời nói chưa cho biết nó có ký hiệu riêng hay xuất hiện ở giây nào.[333]

#### Hai nguồn VTV cần kiểm tra riêng

- **Mẫu cần xin:** `59Fj`, *Bản tin Thời sự 19h* ngày 22/12/2026. Trang mô tả cả phiên bản có phiên dịch ký hiệu.[371] Liên kết để nhận diện số phát sóng; đề nghị Đài cung cấp đúng bản có phiên dịch và lời cùng bản. Chưa có dữ liệu hình ảnh, transcript hay quyền sử dụng của số này trong dự án.
- *Việt Nam hôm nay* trên VTV1 bắt đầu có phiên dịch ngày 16/03/2020 theo ACDC, đơn vị phối hợp với CCIHP và VTV.[277][275]
  Trong ảnh ACDC, ô phiên dịch ở **trên phải**.[335]
- *Bản tin Thời sự khiếm thính* là bản biên tập từ *Thời sự 19h*, chuyển từ VTV2 sang VTVgo ngày 01/04/2025.[337]
  Ảnh minh họa của VTV có ô phiên dịch ở **dưới trái**.[351] Nên lấy lời thoại của chính bản có ký hiệu vì bản thường có thể khác nội dung.
- Trang xem lại *Việt Nam hôm nay* liệt kê các số phát sóng theo ngày.[281]
  Trong HTML số 08/06/2025 không thấy bản chép lời, tệp SRT hay VTT; ảnh đại diện không thấy ô phiên dịch.[313][315] Chưa kiểm tra video cả số, chưa xác nhận có luồng phụ đề riêng hoặc mọi bản xem lại đều giữ phiên dịch. Không cố định một góc cắt và không suy vùng ký từ tên đài.

VTV.vn yêu cầu chấp thuận bằng văn bản trước khi sao chép; điều khoản VTVgo cấm khai thác, thu thập hoặc phân tách dữ liệu từ ứng dụng.[313][353] Nên hỏi trực tiếp VTV về bản ghi riêng của phiên dịch viên trước khi thu nhỏ vào góc hình, kịch bản/phụ đề cùng phiên bản và phạm vi được phép lưu trữ, trích pose, huấn luyện, chia sẻ. Đầu mối lịch sử cho chương trình VTV1 là ACDC và CCIHP.[277]

#### Đối chiếu thử bằng lời thoại HTV

[ViSL-News](https://huggingface.co/datasets/kha2612/ViSL-News) dùng bản tin **HTV Tin Tức 2024–2025**.[297]
Nhóm tác giả dùng ViSL-Tool để chọn vùng hình, loại cảnh không phù hợp, nhận dạng lời nói, chia câu, căn thời gian và nhờ chuyên gia kiểm tra tập đánh giá.[298]
Tại `97fcb3c`, kho công khai có ba CSV `file_id, start, end, text, signer_id` và tài liệu, không kèm video, URL gốc từng dòng, chuỗi gloss hay trường vùng miền.[287][295]
Tác giả giới hạn mục đích ở nghiên cứu phi thương mại; không coi dữ liệu HTV là mẫu ký miền Bắc.[298]

Đã đếm trực tiếp 24.399 dòng train, 997 validation và 999 test, tổng **26.395**.[295][296][294]
Mỗi dòng chỉ tính một lần cho từng nhãn, kể cả khi lặp trong câu.
Giữ nguyên 50 nhãn của [bảng thiếu gộp vùng](vsl-media-gaps.csv) để đối chiếu, không xếp lại thành 50 nhãn thiếu nhất Thái Nguyên. [Bảng bản tin](vsl-news-gaps.csv) nối qua `hang_thieu` và `nhan`.

| Nhãn | Dòng Vie–VSL chỉ thiếu nhãn này với Thái Nguyên | Câu nguồn riêng trong số đó | Dòng lời thoại HTV chứa cụm chữ |
|---|---:|---:|---:|
| `có thể` | 16 | 14 | 1.051 |
| `chắc chắn` | 21 | 13 | 43 |
| `không thể` | 6 | 5 | 141 |
| `vâng` | 34 | 17 | 1 |
| `đừng` | 3 | 3 | 6 |

- **Cột `tn_*`:** trên 9.862 dòng ở mục 3, lấy tập lá đích trừ 254 nhãn có tệp `region_03/*/front` của ViSign-v1.[132][219]
  `tn_chi_thieu_dong` đếm số dòng mà hiệu hai tập chỉ còn đúng nhãn đó; `tn_chi_thieu_nguon_rieng` gộp theo câu tiếng Việt nguồn đã chuẩn hóa.[216] Chưa xét khả năng ghép clip cùng người hay tính phù hợp về nghĩa.
- **Cột `htv_*`:** chuẩn hóa `text` và câu nguồn bằng NFC, `casefold`, lấy cụm chữ/số `[^\W_]+` rồi nối bằng khoảng trắng. Tìm dãy đơn vị liền nhau có đủ ranh giới và giữ dấu tiếng Việt. Cả 50 nhãn đều có mặt trong văn bản, 47 nhãn có ít nhất 10 dòng.[295][296][294]
- **Cẩn thận với nghĩa:** 204 dòng có chữ `thích`, trong đó 73 dòng chứa ít nhất một trong `giải thích`, `kích thích`, `thích ứng`, `thích hợp`.[295][296][294]
  Không lấy các cụm đó làm ví dụ cho “Tôi thích bạn” (dòng 208).[216]
- **Khớp nguyên câu rất hiếm:** khi bỏ dấu câu như trên, chỉ một câu chung giữa 9.356 câu tiếng Việt nguồn riêng của Vie–VSL và 26.357 câu riêng của ViSL-News: “Điều đó là không thể.” (dòng 5063 và dòng dữ liệu train 5776, đếm từ 1, không tính tiêu đề).[216][295]
  Mốc `52,943–53,504` của bản ghi HTV chỉ dài 0,561 giây; cần xem cả đoạn trước và sau để xác định phần ký tương ứng.[295] Phép so chữ không đo mức tương đương về nghĩa.

Tiền tố `VTV` trong `ISLR_447_all_rows.csv` của VieSign-10K có ở 3.528 ID với 485 nhãn sau chuẩn hóa.[131]
Bảng này không nối ID với chương trình, ngày phát hay câu gốc nên không thể quy chúng cho *Việt Nam hôm nay*.[131]

#### Khi duyệt một đoạn có quyền sử dụng

Khi phiên dịch, người ký có thể đổi trật tự hoặc bỏ cả câu. Mốc phụ đề đồng bộ với tiếng nói có thể lệch so với thời gian ký.[333]
Nghiên cứu trên truyền hình bằng ngôn ngữ ký hiệu Anh phân biệt việc căn câu với việc tìm một ký hiệu đã có mẫu trong video liên tục.[310][309] Không áp dụng một độ trễ cố định cho VTV.

1. Giữ riêng mốc lời và mốc ký. Nếu thiếu phụ đề thì nhận dạng tiếng nói để tìm đoạn ứng viên. Kiểm tra mặt, hai tay và khoảng chuyển tiếp ở hai đầu; cho phép nhiều câu lời nói ứng với một đoạn ký hoặc không có bản dịch.
2. Nhờ người Điếc sử dụng biến thể miền Bắc xem đoạn ký trước khi đọc lời, diễn đạt lại nghĩa và đánh dấu vùng, phủ định, số, tên riêng. Nếu đạt, giữ cặp **câu – đoạn ký**. Chỉ thêm nhãn từ/cụm sau khi xác nhận được nghĩa và ranh giới qua nhiều ngữ cảnh; với từ chưa có mẫu, cần người ký chỉ ra lần đầu.
3. Báo riêng số câu ký đúng nghĩa được duyệt, số nghĩa mới và số câu đích dùng được thêm trên mỗi giờ duyệt. Dùng các câu đủ nghĩa cho đánh giá hoặc học chuyển động; muốn huấn luyện tiếng Việt → gloss vẫn cần chú thích gloss. Tách tập theo bản tin, tin phát lại và người ký trước khi đo tổng quát hóa.

## 4. Transformer có hơn luật không?

### Bằng chứng trong luận án và bài báo

[Luận án](../../VSL-DIC/uftai-ve-tai-day30075.pdf#page=104) dùng Multi-BLEU trên 500 câu giao tiếp, y học, kỹ thuật và văn học; dưới đây là kết quả bảng 5.6, trang 94 (trang 104 trong PDF).[233]
[Bài báo cùng nhóm](https://doi.org/10.15625/1813-9663/18025), bảng 5, làm tròn điểm Transformer 10K thành 65,2.[143][144]

| Mô hình | Dữ liệu gốc 10K | Làm giàu 60K |
|---|---:|---:|
| Luật | **68,02** | 68,02 |
| IBM | 42,31 | 60,32 |
| IBM cải tiến | 48,75 | 76,25 |
| Seq2Seq | 58,53 | 81,44 |
| Transformer | 65,22 | **89,23** |

Transformer thấp hơn luật 2,80 điểm ở 10K và cao hơn 21,21 điểm ở 60K.[233]
Tập làm giàu thay từ theo nhóm quan hệ trong WordNet và giữ nhiều cấu trúc câu, nên không tương đương 60.000 câu độc lập do người ký biên soạn.[143]
**BLEU là điểm tương đồng văn bản**, không phải phần trăm chính xác ngữ nghĩa hoặc tỷ lệ người xem hiểu video.[233][143]

Đã lấy được [10K và cây cú pháp](https://github.com/BichDiep/Parallel-Corpus-Vie-VSL).[11][224]
Chưa tìm được bản 60K hay tập kiểm tra 500 câu có thể xác nhận đúng phiên bản thí nghiệm. Có một issue hỏi về dữ liệu tăng cường.[147]

### Tính lại trên 949 câu có dự đoán công khai

Dùng tệp dự đoán của `DucHien2809/nlp-closecubee` tại `5dfc69f`.[221][222]
Cả 949 cặp đều khớp câu nguồn, đích và lá cây nguồn của corpus Bích Điệp theo `id` bắt đầu từ 0 sau chuẩn hóa.[213][224]
Đã tính lại điểm từ dự đoán có sẵn, không huấn luyện hoặc chạy lại trọng số. Không so ngang các số này với bảng 500 câu của luận án.[233]

Mọi phương án dùng chung cách chấm: Unicode NFC, không phân biệt hoa thường, giữ dấu tiếng Việt, chỉ lấy cụm chữ/số `[^\W_]+`, tách cả `_`, bỏ dấu câu. Dùng `nltk` 3.9.2 `corpus_bleu` mặc định bốn bậc × 100, một tham chiếu; “khớp cả câu” là chuỗi sau chuẩn hóa trùng hoàn toàn. Vì cách tách khác, điểm có thể khác bảng của các repo.[213][214][215]

| Phương án | BLEU-4 | Khớp cả câu / 949 | Khớp và đủ nhãn / 943 |
|---|---:|---:|---:|
| Chép nguyên tiếng Việt | 62,19 | 243 · 25,61% | 18 |
| Xấp xỉ cột rút gọn của `TachNode` | 81,05 | 600 · 63,22% | 51 |
| ViT5-base, 15 epoch | 95,91 | 891 · 93,89% | 63 |
| BARTpho-syllable | 95,49 | 872 · 91,89% | 62 |
| Tổ hợp MBR | 96,09 | 897 · 94,52% | 63 |

Mốc **xấp xỉ luật** dùng lá cây **nguồn** từ `Vie10k_phantich.txt`, bỏ các lá có trong `Ignore`, tách bốn từ chuyển cuối câu và chỉ thêm lại từ cuối trong nhóm như `TachNode`.[218][236][237]
Phép mô phỏng không dùng cây đích để dịch, không chạy chương trình C# và không đại diện cho bộ luật đầy đủ của luận án.

Cột cuối chỉ xét **943/949** dòng có cây đích hợp lệ.[213][217][219]
Trên 943 dòng, 67 dòng đích đủ nhãn trực tiếp; 886 dự đoán ViT5 khớp văn bản và 63 dòng thỏa cả hai. Thử khớp cụm thì 87 dòng đích đủ nhãn và 83 dòng thỏa cả hai.[86][112][113]
Không kết luận 63 video đã dịch đúng: mới kiểm tra tên nhãn theo phân đoạn của câu tham chiếu.

Trong 949 câu, 582 câu chỉ cần xóa đơn vị theo cách tách trên, 243 câu giống hệt nguồn.[213][216][217]
ViT5 khớp 553/582 câu chỉ xóa nhưng bỏ chữ `thế` trong `thế chấp` (dòng 3553), đổi chữ cuối của `M-C-K-I-N-N-E-Y` thành `W` (4269).[213]
Trên cùng 949 câu, ViT5 khớp tham chiếu và mốc luật không khớp ở 306 câu; 15 câu có kết quả ngược lại.[213][218][237]
Nên bảo vệ cụm cố định và tên riêng, tránh áp dụng danh sách từ loại bỏ một cách độc lập.

### Kiểm tra trên tập khác

Từ repo `datheobc123`, lấy dự đoán của các mô hình học trên bản 10K của họ: tập kiểm tra có 1.871 dòng; tập khác `vsl1k3_eval_dedup_strict` có 717 dòng.[204][205]
Đã so khóa câu nguồn chuẩn hóa giữa train, validation, test và 717 dòng: không có khóa trùng giữa bốn phần. Kiểm tra này không loại trừ các câu khác từ nhưng chung khuôn.[205]

| Mô hình | 1.871 dòng cùng bộ: BLEU / khớp câu | 717 dòng bộ khác: BLEU / khớp câu |
|---|---:|---:|
| Chép nguyên | 71,22 / 37,31% | 35,96 / 11,72% |
| ViT5-base | 96,36 / 94,23% | 33,27 / 10,60% |
| BARTpho-syllable | 95,47 / 90,86% | 36,68 / 10,32% |

Cùng cách chấm như bảng 949 câu, tách `_` vì 392/717 câu đích dùng dấu này.[208]
ViT5-base giảm mạnh khi đổi bộ; BARTpho chỉ nhỉnh hơn chép nguyên 0,72 BLEU ở bộ khác.[207][208][210]
Ví dụ “trời sắp mưa đến nơi rồi kìa” có đích `mưa sắp`; ViT5 sinh `trời sắp mưa đến nơi rồi`.[208]
Sự khác nhau về cách ghi gloss và miền câu đều có thể ảnh hưởng điểm.

Không gộp hai bộ cùng tên 10K: theo chuẩn hóa trên, 1.870/1.871 câu nguồn có trong bản Bích Điệp, nhưng chỉ **1.428** cặp khớp cả đích.[207][209][224]
Chẳng hạn “Đó là luật” giữ `là` ở một bản và bỏ `là` ở bản kia.[207][217]

### Điều kiện cho một phép so sánh mới

- Với 10.000 cặp gốc, nếu chuẩn hóa chữ và khoảng trắng nhưng giữ dấu câu, còn 9.385 nguồn, 9.199 đích, 9.405 cặp riêng, 20 nguồn có nhiều đích.[216][217]
  Kiểm tra thủ công cả câu lệch nghĩa: dòng 3119 hỏi số điện thoại nhưng đích nói về máy bán hàng; dòng 3158 lệch hẳn chủ đề.[216][217]
- Chốt phiên bản và quy ước gloss theo vùng. Chia nhóm theo nguồn, câu gần trùng và mẫu cú pháp **trước** khi tăng cường; chỉ sinh thêm câu trong train. Giữ riêng tập ngoài miền do người ký bản địa hiệu đính. Khi đánh giá video, giữ cả người ký ngoài tập huấn luyện.
- So chép nguyên, luật đã sửa, ViT5-base, BARTpho-syllable và mô hình kết hợp trên cùng đầu vào. Báo BLEU/chrF, khớp câu, số lỗi phủ định, nghi vấn, số, tên riêng; đo riêng tỷ lệ đủ ký hiệu đúng nghĩa, đúng vùng, đúng người ký và tỷ lệ phải đánh vần.
- Cho người Điếc dùng biến thể mục tiêu xem video không phụ đề, diễn đạt lại nội dung hoặc trả lời câu hỏi về ý chính. So riêng ký hiệu người thật liền câu, clip rời ghép và pose. Không dùng tăng BLEU làm tiêu chí duy nhất để chọn hệ thống.

## 5. Lựa chọn kỹ thuật và thu thập tiếp

Các ký tự A/B/C trong bảng dưới đây so sánh **kiến trúc phần mềm**. Phương án C về **nguồn dữ liệu** đã chọn ở đầu báo cáo vẫn có thể dùng với kiến trúc A.

| Hướng | Lợi ích | Chi phí hoặc giới hạn |
|---|---|---|
| **A. Dùng lại phần hiển thị và ghép pose, thay phần dịch tiếng Việt** | Upstream có `POST /gloss-to-pose` nhận `tokens` đã xếp thứ tự, hỗ trợ kho CSV/PostgreSQL; công cụ dòng lệnh báo độ phủ. Tách được lỗi dịch khỏi lỗi tra cứu.[10][125] | Phải ghim phiên bản, kiểm tra hợp đồng API, chủ động báo nhãn thiếu. `PoseLookup` có thể lọc kết quả không tìm thấy; bảng đánh vần đã kiểm tra không có `vi`.[142][99] |
| **B. Dùng pipeline tiếng Việt riêng, thử video thật trước** | `datheobc123` có ViT5, tìm cụm, tìm theo nghĩa, đánh vần và pose; `vu-wspace` tham khảo chọn video theo vùng; `fuocchu` tham khảo luồng Gemini → pose → MP4.[194][181][130] | Phải kiểm tra quyền dùng mã, trọng số và dữ liệu; điểm gần về ngữ nghĩa không đủ để tự thay ký hiệu. Đã mở được [thư mục checkpoint](https://drive.google.com/drive/folders/14bk9Qc_ATOc9Q691xHm1JWIJVovue43a?usp=sharing); chưa xác nhận chạy suy luận.[197][211] |
| **C. Tự phát triển toàn bộ, kể cả sinh chuyển động** | Hữu ích khi có đủ cặp câu – video liền mạch cùng vùng, có mốc thời gian và thông tin nét mặt. | Chi phí thu thập và thẩm định cao nhất. Hai bộ Zenodo chính hiện là ký hiệu rời, không trực tiếp dạy được chuyển động giữa từ trong câu.[112][113] |

**Chọn A cho kiến trúc, dùng B để đối chứng.** Tách đường đi thành năm bước có thể đo riêng:

1. Chuẩn hóa tiếng Việt, bảo toàn số, tên riêng, phủ định, nghi vấn, cụm cố định và vị trí từ trong câu gốc. Dùng phân tích cú pháp như một tín hiệu khi cần.
2. Sinh một số phương án gloss bằng ViT5-base; giữ luật cho trường hợp rõ nghĩa và kiểm tra lỗi quan trọng. Không chọn phương án chỉ vì mọi từ có clip.
3. Liên kết cụm nguồn và đích với `concept_id` có nghĩa cụ thể. Ví dụ `mèo` và `con mèo` có thể cùng nghĩa; `mèo cào` là mục riêng. Tách bảng nghĩa, cách gọi và tài sản: `source`, `source_id`, `region`, `signer`, `view`, vị trí bắt đầu/kết thúc ký, `license`, `review_status`, đường dẫn clip/pose. Giữ nguồn cho từng ánh xạ.
4. Ưu tiên câu/cụm liền đã duyệt, sau đó ký hiệu cùng vùng và người ký. Chỉ dùng tìm kiếm ngữ nghĩa để đề xuất ứng viên. Khi thiếu, đánh vần tên riêng nếu có bảng chữ cái phù hợp; còn lại trả rõ phần chưa biểu đạt được. Không tự chuyển vùng hoặc bỏ từ phủ định.
5. So video thật và pose trên cùng câu. Kiểm tra tay, nét mặt, hướng nhìn, chuyển tiếp và hiểu nghĩa trước khi chọn cách hiển thị. Không dùng `haf` như mã chung: IANA ghi `haf` là Hải Phòng, `hab` là Hà Nội, `hos` là TP.HCM và `vsl` là ngôn ngữ ký hiệu Venezuela.[154]

### Thứ tự lấy dữ liệu

1. Bắt đầu bằng hai câu đã giải mã đủ clip. Chọn 20–30 câu thuộc cùng một chủ đề trong CSV Thái Nguyên; nhờ người ký duyệt nghĩa và ghi một bản ký liền làm đối chứng. Chỉ trích thêm pose của clip đủ chất lượng và có quyền dùng.
2. Liên hệ TS Nguyễn Thị Bích Điệp tại **ntbdiep@ictu.edu.vn** để hỏi bản 60K, tập kiểm tra 500 câu, luật đầy đủ, các FBX và đầu mối CLB Thái Nguyên.[53][143]
   Hỏi QIPEDC qua **qipedc.pmb@moet.gov.vn** về bảng nghĩa, biến thể, tải theo lô, trích pose, huấn luyện và phân phối.[157]
3. Rà 50 nhãn thiếu: chuẩn hóa số, kiểm tra cụm, phân nghĩa và đối chiếu nguồn khác trước. Sau từng lượt, tính lại số câu hoàn thành trong miền đã chọn. Quay bổ sung theo số câu được hoàn thành và mức nghiêm trọng của lỗi, không theo số lượng file.
4. Với dữ liệu mới, thống nhất quyền dùng video, pose và mô hình với người tham gia. Quay rõ mặt, thân trên và hai tay; lưu vùng, người ký, góc máy, lần lặp, nghĩa, mốc ký và bản câu liền. Có ít nhất một người ký cùng vùng duyệt độc lập; lưu các cách diễn đạt hợp lệ thay vì ép về một chuỗi duy nhất.

### Ghi công cho các bảng đi kèm

Bốn CSV là kết quả đối chiếu phục vụ nghiên cứu, không chứa video, pose hoặc trọng số. Nguồn văn bản: BichDiep, *Parallel-Corpus-Vie-VSL*, `f57558c`, dùng cho nghiên cứu và giáo dục theo điều kiện của tác giả.[224][220]
Bảng bản tin chỉ xuất số đếm tổng hợp từ *ViSL-News* của `kha2612` tại `97fcb3c` và đối chiếu với *ViSign-v1*.[298][132]
Tên thư mục và biến thể được chọn từ *ViSign-V1* của Hoang Diep Nguyen và cộng sự (CC BY 4.0); bảng thiếu còn sử dụng *VieSign-10K* của Thang Cap Pham Dinh (CC BY 4.0) và danh mục QIPEDC.[113][112][86]
Đã chuẩn hóa nhãn, đối chiếu, nhóm dòng trùng và tính lại số đếm. Bảng ứng viên dùng tiêu đề, vùng, năm, phân loại và liên kết của `ngonngukyhieu.org` ghi trong từng dòng; số khung và thời lượng do khảo sát tính từ tệp WebP.[231][232]

## Sources

[4] https://tudienngonngukyhieu.com/sitemap.xml — Sơ đồ các trang từ và câu
[10] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/main/README.md — API nhận gloss xếp sẵn
[11] https://github.com/BichDiep/Parallel-Corpus-Vie-VSL — BichDiep – Parallel Corpus Vie–VSL, từ điển và điều kiện sử dụng
[17] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/main/VSL-Lexicon.rar — VSL-Lexicon của Bích Điệp
[31] https://zenodo.org/records/17943574 — VSL400, truy cập có điều kiện
[38] https://qipedc.moet.gov.vn/dictionary — QIPEDC, từ điển ký hiệu
[53] https://repository.ictu.edu.vn/giang-vien/nguyen-thi-bich-diep — ICTU, Nguyễn Thị Bích Điệp
[65] https://api.github.com/repos/sign-language-processing/pose/commits/9040894a47b6432f1227e1b2dbdc7f94ea36707b — Commit pose upstream
[85] https://qipedc.moet.gov.vn/js/user/viewDictionary.js — Mã truy vấn danh mục của QIPEDC
[86] https://qipedc.moet.gov.vn/dictionary/getAll — QIPEDC, API POST
[87] https://qipedc.moet.gov.vn/videos/W00772B.mp4 — Con mèo, Bắc
[88] https://qipedc.moet.gov.vn/videos/W00772N.mp4 — Con mèo, Nam
[89] https://qipedc.moet.gov.vn/videos/W00772T.mp4 — Con mèo, Trung
[90] https://huggingface.co/datasets/KhangCN/Video_VSL/resolve/main/videos/train/meo/meo_0000.mp4
[99] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/main/spoken_to_signed/assets/fingerspelling_lexicon/index.csv — Bảng chữ cái upstream
[112] https://zenodo.org/records/23610105 — VieSign-10K, Thang Cap Pham Dinh, CC BY 4.0
[113] https://zenodo.org/records/23457803 — ViSign-V1, Hoang Diep Nguyen và cộng sự, CC BY 4.0
[115] https://raw.githubusercontent.com/nguyentheanh822/VSL-GH/HEAD/data/dataset.json — VSL-GH, metadata
[116] https://ngonngukyhieu.org/meo-2249
[117] https://ngonngukyhieu.org/con-meo-an-ca-44 — Con mèo ăn cá, TP.HCM
[118] https://ngonngukyhieu.org/con-meo-11774
[119] https://tudienngonngukyhieu.com/tu-ngu/con-meo-11774 — Con mèo, TP.HCM
[124] https://github.com/sign/translate — Giao diện sign/translate
[125] https://github.com/sign-language-processing/spoken-to-signed-translation — Dịch vụ spoken-to-signed-translation
[127] https://github.com/Etdihatthoc/Multi-VSL_WACV_2025 — Multi-VSL, WACV 2025
[128] https://github.com/nguyentheanh822/VSL-GH — VSL-GH, câu y tế
[129] https://huggingface.co/datasets/KhangCN/Video_VSL
[130] https://github.com/fuocchu/Text2sign-Vietnamese-Signlanguage-Translator
[131] https://zenodo.org/api/records/23610105/files/VieSign10K.zip/content — VieSign10K.zip, tệp gốc
[132] https://zenodo.org/api/records/23457803/files/ViSign-v1.zip/content — ViSign-v1.zip, tệp gốc
[133] https://raw.githubusercontent.com/Etdihatthoc/Multi-VSL_WACV_2025/HEAD/data/label_1_1000/labels_1_1000.csv
[134] https://ngonngukyhieu.org/wp-content/uploads/2026/07/con-meo-an-ca-44.webp
[137] https://tudienngonngukyhieu.com/tu-ngu/con-meo-11764 — Con mèo, Hà Nội
[138] https://tudienngonngukyhieu.com/tu-ngu/con-meo-11787 — Con mèo, miền Trung
[142] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/main/spoken_to_signed/gloss_to_pose/lookup/lookup.py — PoseLookup
[143] https://vjs.ac.vn/index.php/jcc/article/download/18025/2543254971 — Nguyen, Phung và Vu, JCC 39(2), 2023, bảng 5
[144] https://doi.org/10.15625/1813-9663/18025
[146] https://zenodo.org/records/21366957 — Thỏa thuận sử dụng VSL400
[147] https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/issues/1 — Câu hỏi về phiên bản tăng cường
[148] https://api.github.com/repos/sign/translate/commits/016dd16af3531b3e4a3c3c993c80bc95752cb4dd — Tra SHA của translate
[149] https://api.github.com/repos/sign-language-processing/spoken-to-signed-translation/commits/8832dd9099417cce7a8ca94808ba066f7aca38bd — Tra SHA của spoken-to-signed-translation
[154] https://www.iana.org/assignments/language-subtag-registry/language-subtag-registry — IANA Language Subtag Registry
[157] https://qipedc.moet.gov.vn/contact — Thông tin liên hệ QIPEDC
[181] https://github.com/vu-wspace/Text-to-video-VSL
[189] https://drive.google.com/file/d/1--kB4G0R-iYWNw-WOa45FrboKPbWPvwE/view?usp=sharing — pose_format.zip
[194] https://github.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/tree/75cba1d0d65ae190ad9268ec05310b3ec7b4017a — Hệ thống tiếng Việt → gloss → pose, bản 75cba1d
[197] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/src/vsl/retrieval/retriever.py — Khớp chuỗi và truy hồi theo nghĩa
[201] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/dictionary/test.json — Ánh xạ nhãn tiếng Việt → ID
[204] https://github.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/tree/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/benchmarks — Dự đoán và các phép đo tham khảo
[205] https://github.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/tree/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/splits_leakfree — Các tập chia VSL-10K, VSL-1k3
[207] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/benchmarks/leakfree_vsl10k/vit5_base_vsl10k__vsl10k_test.csv — ViT5-base, 1.871 dòng
[208] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/benchmarks/leakfree_vsl10k_to_1k3/vit5_base_vsl10k__vsl1k3_dedup.csv — ViT5-base, 717 dòng
[209] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/benchmarks/leakfree_vsl10k/bartpho_syllable_vsl10k__vsl10k_test.csv — BARTpho, 1.871 dòng
[210] https://raw.githubusercontent.com/datheobc123/Vietnamese-Text-To-Sign-Lanuage-/75cba1d0d65ae190ad9268ec05310b3ec7b4017a/data/benchmarks/leakfree_vsl10k_to_1k3/bartpho_syllable_vsl10k__vsl1k3_dedup.csv — BARTpho, 717 dòng
[211] https://drive.google.com/drive/folders/14bk9Qc_ATOc9Q691xHm1JWIJVovue43a?usp=sharing — Thư mục trọng số công khai vsl10k
[212] https://qipedc.moet.gov.vn/videos/W00737B.mp4 — Con cá, Bắc
[213] https://raw.githubusercontent.com/DucHien2809/nlp-closecubee/5dfc69fc0b4f9a4185d89b729ce5cc3c72acaa6d/outputs/vit5_base_15ep/predictions_test.jsonl — Dự đoán ViT5-base, 949 dòng
[214] https://raw.githubusercontent.com/DucHien2809/nlp-closecubee/5dfc69fc0b4f9a4185d89b729ce5cc3c72acaa6d/outputs/bartpho_syllable/predictions_test.jsonl — Dự đoán BARTpho, 949 dòng
[215] https://raw.githubusercontent.com/DucHien2809/nlp-closecubee/5dfc69fc0b4f9a4185d89b729ce5cc3c72acaa6d/outputs/ensemble_mbr/predictions_test.jsonl — Dự đoán tổ hợp MBR, 949 dòng
[216] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt — Câu nguồn tiếng Việt
[217] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k.txt — Văn bản đích
[218] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k_phantich.txt — Cây cú pháp nguồn
[219] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k_phantich.txt — Cây cú pháp đích
[220] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/README.md — Điều kiện dùng corpus
[221] https://raw.githubusercontent.com/DucHien2809/nlp-closecubee/5dfc69fc0b4f9a4185d89b729ce5cc3c72acaa6d/README.md — DucHien2809, mô hình và tập chia
[222] https://github.com/DucHien2809/nlp-closecubee/tree/5dfc69fc0b4f9a4185d89b729ce5cc3c72acaa6d/outputs — DucHien2809, bộ dự đoán theo mô hình
[224] https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/tree/f57558c3fa79ced8a961cba825157c573fd4c74d — Parallel-Corpus-Vie-VSL, bản f57558c
[225] https://ngonngukyhieu.org/co-the-3874 — Có thể, TP.HCM
[226] https://ngonngukyhieu.org/co-the-4299 — Cơ thể, TP.HCM
[229] https://ngonngukyhieu.org/thich-4175 — Thích, Bình Dương
[231] https://ngonngukyhieu.org/wp-content/uploads/2026/07/co-the-3874.webp — Có thể, WebP
[232] https://ngonngukyhieu.org/wp-content/uploads/2026/07/thich-4175.webp — Thích, WebP
[233] https://ioit.vast.gov.vn/data/XFinder/files/News/Nguyen%20Thi%20Bich%20Diep_Nganh%20Khoa%20hoc%20may%20tinh%20_2023_LuanAn%281%29.pdf — Luận án Nguyễn Thị Bích Điệp, tr. 43–44, 93–95
[234] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/DOCKER.md — sign-translate, DOCKER.md
[235] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/docker-compose.yml — sign-translate, docker-compose.yml
[236] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/bin/Debug/db.accdb — sign-translate, VSL-DIC/bin/Debug/db.accdb
[237] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/TachNode.cs — sign-translate, VSL-DIC/TachNode.cs
[238] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/Form1.cs — sign-translate, VSL-DIC/Form1.cs
[239] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/t%E1%BB%AB%20%C4%91i%E1%BB%83n%20ng%C3%B4n%20ng%E1%BB%AF%20k%C3%AD%20hi%E1%BB%87u%207000%20t%E1%BB%AB.xlsx — sign-translate, VSL-DIC/từ điển ngôn ngữ kí hiệu 7000 từ.xlsx
[240] https://raw.githubusercontent.com/hieuwwww/sign-translate/209dadff50a640eb172d14347b9bda6a38a7ec1e/VSL-DIC/AccessDB.cs — sign-translate, VSL-DIC/AccessDB.cs
[241] https://github.com/hieuwwww/sign-translate/tree/209dadff50a640eb172d14347b9bda6a38a7ec1e — sign-translate, commit 209dadf
[245] https://ngonngukyhieu.org/do-3542 — Từ điển: đó, Bình Dương (2006)
[246] https://ngonngukyhieu.org/co-654 — Từ điển: cô, Hải Phòng (2006)
[247] https://ngonngukyhieu.org/dung-2611 — Từ điển: đừng, Hải Phòng (2006)
[248] https://ngonngukyhieu.org/dung-2612 — Từ điển: đừng, Bình Dương (2006)
[249] https://ngonngukyhieu.org/nhieu-4096 — Từ điển: nhiều, Bình Dương (2006)
[250] https://ngonngukyhieu.org/xin-3021 — Từ điển: xin, Cần Thơ (2006)
[251] https://ngonngukyhieu.org/xin-3022 — Từ điển: xin, Bình Dương (2006)
[252] https://ngonngukyhieu.org/nua-4110 — Từ điển: nữa, Bình Dương (2006)
[253] https://ngonngukyhieu.org/bay-gio-881 — Từ điển: bây giờ, Hà Nội (2006)
[254] https://ngonngukyhieu.org/gap-2639 — Từ điển: gặp, Hà Nội (2006)
[255] https://ngonngukyhieu.org/gap-2640 — Từ điển: gặp, Bình Dương (2006)
[256] https://ngonngukyhieu.org/gap-4271 — Từ điển: gặp, Thành Phố Hồ Chí Minh (2014)
[257] https://ngonngukyhieu.org/chac-chan-3860 — Từ điển: chắc chắn, Hà Nội (2006)
[258] https://ngonngukyhieu.org/chac-chan-4309 — Từ điển: chắc chắn, Thành Phố Hồ Chí Minh (2014)
[259] https://ngonngukyhieu.org/minh-1755 — Từ điển: mình, Bình Dương (2006)
[275] https://vtv.vn/trong-nuoc/giup-nguoi-khiem-thinh-theo-doi-cac-ban-tin-thoi-su-cua-vtv-2020031919303325.htm — Ban Thời sự VTV, 19/03/2020 – Hai chương trình có phiên dịch ký hiệu
[277] https://acdc.vn/vi/them-mot-kenh-thong-tin-chinh-thong-co-phien-dich-ngon-ngu-ky-hieu.html — ACDC, 30/03/2020 – Phiên dịch trong Việt Nam hôm nay
[281] https://vtv.vn/truyen-hinh-truc-tuyen/vtv1/viet-nam-hom-nay.htm — VTV1 – Việt Nam hôm nay, danh mục xem lại
[287] https://huggingface.co/api/datasets/kha2612/ViSL-News — Hugging Face – ViSL-News, phiên bản và danh sách tệp
[294] https://huggingface.co/datasets/kha2612/ViSL-News/resolve/97fcb3c1dc51c357fbb3fd08855d8ccecfbdfabd/test/test_info.csv — ViSL-News – test_info.csv tại 97fcb3c
[295] https://huggingface.co/datasets/kha2612/ViSL-News/resolve/97fcb3c1dc51c357fbb3fd08855d8ccecfbdfabd/train/train_info.csv — ViSL-News – train_info.csv tại 97fcb3c
[296] https://huggingface.co/datasets/kha2612/ViSL-News/resolve/97fcb3c1dc51c357fbb3fd08855d8ccecfbdfabd/val/val_info.csv — ViSL-News – val_info.csv tại 97fcb3c
[297] https://huggingface.co/datasets/kha2612/ViSL-News — ViSL-News – bộ dữ liệu câu từ HTV Tin Tức
[298] https://huggingface.co/datasets/kha2612/ViSL-News/raw/97fcb3c1dc51c357fbb3fd08855d8ccecfbdfabd/README.md — ViSL-News – mô tả ViSL-Tool, thẩm định và điều kiện nghiên cứu tại 97fcb3c
[309] https://arxiv.org/abs/2010.04002 — Momeni và cộng sự, ACCV 2020 – Watch, read and lookup
[310] https://www.robots.ox.ac.uk/~vgg/research/bslalign — Bull và cộng sự, ICCV 2021 – Aligning Subtitles in Sign Language Videos
[313] https://vtv.vn/video/viet-nam-hom-nay-08-6-2025-736845.htm — VTV – Việt Nam hôm nay, 08/06/2025
[315] https://cdn-images.vtv.vn/zoom/748_465/66349b6076cb4dee98746cf1/2025/06/08/thumb/0806-vn-hom-nay-96743006505228966417703.mp4/thumb3.jpg — VTV – ảnh đại diện số 08/06/2025
[333] https://arxiv.org/pdf/2105.02877 — Bull và cộng sự, ICCV 2021 – căn phụ đề với ký hiệu trên truyền hình, tr. 2
[335] https://acdc.vn/img_data/images/hoat-dong/%5B2020%5D_tin_hoat_dong/%5B300320%5D_kenh_thong_tin_chinh_thong_cho_deaf/1041x646-5e9d75e242e79.jpg — ACDC – ảnh chương trình Việt Nam hôm nay năm 2020
[337] https://vtv.vn/truyen-hinh/ban-tin-thoi-su-khiem-thinh-phat-tren-vtvgo-tu-1-4-20250331150728718.htm — VTV, 01/04/2025 – Bản tin Thời sự khiếm thính chuyển sang VTVgo
[351] https://cdn-images.vtv.vn/fb_thumb_bn/66349b6076cb4dee98746cf1/2025/03/31/vtv2-00366814196348672758990-74336807714091141302104.jpg — VTV – ảnh bài giới thiệu Thời sự khiếm thính, 01/04/2025
[353] https://vtvgo.vn/privacy — VTVgo – Điều khoản sử dụng
[371] https://vtvgo.vn/watch/59Fj — VTVgo – Bản tin Thời sự 19h ngày 22/12/2026
