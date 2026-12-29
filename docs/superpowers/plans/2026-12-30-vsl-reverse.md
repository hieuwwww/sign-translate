# Dịch ngược theo câu và báo cáo dự án — Implementation Plan

**Goal:** Nhận MP4 hoặc webcam cho một từ và một câu, kiểm chứng với video VSL trọn câu từ Internet, trình bày tổng thể hệ thống.

**Spec:** Yêu cầu ngày 30/12 của người dùng. Một tệp chứa một lượt ký. Giữ quyền chọn camera, luồng một từ, dữ liệu cục bộ và báo cáo HTML ngoại tuyến. Chỉ gọi kết quả là gợi ý thử nghiệm trong miền mẫu; công bố cách đối chiếu và giới hạn.

**Architecture:** Angular lấy mẫu video theo mốc thời gian trong worker MediaPipe trên trình duyệt. API nhận riêng 44 điểm và thời gian. Đối sánh chuyển động trong câu theo thứ tự mẫu và các vai của động từ có hướng; tránh học thuộc MP4 thử. Đọc lại các cặp và chỉ mục đã kiểm. Dùng Playwright mở MP4 thật, đổi tên và chạy đối chứng. Trình bày luồng từ nguồn, kiểm duyệt đến hai chiều dịch và cách đánh giá.

## Global Constraints

- Làm trên `feat/vsl-grammar` từ `0fe6c21`, giữ kho kiểm nhận sẵn có. Không đưa video hay dữ liệu thô lên Git. Kiểm upstream trước sửa, detect-changes và kiểm diff trước mỗi commit cục bộ.
- Không dùng nhãn, chữ trong hình, âm thanh, tên hoặc băm của tệp nhập để suy câu. Không báo độ chính xác tổng quát từ thử nghiệm này. Tôn trọng mã bị loại, các đích mơ hồ và khả năng không có kết quả.

## Review Focus

1. Rò đáp án từ mẫu MP4 thử; trường hợp một động tác không liên quan hoặc đổi vai bị đoán chắc chắn.
2. Đoạn ký thiếu, trống, thời gian sai, thiếu dữ liệu, bị cách ly, nhiều câu cùng chuỗi, giới hạn tài nguyên.
3. Đổi chiều, hủy tệp hoặc quyền webcam đến muộn; kiểm API chỉ nhận 44 điểm và thời gian, giữ luồng một từ.
4. Số liệu, diễn giải video và phạm vi hai chiều trên slide; kiểm ngoại tuyến và khi in.

### Task 1: Bộ nhận dạng câu và API

**Files:** `vsl/sentence.py`, `vsl/api.py`, `vsl/motion.py`, `tests/test_sentence.py`.
**Interfaces:** `POST /api/sentence` nhận `{frames,times}` (tối đa 360 khung, 16 giây), trả `{suggestions}` có câu, loại đối sánh, nguồn, bằng chứng và nhãn nếu có. Giữ `/api/suggest` cho một từ.

- [ ] Viết kiểm thử HTTP và quỹ đạo tổng hợp kiểm thứ tự, trùng nghĩa, tách vai, mẫu thiếu. Chạy `.venv/bin/python -m unittest -b tests.test_sentence` thấy thiếu khả năng dịch câu.
- [ ] Tạo tham chiếu từ các mẫu hợp lệ, căn chỉnh theo thời gian và từ chối khi không đủ bằng chứng. Kiểm trên pose thật và các đối chứng.
- [ ] Kiểm đồ thị, commit và chạy `.venv/bin/python -m unittest discover -b` đạt cả luồng cũ.

### Task 2: MP4, webcam và kiểm nhận video Internet

**Files:** `local-ui/src/camera.ts`, `local-ui/src/camera.html`, `local-ui/src/translate.{html,scss}`, `tests/reverse.cjs`, `README.md`, `DOCKER.md`, `docs/research/vsl-reverse.md`.
**Interfaces:** Hai lựa chọn Một từ / Cả câu cùng dùng camera hoặc tệp .mp4. Gọi hợp đồng Task 1 theo chế độ và hiện gợi ý, cách đối chiếu, cho phép xem lại hoặc hủy.

- [ ] `node tests/reverse.cjs` thất bại vì thiếu luồng nhập. Cài chọn tệp, tiến độ, hủy, báo lỗi tiếng Việt và hiển thị kết quả. Dựng và chạy Docker.
- [ ] Kiểm video D0140 tải từ QIPEDC, đối chứng thay đổi vai, không gửi tên hay tệp; kiểm webcam hai chế độ, hủy và di động. `node tests/local-ui.cjs` đạt. Lưu kết quả, URL gốc, SHA và các bước tái lập.
- [ ] Kiểm đồ thị, commit và chạy `node tests/reverse.cjs` đạt bằng Chromium thật với Docker.

### Task 3: Báo cáo toàn dự án

**Files:** `docs/vsl-slides.html`, `tests/slides.cjs`.
**Interfaces:** Kết quả Task 1–2 và các mốc dự án trước → slide độc lập, ghi chú, liên kết, bản in.

- [ ] Chạy `node tests/slides.cjs` tái hiện thiếu phạm vi dự án, bổ sung mục tiêu, dữ liệu, kiến trúc, hai chiều, demo, kiểm thử, giới hạn và lộ trình.
- [ ] Kiểm nguồn, 6 khung nhìn, điều hướng, bản in, ngoại tuyến. Kiểm đồ thị, commit và chạy `node tests/slides.cjs` đạt.
- [ ] Rà soát độc lập, xác minh các sửa đổi và lưu bằng chứng cục bộ, bàn giao.
