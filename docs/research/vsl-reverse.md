# Nhận dạng VSL từ webcam và MP4: cách kiểm chứng

Trong lần chạy Chromium ngày 30/12/2026, hệ thống gợi ý **“Bạn ấy yêu tôi.”** từ một video do một người ký trọn câu. Từ điển QIPEDC ghi `D0140` là “bạn ấy yêu tôi”, loại `Câu`.[6][9][11] Bản che chữ cũng cho cùng kết quả. Đây là minh chứng trong một tập câu giới hạn. Video đã được quan sát khi hiệu chỉnh ngưỡng, dù không dùng làm mẫu tham chiếu. Chưa có đánh giá mù trên người ký mới.

## Tự thử trong trình duyệt

1. Chuẩn bị [ứng dụng và kho cục bộ](../../DOCKER.md#nhận-một-từ-hoặc-cả-câu-từ-camera-và-mp4). Lần thử dùng ViSign-v1, chỉ mục `motion.npz` v3 và các cặp QIPEDC đã kiểm nhận. Cần các mẫu `D0138`, `D0139`, `D0141`, `D0142`, `W04056B` cho đầy đủ phép thử hướng. Sau khi cập nhật kho, khởi động lại API.
2. Tải [video gốc D0140](https://qipedc.moet.gov.vn/videos/D0140.mp4) về máy. Có thể đổi tên thành `doan-ky.mp4`. Bản đã thử dài 4,738 giây, H.264, 1280 × 720, 142 khung hình, 761.785 byte.[9]
3. Mở [trang dịch](http://127.0.0.1:8080/sign/translate/) → **Đổi chiều → Cả câu → Mở MP4**. Chọn tệp, đợi thanh tiến độ hoàn tất. Đối chiếu câu, cách nhận và mã tham chiếu. Bấm phát để xem lại, **Đóng video** để thử lượt khác.
4. Với webcam, chọn **Bật camera → Bắt đầu ký → Kết thúc**. Giữ hai vai và hai tay trong khung hình. Chọn **Một từ** khi chỉ ký một từ. Chỉ hình xem trước webcam được phản chiếu.

Mỗi lượt có một người ký, một từ (MP4 dài 0,3–8 giây) hoặc một câu (0,5–16 giây). Mỗi tệp tối đa 100 MiB. Trình duyệt lấy khoảng 15 khung/giây, dùng MediaPipe Holistic và bổ sung Hands khi mất tay gần mặt.[1][7] API cục bộ chỉ nhận `times` và `frames` gồm 2 vai và 21 điểm mỗi bàn tay dưới dạng `[x, y, độ tin cậy]`. Không truyền ảnh, âm thanh, tên tệp, mã băm hay điểm mặt. Tệp nhập để dịch không được thêm vào kho mẫu.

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
- **Đối chứng âm:** cả hai bộ so khớp câu đều không nhận 2.689 vector một từ trong chỉ mục thành câu. Cũng không có clip rời ViSign nào trả về câu khi kiểm tra pose ở ba mức lấy mẫu. Khi không đủ dữ liệu tay, ứng dụng yêu cầu ký lại.
- **MP4 ghép thử:** nối ba clip chính diện của `S010` bằng FFmpeg rồi trích lại điểm trong Chromium. Dòng 201 cho “Tôi đọc được.”; 279 cho “Tôi đang ở nhà.”; 699 cho “Tôi sẽ không đi.”. Dòng 281 cho cả “Tôi không biết.” và “Tôi không biết à?” vì chung `TÔI → BIẾT → KHÔNG`. Dòng 122 (“Tôi đi học.”) không có gợi ý. Nén lại hoặc mất dấu tay có thể làm thay đổi kết quả. Những tệp này không phải video ký liền từ Internet.

**Giới hạn ngôn ngữ.** Các quy tắc chuyển thứ tự theo luận án được dùng ở chiều văn bản sang ký hiệu.[2] Không thể chỉ đảo các quy tắc này để khôi phục thông tin đã lược đi, chẳng hạn dấu hiệu câu hỏi. Để mở rộng sang lời ký tự nhiên, dự án dự kiến thử học căn chỉnh bằng CTC khi có dữ liệu ký liền được phép sử dụng.[8] Các kết quả trên chỉ dùng đối sánh mẫu.

## Chạy lại kiểm thử

Cần Python với phụ thuộc của dự án, `ffmpeg` có `libx264`, `playwright-core` và Chromium tương ứng. Chạy từ gốc kho, sau khi dựng dịch vụ Docker và chuẩn bị dữ liệu nêu trên. Đặt `NODE_PATH` nếu Playwright không được cài cục bộ trong dự án.

```bash
.venv/bin/python -m unittest -b tests.test_sentence
.venv/bin/python -m tests.check_sentence
node tests/local-ui.cjs
VSL_TEST_MP4=/duong/dan/doan-ky.mp4 VSL_EVIDENCE=.vsl/evidence/demo node tests/reverse.cjs
```

Không đặt `VSL_TEST_MP4` thì phép thử đọc `.vsl/qipedc/media/D0140.mp4` và kiểm cùng SHA-256. Đặt `VSL_EVIDENCE` để lưu `reverse.json`, ảnh chụp và bản ghi `.webm`. Script xác minh dữ liệu POST, mốc thời gian, đổi chế độ, xem lại, hủy, đóng tệp, tắt webcam và không có yêu cầu HTTP ra ngoài máy. Xem [báo cáo toàn dự án](../vsl-slides.html).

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
