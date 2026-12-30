# Nhận dạng VSL từ webcam và video: cách kiểm chứng

Trong lần chạy Chromium ngày 30/12/2026, hệ thống gợi ý **“Bạn ấy yêu tôi.”** từ một video do một người ký trọn câu. Từ điển QIPEDC ghi `D0140` là “bạn ấy yêu tôi”, loại `Câu`.[6][9][11] Bản che chữ cũng cho cùng kết quả. Đây là minh chứng trong một tập câu giới hạn. Video đã được quan sát khi hiệu chỉnh ngưỡng, dù không dùng làm mẫu tham chiếu. Chưa có đánh giá mù trên người ký mới.

## Tự thử trong trình duyệt

1. Chuẩn bị [ứng dụng và kho cục bộ](../../DOCKER.md#nhận-một-từ-hoặc-cả-câu-từ-camera-và-video). Lần thử dùng ViSign-v1, chỉ mục `motion.npz` v5 và các cặp QIPEDC đã kiểm nhận. Cần các mẫu `D0138`, `D0139`, `D0141`, `D0142`, `W04056B` cho đầy đủ phép thử hướng. Sau khi cập nhật kho, chạy `prepare-motion` rồi khởi động lại API.
2. Tải [video gốc D0140](https://qipedc.moet.gov.vn/videos/D0140.mp4) về máy. Có thể đổi tên thành `doan-ky.mp4`. Bản đã thử dài 4,738 giây, H.264, 1280 × 720, 142 khung hình, 761.785 byte.[9]
3. Mở [trang dịch](http://127.0.0.1:8080/sign/translate/) → **Đổi chiều → Cả câu → Mở video**. Chọn tệp, đợi thanh tiến độ hoàn tất. Đối chiếu câu, cách nhận và mã tham chiếu. Bấm phát để xem lại, **Đóng video** để thử lượt khác.
4. Với webcam, chọn **Bật camera → Bắt đầu ký → Kết thúc**. Giữ hai vai và hai tay trong khung hình. Chọn **Một từ** khi chỉ ký một từ. Chỉ hình xem trước webcam được phản chiếu.

Mỗi lượt có một người ký, một từ (0,3–8 giây) hoặc một câu (0,5–16 giây). Mỗi tệp tối đa 100 MiB. Đã thử WebM (VP8), MP4 và MOV (H.264) trên Chromium. Các tệp khác cần trình duyệt giải mã được hình và xác định được thời lượng.

Trình duyệt lấy khoảng 15 khung/giây, dùng MediaPipe Holistic và bổ sung Hands khi mất tay gần mặt.[1][7] API cục bộ chỉ nhận `times` và `frames` gồm 2 vai và 21 điểm mỗi bàn tay dưới dạng `[x, y, độ tin cậy]`. Không truyền ảnh, âm thanh, tên tệp, mã băm hay điểm mặt. Tệp nhập để dịch không được thêm vào kho mẫu.

## Đối chứng WebM và hai nghĩa của “má”

Ở chế độ **Một từ**, `W02144` là **má** (bộ phận mặt); `W02110` có tên gốc “má (giống: mẹ)” và được hiển thị là **mẹ**.[11][13][14] Trong video thứ nhất, người ký xoay đầu để lộ má và dịch tay lên xuống trên má. Trong video thứ hai, người ký giữ tay tương đối ổn định bên mặt. Đây là hai bản quay đối chiếu, chưa phải quy tắc cho mọi người ký.

Trong WebM dài gần 5 giây, người ký nghỉ đến khoảng 1,33 giây, nâng tay phải rồi đưa sát má hai lần (khoảng 2,0–2,2 và 2,6–2,9 giây), hạ tay xong khoảng 3,33 giây. Đầu thẳng hơn trong `W02144`. Ở nửa giữa động tác, đầu ngón trỏ dịch ngang nhiều hơn dọc, ngược với mẫu `W02144`. API không có độ sâu hoặc điểm mặt để xác nhận tiếp xúc.

Lượt đo đầu thấy hai vai ở 75/75 khung, đủ điểm tay phải ở 24 khung. Khoảng cách cũ của “gương” là 0,290, “má” là 0,297, “mẹ” là 0,303. **Điểm nhỏ hơn nghĩa là gần mẫu hơn, không phải xác suất.** Riêng 16 pha giữa thì “má” đứng đầu. Các phần nâng và hạ tay đủ làm đổi thứ tự; cắt cố định theo số giây không giải quyết được khác biệt tốc độ giữa các lượt ký.

Để tách ảnh hưởng của bước tìm tay, trích điểm tám lần từ cùng WebM rồi chạy cả ba cách trên **cùng tám bộ điểm**. Dùng bản `cb5d04e` với đặc trưng v3 được dựng từ cùng kho pose làm mốc.

| Cách so | “má” đứng đầu | Các nhãn khác đứng đầu |
|---|---:|---|
| Bản cũ | 2/8 | gương 5, củ nghệ 1 |
| Lọc nghỉ và lấy mẫu v5, giữ cách xếp hạng cũ | 2/8 | mẹ 4, gương 2 |
| Lọc nghỉ và xếp hạng lại trong các mẫu đạt ngưỡng | 8/8 | — |

Tổng số hộp SignWriting của tám lượt giảm từ 78 xuống 66. Đây là các mốc chuyển động, không phải số từ. [Bộ lọc](vsl-events.md#từ-một-bản-quay-tới-hai-cách-biểu-diễn) giữ thời gian gốc và có thể giữ cả phần đưa tay lên hoặc xuống khi có bằng chứng chuyển động. Cùng tám bộ điểm khi gửi ở chế độ **Cả câu** đều trả HTTP 200, có bản nháp nhưng không có gợi ý câu. Để thử một ký hiệu, chọn **Một từ**.

**Vì sao mở lại cùng tệp từng cho kết quả khác nhau?** Với chỉ mục v5 nhưng chưa sửa bước trích điểm, “má” đứng đầu 3/8 lần mở mới, thứ hai 3 lần và thứ ba 2 lần. Khi so sáu lượt xen kẽ trên Chromium, 75 ảnh giải mã và thời gian lấy ảnh đều giống nhau. Tuy nhiên, hàm `Holistic.send` trong phiên bản đang dùng bỏ qua thời gian truyền vào. Bộ làm mượt dùng thời gian máy xử lý ảnh, cho ba bộ điểm khác nhau trong ba lượt. Truyền thời gian của khung hình theo mili giây vào bộ xử lý bên trong Holistic cho cùng một bộ điểm trong ba lượt còn lại. Khi nâng thư viện cần kiểm lại cách truyền thời gian này.

**Kiểm lại sau sửa:** mở nguyên WebM tám lần mới trong Chromium, mỗi lần tạo lại bộ trích điểm. Cả tám lần trả HTTP 200, cùng 75 khung, 24 khung thấy tay phải, cùng bộ điểm và cùng thứ tự **má → mẹ → củ nghệ**. Mười mốc SignWriting trải từ 1,688 đến 3,211 giây, không có mốc trong hai khoảng nghỉ đầu và cuối. Không tái hiện kết quả rỗng hoặc “bố” đứng đầu trong chế độ **Một từ** với tệp này.

Các video đối chứng “má” và “mẹ” đều cho đúng nhãn đầu.[13][14]
Hai mẫu “bố” và “gương” cũng vậy.[15][16]
Tám lần mở lại chỉ kiểm tra độ ổn định trên một lượt ký đã dùng khi hiệu chỉnh, không đo độ chính xác với người ký mới.

## Video ký liền và đối chứng

| Đầu vào | Khung gửi | Kết quả quan sát | Mẫu so sánh |
|---|---:|---|---|
| D0140 đổi tên [9] | 72 | Bạn ấy yêu tôi. | D0142 + D0138 |
| D0140 che chữ, bỏ âm thanh và siêu dữ liệu nguồn | 72 | Bạn ấy yêu tôi. | D0142 + D0138 |
| D0142 [10] | 39 | Bạn ấy yêu bạn. | D0142 |
| D0138 [12] | 57 | Bạn yêu tôi. | D0138 |
| W02110, chế độ câu | 55 | Không gợi ý câu | — |
| W02110, chế độ từ | 55 | “mẹ” đứng đầu | W02110 |

**Tách mẫu thử.** `tests/check_sentence.py` kiểm tra trực tiếp rằng cả danh sách vai và chỉ mục từ đều không chứa D0140. Việc tra cứu xuôi vẫn có thể có mục này. Băm chỉ phục vụ kiểm tra nguồn trong bộ thử. Trình duyệt thử lại với vùng chữ góc trên bên phải bị phủ đen (`drawbox=x=iw*0.62:y=0:w=iw*0.38:h=ih*0.19:color=black:t=fill`), bỏ âm thanh và metadata đầu vào. Webcam giả lập phát lại D0140 ở 0,65× cũng cho “Bạn ấy yêu tôi.”; đây là cùng người ký và cùng bản quay.

**Hướng chuyển động.** Với nhóm mẫu “yêu”, hệ thống so độ co của các ngón và các cửa sổ 5 pha ở hai đầu chuyển động. Đầu khớp với “bạn ấy” của D0142; cuối khớp với “tôi” của D0138.[10][12] Năm mẫu cho phép kết hợp sáu cặp vai khác nhau. D0142 và D0138 là đối chứng nằm trong kho. Chưa suy rộng sang mọi động từ hoặc khẳng định D0140 thuộc vùng Thái Nguyên: nguồn không ghi vùng cho các mã D này.

**Kiểm tra đoạn giữa.** Khi nhận cả câu, nếu hai khung liên tiếp cách nhau quá 0,5 giây hoặc quá nửa thời lượng ghi, API yêu cầu ký lại. Khoảng nghỉ có ghi hình, chẳng hạn khi người ký hạ tay giữa hai từ, vẫn cho phép so chuỗi ViSign. Với nhóm “yêu”, hệ thống còn đo quãng đường cổ tay phải đi thêm so với đường thẳng nối hai đầu, bỏ phần nâng và hạ tay. Nếu phần đi thêm vượt cả hai mẫu đối chiếu hơn nửa bề rộng vai, hệ thống bỏ gợi ý theo hướng. Đây là các ngưỡng thử nghiệm. Các ca mất khung, tay đi vòng và nghỉ giữa hai từ có trong `tests/test_sentence.py`.

**Dấu kiểm nguồn (SHA-256)**

```text
df165e3ec644311721665c3bda084f8463465ee6598fa38b9f80ac25bb23cf5d  D0140.mp4
f3aec1b8629c3598239f901f1af05e57b72d15ea508c61c900b17c4745fa8b79  D0142.mp4
3c235425f50372f9dd3224a07fff447e87a49617c94eb0935002b84ba325a15f  D0138.mp4
```

Để đối chiếu nhãn, dùng `POST /dictionary/getAll` với form `group=20&text=` trên máy chủ QIPEDC, tra trường `_id` trong `data`, đọc `word` và `tl`.[11] Kho QIPEDC này được dùng cho thử nghiệm cục bộ. Không đưa video nguồn hoặc bản quay màn hình vào Git.

## Chuỗi nhiều ký hiệu

Các mẫu rời ViSign-v1 được ghép theo nhãn của ngữ liệu.[3][4][5] Khi xử lý một lượt ký chưa cắt từ, hệ thống căn theo hai vai, lọc thời gian nghỉ và thử ranh giới giữa các ký hiệu. Mỗi từ phải khớp cả đầu và cuối, được phép nhanh hoặc chậm hơn ở giữa. Hệ thống tìm chuỗi phủ đủ phần chuyển động quan sát được, không lấy riêng đoạn khớp nhất. Khi hai chuỗi khác nhau gần ngang điểm, API trả danh sách rỗng. Nhiều câu tiếng Việt của **cùng** chuỗi được giữ để người dùng chọn.

- **Phát lại pose:** 91 mẫu ViSign đủ pha hoạt động tạo 122 chuỗi phân biệt trong kho. Ghép các pose gốc, lấy một trong hai khung và chạy lại: 122/122 khớp chuỗi và các cách đọc. Đây là kiểm tra tính nhất quán trên chính mẫu nguồn, không đo khả năng nhận người mới.
- **Đối chứng âm:** cả hai bộ so khớp câu đều không nhận 2.692 vector một từ trong chỉ mục thành câu. Cũng không có clip rời ViSign nào trả về câu khi kiểm tra pose ở ba mức lấy mẫu. Khi không đủ dữ liệu tay, ứng dụng yêu cầu ký lại.
- **MP4 ghép thử:** nối ba clip chính diện của `S010` bằng FFmpeg rồi trích lại điểm trong Chromium. Dòng 201 cho “Tôi đọc được.”; 279 cho “Tôi đang ở nhà.”; 699 cho “Tôi sẽ không đi.”. Dòng 281 cho cả “Tôi không biết.” và “Tôi không biết à?” vì chung `TÔI → BIẾT → KHÔNG`. Dòng 122 (“Tôi đi học.”) không có gợi ý. Nén lại hoặc mất dấu tay có thể làm thay đổi kết quả. Những tệp này không phải video ký liền từ Internet.

**Giới hạn ngôn ngữ.** Các quy tắc chuyển thứ tự theo luận án được dùng ở chiều văn bản sang ký hiệu.[2] Không thể chỉ đảo các quy tắc này để khôi phục thông tin đã lược đi, chẳng hạn dấu hiệu câu hỏi. Để mở rộng sang lời ký tự nhiên, dự án dự kiến thử học căn chỉnh bằng CTC khi có dữ liệu ký liền được phép sử dụng.[8] Các kết quả trên chỉ dùng đối sánh mẫu.

## Chạy lại kiểm thử

Cần Python với phụ thuộc của dự án, `ffmpeg` có `libx264` và `libvpx`, `playwright-core` và Chromium tương ứng. Chạy từ gốc kho, sau khi dựng dịch vụ Docker và chuẩn bị dữ liệu nêu trên. Đặt `NODE_PATH` nếu Playwright không được cài cục bộ trong dự án.

```bash
.venv/bin/python -m unittest -b tests.test_events tests.test_motion tests.test_sentence
.venv/bin/python -m tests.check_sentence
node tests/local-ui.cjs
VSL_TEST_MP4=/duong/dan/doan-ky.mp4 VSL_EVIDENCE=.vsl/evidence/demo node tests/reverse.cjs
```

Không đặt `VSL_TEST_MP4` thì phép thử đọc `.vsl/qipedc/media/D0140.mp4` và kiểm cùng SHA-256. Bộ thử tạo WebM thiếu thời lượng ban đầu từ `W02144` và MOV từ `W00325`, không cần tệp cá nhân. Khi mở `W02110` ở chế độ câu rồi chế độ từ, các mốc thời gian phải trùng và mỗi điểm lệch dưới 0,1 pixel. Chạy lần lượt các bộ thử webcam để tránh mất khung do tranh tài nguyên. Đặt `VSL_EVIDENCE` để lưu `reverse.json`, ảnh chụp và bản ghi `.webm`. Script xác minh dữ liệu POST, mốc thời gian, từ chối tệp lỗi, đổi chế độ, xem lại, hủy, đóng tệp, tắt webcam và không có yêu cầu HTTP ra ngoài máy. Xem [báo cáo toàn dự án](../vsl-slides.html).

## Sources

[1] https://chuoling.github.io/mediapipe/solutions/holistic.html — MediaPipe Holistic – ML Pipeline
[2] https://ioit.vast.gov.vn/data/XFinder/files/News/Nguyen%20Thi%20Bich%20Diep_Nganh%20Khoa%20hoc%20may%20tinh%20_2023_LuanAn%281%29.pdf — Nguyễn Thị Bích Điệp, luận án, trang 47–55
[3] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt — BichDiep · Vie10k
[4] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k.txt — BichDiep · VSL10k
[5] https://zenodo.org/records/23457803 — ViSign-v1
[6] https://qipedc.moet.gov.vn/dictionary — Từ điển QIPEDC
[7] https://chuoling.github.io/mediapipe/solutions/hands.html — MediaPipe Hands · ML Pipeline
[8] https://arxiv.org/abs/2003.13830 — Camgoz và cộng sự (2020) · Sign Language Transformers
[9] https://qipedc.moet.gov.vn/videos/D0140.mp4 — QIPEDC · D0140 · Bạn ấy yêu tôi
[10] https://qipedc.moet.gov.vn/videos/D0142.mp4 — QIPEDC · D0142 · Bạn ấy yêu bạn
[11] https://qipedc.moet.gov.vn/dictionary/getAll — QIPEDC · Danh mục nhãn và loại mục từ (POST)
[12] https://qipedc.moet.gov.vn/videos/D0138.mp4 — QIPEDC · D0138 · Bạn yêu tôi
[13] https://qipedc.moet.gov.vn/videos/W02144.mp4 — QIPEDC · W02144 · Má (phần mặt)
[14] https://qipedc.moet.gov.vn/videos/W02110.mp4 — QIPEDC · W02110 · Má (giống: mẹ)
[15] https://qipedc.moet.gov.vn/videos/W00325.mp4 — QIPEDC · W00325 · Bố
[16] https://qipedc.moet.gov.vn/videos/W01523.mp4 — QIPEDC · W01523 · Gương
