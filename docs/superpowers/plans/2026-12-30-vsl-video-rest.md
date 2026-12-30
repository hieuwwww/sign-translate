# Video và khoảng nghỉ — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Đọc video cục bộ nhiều định dạng và nhận dạng phần có ký thay vì tay nghỉ.

**Architecture:** CameraComponent dùng bộ giải mã trình duyệt trước worker hiện có. Hai nhánh phiên âm và căn thời gian dùng mặt nạ hoạt động chung. So thêm độ mở ngang của bàn tay trong các ứng viên từ đã vượt ngưỡng.

**Tech Stack:** Angular, Chromium, Playwright, MediaPipe, Python/NumPy, Docker Compose.

**Spec:** [Video và khoảng nghỉ](../specs/2026-12-30-vsl-video-rest.md)

## Global Constraints

- 100 MiB, 0,3–8 / 0,5–16 giây, khoảng 15 Hz. Chỉ gửi `frames` (44 điểm) và `times` tới API cục bộ.
- Cùng thao tác cho mọi nhãn. Không ghi bản quay cá nhân hoặc điểm trích vào Git. Phân tích tác động trước sửa và `detect_changes` trước commit cục bộ.

## Review Focus

- WebM do thiết bị ghi thiếu thời lượng ban đầu: đọc nếu xác định được thời lượng, báo lỗi nếu không.
- Tệp chỉ có tiếng, lỗi hoặc quá dài: không gửi truy vấn, thu hồi URL.
- Tay thấp ở biên, tay thứ hai không ký và mất dấu giữa câu: không có mũi tên bắc qua đoạn nghỉ.
- Giữ tay cao, cử động ngón nhỏ hoặc nút quay đã bấm muộn: không cắt theo đồng hồ.
- Đổi thứ tự từ không làm ứng viên bị từ chối trước đó lọt qua, không biến từ lẻ thành câu.

### Task 1: Đọc tệp

**Files:** `tests/reverse.cjs`, `local-ui/src/camera.{ts,html}`. **Interface:** `openFile(file: File)` → `readFrames(video, signal)`.

- [x] Đưa WebM VP8 thật qua picker; kiểm `assert.equal(requests.length, count + 1)`, mốc đều, hủy, lỗi, giới hạn và `assert.equal(window.urls.size, 0)` qua Playwright.
- [x] Chạy `node tests/reverse.cjs` trên bản cũ, chờ lỗi picker.
- [x] Mở video bằng object URL, kiểm dữ liệu thực, xử lý thời lượng WebM và cập nhật nhãn/hướng dẫn tiếng Việt.
- [x] Dựng frontend và chạy lại E2E; kiểm cả chiều xuôi.

### Task 2: Phát hiện nghỉ

**Files:** `tests/test_events.py`, `tests/test_motion.py`, `vsl/events.py`, `vsl/motion.py`. **Interface:** `events.active_hands(vector, times) -> np.ndarray` (mặt nạ thời gian × hai tay), `draft` và `resample` nhận cùng định dạng như cũ.

- [x] Thêm tình huống đệm nghỉ, nhiễu một khung, tay đứng yên, mất dấu, thời gian gốc: `self.assertEqual(draft['times'], [times[10], times[20]])` cho hai đoạn giữ tay cách nhau bởi mất dấu; so vector trước và sau khi thêm đệm.
- [x] Chạy `.venv/bin/python -m unittest tests.test_events tests.test_motion` để thấy biên giả.
- [x] Cài mặt nạ từng tay, dùng trước `split` và tái lấy mẫu; nâng phiên bản chỉ mục khi đổi vector.
- [x] Chạy lại kiểm thử, `prepare-motion`, kiểm ID và so thay đổi trên cả kho.

### Task 3: Xếp hạng và xác minh

**Files:** `vsl/motion.py`, `tests/test_motion.py`, `README.md`, `DOCKER.md`, `docs/research/vsl-{events,reverse}.md`, `docs/vsl-slides.html`. **Interface:** `motion.suggest(query, candidates, values, projection=None) -> list[dict]`.

- [x] Tạo hai ứng viên tổng hợp khác nhau ở phần giữa và đoạn đưa tay, kiểm `self.assertEqual(result[0]['word'], 'a')` cho tư thế đúng; thêm mẫu quá xa; chạy unittest để thấy lỗi.
- [x] Xếp hạng trong tập vượt chuẩn gốc (0,42 và 5 quan sát chung), không đổi hợp đồng API. Đo lại trên WebM và bốn mẫu đối chứng.
- [x] Chạy `.venv/bin/python -m unittest discover -b`, `.venv/bin/python -m tests.check_sentence`, `node tests/reverse.cjs`, `node tests/slides.cjs`; cần 122/122 chuỗi ghép, không nhận từ lẻ thành câu, WebM và MP4 hoạt động.
- [x] Cập nhật tài liệu và số đo, review độc lập toàn thay đổi, kiểm đồ thị và commit cục bộ theo phần đã kiểm.

### Sau rà soát

- [x] Tái hiện và sửa bốn trường hợp: nghỉ thấp giữa câu, mốc 200 ms đổi theo gốc đồng hồ, nội suy qua mất tay và chuyển động riêng một ngón. Kiểm lại [chỉ mục v5 và bản nháp](../../research/vsl-events.md) trên kho đã có.
- [x] Kiểm [độ ổn định khi mở lại cùng video](../../research/vsl-reverse.md#đối-chứng-webm-và-hai-nghĩa-của-má) bằng thời gian nguồn, thêm kiểm thử cho `local-ui/src/assets/holistic/worker.js` bằng `node --test tests/hand-recovery.cjs` và bằng Chromium trong `tests/reverse.cjs`.
