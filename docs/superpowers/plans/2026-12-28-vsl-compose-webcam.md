# B5 QIPEDC, ghép câu và webcam Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tạo pose cho từng mã được phép, phát câu mới đủ từ, đảo chiều để tra một động tác thật.

**Architecture:** Danh mục B3 ghim mã, CLI công bố từng cặp riêng, FastAPI chỉ đọc tại thời điểm nạp. API mở rộng cho `local-ui` ưu tiên mẫu có sẵn trước khi phân cụm; MediaPipe chạy trên máy người dùng, API so quỹ đạo với mục từ.

**Tech Stack:** Python 3.11, MediaPipe, pose-format 0.15.0, NumPy, FFmpeg, Angular, Docker Compose, Chromium.

**Spec:** [Thiết kế đã duyệt](../specs/2026-12-28-vsl-compose-webcam-design.md) (`eef2891`)

## Global Constraints

- 534 mã B + 2.759 mã không hậu tố = 3.293 mã cho 3.275 mục từ. Dữ liệu chỉ ở `.vsl/` ngoài Git/image. Không ghi đè `pairs/`.
- Tương thích B2–B4, 4202 trả `409`, ưu tiên đúng phiên bản. Không tự thay ký hiệu bị lỗi; nhãn nguồn và “Không ghi vùng” rõ ràng. Pose trước, Video nền đúng cặp, nghỉ 500 ms.
- Chỉ gửi điểm cần thiết đến API cục bộ sau khi kết thúc, không âm thanh/hình ảnh. Tối đa ba gợi ý, không tự dịch câu liên tục. Bàn phím, 320 px, giảm chuyển động. Chỉ commit cục bộ.

## Review Focus

1. Dừng giữa lô và sửa một tệp: không nhận nhầm phiên bản hay làm lại cả lô (T1).
2. Cụm dài làm cụt phần sau hoặc thiếu phủ định: giữ đủ câu, không âm thầm bỏ chữ (T2).
3. Hai mã cùng chữ và khác vùng: chọn một khi ghép, tra lại đúng video khi đổi mã (T2/T3).
4. Một tay vắng hoặc không có chuyển động: không so điểm trống như dữ liệu thật (T4).
5. Đổi chiều giữa lúc hỏi quyền hoặc chờ kết quả: tắt track đến muộn, không thay kết quả hiện tại (T5).

---

### Task 1: Nhập từng mã và chạy lô thật

**Files:** tạo `vsl/qmedia.py`, sửa `vsl/__main__.py`, kiểm `tests/test_qmedia.py`.

**Interfaces:** `qipedc.load(root)` → `prepare(root: Path, rights_ref: str, codes: list[str], *, refresh: bool, jobs: int) -> dict`, `load(root: Path, entries: dict) -> dict[str, dict]`. Tệp `qipedc/media/{id}.{mp4,pose,json}`. Metadata gồm ID, dấu vết nguồn, phiên bản trích, digest, `frames`, `fps`, `coverage`.

- [ ] Viết `test_resume`, `test_rights`, `test_quality` với MP4 tạm: `assertEqual(retry['reused'], 1)`, mã lạ/thiếu quyền không tải, hỏng tệp trích lại, mặt trống không được đưa lên.
- [ ] `.venv/bin/python -m unittest tests.test_qmedia` → thiếu mô-đun.
- [ ] Thêm `prepare-qipedc-poses --rights-ref ... [--code ...] [--refresh] [--jobs N]`, ghim mã, khóa lô, tiến độ stderr, giới hạn tải/ổ đĩa, ghi JSON sau khi kiểm video và pose; tái dùng theo digest. Tách worker theo clip.
- [ ] Chạy lại kiểm trên → xanh. Đo lô D0151B, W00432, W03990, W01122B, W01122 rồi chạy lô đầy đủ có log.
- [ ] Commit `feat: prepare resumable QIPEDC video and pose pairs`.

### Task 2: API cặp từ điển và ghép câu có nguồn

**Files:** tạo `vsl/compose.py`, sửa `vsl/api.py`, `vsl/pose.py`, kiểm `tests/test_compose.py`.

**Interfaces:** `resolve(text: str, entries: dict, media: dict, index: dict) -> dict` trả `parts`, `missing`, `rule`. `POST /api/translate` thêm `X-VSL-Playback: compose`, chọn mã bằng `X-VSL-Entry`, `/api/dictionary` chỉ thêm `paired` khi dùng header mới. `kind` mới `dictionary`, `composed`; `GET /api/videos/...` theo B4.

- [ ] `test_negation`, `test_segmentation`, `test_variants`, `test_missing`, `test_api`: `assertEqual(labels,['TÔI','UỐNG','KHÔNG'])`, ngoặc hỏi không đảo, `tôi không bơi` không đảo, cụm dài bế tắc có cách tách đủ, không bỏ từ lặp, `tác động` lấy một mã, `4202` không mở đường ghép. Kiểm tệp hỗn hợp nhịp khác nhau, giới hạn và Range.
- [ ] `.venv/bin/python -m unittest tests.test_compose` → thiếu `compose`.
- [ ] Cài `resolve` bằng quy hoạch động, xếp hạng nguồn và danh sách động từ đối chiếu; giữ lỗi riêng. `pose.compose(items: list[Pose]) -> tuple[bytes,int,float]` căn theo vai, đồng bộ nhịp, giữ thời đoạn có động tác. Dùng `Clip.respond`, không gán video cho câu ghép.
- [ ] Chạy lại kiểm trên và `tests.test_paired_api` → xanh. Kiểm `docker compose build vsl` và `docker compose up -d --wait api`.
- [ ] Commit `feat: resolve dictionary pairs and compose complete new sentences`.

### Task 3: Mở cặp và ghép câu trên Angular

**Files:** sửa `local-ui/src/main.ts`, `local-ui/src/translate.html`, `local-ui/src/translate.scss`, `tests/local-ui.cjs`.

**Interfaces:** dùng API T2, `translate(entry?: DictionaryEntry): Promise<void>`, metadata có `entry`, `parts`, `rule` nếu áp dụng.

- [ ] Thêm `testComposition`: `assert.equal(await pose.count(),1)` với câu mới, `ông bà` tải đúng cặp, đổi hai mã khác nhau, từ thiếu hiện nguyên văn. Giữ kiểm B3 bằng danh mục không có cặp.
- [ ] `node tests/local-ui.cjs` với NODE_PATH của playwright-core → thiếu kết quả mới.
- [ ] Gọi chế độ compose, nhãn nguồn và chuyển biến thể, tải lại khi đổi mã, giữ đường xem video độc lập nếu chưa nhập. Không để biểu mẫu truyền sự kiện submit thành mã từ.
- [ ] `docker compose up -d --build --wait frontend`, chạy lại Chromium → xanh.
- [ ] Commit `feat: play dictionary variants and label sentence previews`.

### Task 4: Tìm từ theo chuyển động

**Files:** tạo `vsl/motion.py`, sửa `vsl/api.py`, `vsl/__main__.py`, kiểm `tests/test_motion.py`.

**Interfaces:** `features(frames: np.ndarray, times: np.ndarray) -> np.ndarray` cho hai vai + 21 điểm mỗi tay, `x,y,confidence` ở cùng đơn vị; chỉ mục nhẹ `.vsl/motion.npz` gắn digest. `POST /api/suggest` nhận `frames`, `times`, trả `suggestions` chứa nhãn, mã nguồn, vùng và bản để đối chiếu.

- [ ] `test_invariance`, `test_missing_hands`, `test_suggestions`: `assertLessEqual(len(suggestions),3)` khác nhãn, gần nhất ổn định khi dời/tăng tỷ lệ, đổi tốc độ, một tay; không gợi ý khi đứng yên hay quá xa, loại tệp cũ và câu dài.
- [ ] `.venv/bin/python -m unittest tests.test_motion` → chưa có API.
- [ ] Tạo `prepare-motion`, rút gọn chuỗi theo thời gian, đặc trưng tương đối theo vai và hình tay, kiểm khoảng cách và mặt nạ. Chỉ đọc kho hợp lệ. Giới hạn số khung/thời gian và không lưu yêu cầu.
- [ ] Chạy lại kiểm trên, lập chỉ mục thật và đánh giá tìm lại mẫu → xanh, báo riêng giới hạn kiểm nhận.
- [ ] Commit `feat: suggest words from short pose trajectories`.

### Task 5: Đảo chiều, webcam, kiểm nhận và hướng dẫn

**Files:** tạo `local-ui/src/camera.ts`, `local-ui/src/camera.html`; sửa `local-ui/angular.json`, `local-ui/src/{main.ts,translate.html,translate.scss}`, `tests/local-ui.cjs`, `DOCKER.md`, `README.md`.

**Interfaces:** `CameraComponent` tạo theo chiều đã chọn, `ngOnDestroy` đóng mọi tài nguyên; `getUserMedia({video:true,audio:false})`, MediaPipe từ cùng origin, T4 `/api/suggest` sau khi đánh dấu kết thúc.

- [ ] `testCamera`: `assert.equal(track.readyState,'ended')` cả khi quyền đến muộn; luồng thật từ video thử có pose, không gửi ảnh, chọn/xem mẫu, bỏ qua, tắt, từ chối, 320 px.
- [ ] Chromium trên phiên bản T3 → chưa có nút đổi chiều.
- [ ] Thêm nút, trạng thái camera, mô hình theo yêu cầu, xem pose và thu tạm một đoạn, kết quả và hủy phiên. Ghi lệnh nhập, cập nhật chỉ mục, thử webcam và giới hạn vào tài liệu.
- [ ] Dựng lại Compose, chạy `docker compose config --quiet`, `.venv/bin/python -m unittest discover`, `.venv/bin/python -m tests.check_coverage`, `node tests/local-ui.cjs`, `git diff --check 89ac1cf` → xanh. Đo trên nguồn thật, ghi số hoàn tất/lỗi/chờ riêng.
- [ ] Commit `feat: reverse translation for local webcam word lookup` và rà soát toàn nhánh.
