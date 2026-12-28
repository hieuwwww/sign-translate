# B4 Paired Playback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tự tạo cặp MP4–pose khi nhập, hiển thị Pose trước và đối chiếu Video cùng thời điểm, nghỉ 500 ms giữa hai vòng, sau đó nghiên cứu webcam → SignWriting.

**Architecture:** CLI chuẩn bị các tệp bất biến và thay một chỉ mục trên đĩa khi đủ dữ liệu. API chỉ đọc ưu tiên mẫu được duyệt, dùng cặp ViSign đã có cho một clip và giữ bản ghép B2 cho nhiều clip. Angular giữ một pose và một video cùng bản quay, tách lựa chọn QIPEDC độc lập.

**Tech Stack:** Python 3.11, FFmpeg/ffprobe, MediaPipe, pose-format, FastAPI, Angular, pose-viewer 1.2.0, Docker Compose, Chromium/Playwright.

**Spec:** [Thiết kế B4 đã duyệt](../specs/2026-12-27-vsl-paired-playback-design.md) · `6598d16`.

## Global Constraints

- `.vsl/` ngoài Git, API chỉ đọc, CLI ngoại tuyến cho MP4 một người ký. Mọi mẫu từ bên ngoài cần `permission=allowed` và `rights_ref` trước khi mở. Chỉ phục vụ mẫu mới Thái Nguyên đã duyệt đúng phiên bản và có mặt.
- Dùng nguyên đoạn của cặp, không cắt 0,8 s. Không suy ra nghĩa theo từ con, không ghép lẫn người ký. Giữ cách ly 4202, API mặc định B2, nguồn và vùng QIPEDC B3, không trích kho QIPEDC.
- Sáu tốc độ 0,25× đến 1,5×, mặc định 0,75×; nghỉ 500 ms thực cả khi xem tệp riêng. Giao diện tiếng Việt, bàn phím, giảm chuyển động, 320 px. Giữ gitlink `928d49f`; chỉ commit cục bộ.

## Review Focus

1. Đổi tệp cùng tên hoặc đổi mốc giữ nguyên ID/duyệt: quay về chờ duyệt (T1).
2. CSV có hai ID trùng, tên Unicode hoặc rút quyền: không được phục vụ bản cũ sau khi nhập (T1).
3. Tệp MP4 bị thay sau khi nạp API hoặc chỉ mục hỏng: không ghép sai nguồn, vẫn có lối dùng B2 (T2).
4. Cuối vòng đổi tốc độ rồi tạm dừng hoặc thay tệp: không có lần phát trễ (T3).
5. Chuyển nhanh khi MP4 còn tải, hoặc lỗi đến sau khi đổi mẫu: vị trí và trạng thái áp dụng đúng nguồn (T3).

---

### Task 1: Nhập theo lô và đối chiếu thời gian

**Files:** tạo `vsl/pairs.py`, `tests/test_pairs.py`; sửa `vsl/__main__.py` (arguments, run), `vsl/video.py` (kiểm mốc và chuẩn hóa MP4), `DOCKER.md`.

**Interfaces:** dùng `video.probe(path, decode=True)`, `pose.extract(source,dest)`, `pose.decode(payload)`, `lexicon.EXTRACTOR`. Xuất `pairs.prepare(root: Path, source: Path) -> dict`, `pairs.load(root: Path) -> list[dict]` (chỉ bản được phép phát), `pairs.inspect_clip(path: Path, item: Pose) -> dict` trả `frames`, `fps`, `coverage` dạng tỷ lệ `face,left,right,hands`. Thư mục `pairs/` chứa `index.json` và hai tệp theo mã kiểm tra nội dung.

- [ ] **1. RED:** tạo MP4 FFmpeg tạm và giả lập bộ trích ở ranh giới `pose.extract` bằng `tests.test_pose.sample` có độ dài phù hợp. `test_review_and_reuse`: `assert report['extracted'] == 1`, `assert pairs.load(root) == []`, duyệt bằng `review_key`, `assert again['reused'] == 1`, `assert len(pairs.load(root)) == 1`; đổi tệp, mốc hoặc chữ thì `assert pairs.load(root) == []`. `test_rights_and_snapshot`: `extract.assert_not_called()` khi chưa có quyền, trùng ID hoặc thoát thư mục; bỏ dòng/xóa quyền loại cặp cũ, bảng sai cấu trúc hoặc gián đoạn giữ nguyên chỉ mục. `test_quality`: mốc `[0.1,0.5)` ở 30 fps cho 12 khung; kiểm VFR → 30 fps, không âm thanh, một tay, mất mặt, mất tay, lệch số khung, lỗi file và tên Unicode.
- [ ] **2.** `.venv/bin/python -m unittest tests.test_pairs -v` phải thất bại vì chưa có luồng nhập.
- [ ] **3. GREEN:** `video.prepare_clip(source: Path, dest: Path, sign: list[float] | None) -> dict` chọn khung theo PTS, FFmpeg H.264 không tiếng; `inspect_clip` đối chiếu từng mốc trong một khung và tính tỷ lệ nhóm từ confidence. `prepare` đọc CSV như spec, sao chép bản cố định trước trích, tái dùng nếu đầu vào/mốc/phiên bản và hai tệp đúng, ghi mã duyệt theo spec, ghi chỉ mục nguyên tử sau cùng. Trả `extracted,reused,ready,pending,items,issues`. `load` trả `[]` khi chưa có chỉ mục, từ chối cấu trúc hỏng. Thêm `prepare-pairs --source PATH [--data PATH]`, mã 2 khi lỗi; hướng dẫn nhập/duyệt/rút quyền và restart.
- [ ] **4.** Chạy lại T1 và `.venv/bin/python -m unittest tests.test_news tests.test_cli` phải xanh. Chạy CLI hai lần trong thư mục tạm trên một clip ViSign có ghi nguồn thật: kiểm trích rồi dùng lại, báo thiếu mặt, không thêm mẫu chính thức.
- [ ] **5.** `git commit -m 'feat: prepare and review full video-pose pairs offline'` sau khi stage đúng các tệp T1.

### Task 2: Tra phiên bản cặp qua API

**Files:** sửa `vsl/api.py`, `vsl/lexicon.py`, `tests/check_coverage.py`; tạo `tests/test_paired_api.py`.

**Interfaces:** dùng T1 và `catalog.resolve(rows,text)`. `POST /api/translate` với `X-VSL-Playback: paired` trả pose cùng metadata B2, thêm `video_id` hex 64 ký tự, `coverage`, `kind=continuous` cho mẫu duyệt, `labels=[text]`, `status=approved`, `attribution=source`. `GET /api/videos/{id}.mp4` nhận Range. Không có cặp thì không gửi `video_id`.

- [ ] **1. RED:** `test_raw_pair` so `assert result.content == raw` và `assert partial.status_code == 206`, so bytes đúng đoạn; thử mã lạ, thay MP4 sau khởi động, thiếu MP4, pose hỏng. `test_approved_pair` kiểm đúng người, ưu tiên câu, hai mẫu trả 409, khóa cũ không phục vụ, 4202 vẫn 409, không lộ đường dẫn. `test_broken_index`: `assert paired.status_code == 503` và `assert legacy.status_code == 200`; thử cả chưa có chỉ mục, nhiều clip, không gọi trích.
- [ ] **2.** `.venv/bin/python -m unittest tests.test_paired_api -v` phải thất bại do chưa trả cặp/Range.
- [ ] **3. GREEN:** nạp bảng T1 và ánh xạ ViSign đúng mã MP4 từ JSON của `lexicon` khi mở app, kiểm độ khớp trước khi quảng bá cặp. Xử lý chặn trước khi ưu tiên bản được duyệt, trả đúng pose thô khi có cặp, kiểm digest khi đọc, hỗ trợ Range chỉ từ chỉ mục. Không có MP4 hợp lệ vẫn cho xem pose. Bổ sung kiểm HTTP 94 đầu vào một clip và 145 câu nhiều clip, hồi quy cũ.
- [ ] **4.** `.venv/bin/python -m unittest tests.test_api tests.test_paired_api` xanh; `docker compose build vsl`, `docker compose up -d --wait api frontend`, `.venv/bin/python -m tests.check_coverage` đạt 239/239 và 409 dòng 4202 với cả hai giao kèo.
- [ ] **5.** `git commit -m 'feat: serve verified paired playback without changing legacy translation'` sau khi stage đúng các tệp T2.

### Task 3: Chuyển cách xem, nạp nền và nghỉ giữa các vòng

**Files:** sửa `local-ui/src/main.ts`, `local-ui/src/translate.html`, `local-ui/src/translate.scss`, `tests/local-ui.cjs`, `README.md`, `DOCKER.md`.

**Interfaces:** tiêu thụ T2, giữ `POST /api/dictionary` B3. `TranslateComponent` quản lý chế độ `pose | video` của cặp, lựa chọn QIPEDC riêng, `switchMode(mode: 'pose' | 'video'): void`, `ended(player: HTMLPoseViewerElement | HTMLVideoElement): void` và hủy hẹn khi đổi trạng thái.

- [ ] **1. RED:** `testPairedPlayback` giữ phản hồi MP4 “xin lỗi”, kiểm `assert.equal(await pose.evaluate(v=>v.paused),false)`, mặc định Pose, chỉ tải một video nội bộ, không có yêu cầu ngoài; lúc dừng chuyển hai chiều `assert.ok(Math.abs(t1-t2) <= 1/30)`. Kiểm đổi khi đang phát/chưa tải/lỗi đến muộn và quay lại từ QIPEDC. `testLoopDelay` đo sự kiện `ended$`/`ended` tới phát lại `assert.ok(ms >= 470 && ms < 850)` ở hai tốc độ; giữ khung, tạm dừng, mở tệp, thay chữ giữa khoảng nghỉ. Cập nhật kiểm tra truy vấn từ điển nguyên câu, bàn phím, giảm chuyển động và bề rộng 320 px.
- [ ] **2.** `NODE_PATH=/home/hieu/.npm/_npx/41b79885fbdb2a18/node_modules node tests/local-ui.cjs` phải đỏ ở hành vi mới trên B3.
- [ ] **3. GREEN:** gửi tiêu đề T2, nhận mã cặp từ headers trước khi đọc xong pose, gắn một video `preload="auto"` ẩn không phát. Hai nút có trạng thái chọn, giữ thời gian/ý định phát khi chuyển, chế độ khác không chạy, không làm biến dạng pose 16:9. Chờ và lỗi video không cản pose. Tắt `loop`, xử lý `ended$` và `ended`, hẹn 500 ms có hủy, bỏ sự kiện cũ. Giữ điều khiển B3, ghi nguồn và thiếu nét mặt, hướng dẫn ví dụ thật.
- [ ] **4.** `docker compose up -d --build --wait frontend` rồi chạy lại Chromium T3 xanh. Kiểm trực quan máy tính và 320 px. Chạy `.venv/bin/python -m unittest discover`, `docker compose config --quiet`, `git diff --check 6598d16`, đối chiếu hướng dẫn web.
- [ ] **5.** `git commit -m 'feat: preload matching video and pause between signing loops'` sau khi stage đúng các tệp T3.

### Task 4: Nghiên cứu sau trình phát

**Files:** tạo `docs/research/vsl-webcam-signwriting.md` và liên kết trong `README.md`.

**Interfaces:** dữ liệu toàn đoạn T1; đọc `frontend/src/app/{components/video,modules/pose,modules/sign-writing,pages/translate/signed-to-spoken}` ở `928d49f`. Đầu ra là báo cáo, không chạy webcam.

- [ ] **1.** Đối chiếu mã thực với tài liệu và nguồn sơ cấp cho Holistic, phân đoạn, phiên âm SignWriting/FSW. Nêu chính xác phần chạy thật và phần demo.
- [ ] **2.** Ghi đề xuất thời gian khung, chiều trái/phải, mặt và dấu thiếu dữ liệu, áp lực khi máy chậm, cách lưu chung, kiểm thử FPS, p50/p95 độ trễ, mất khung, ranh giới đoạn, ký hiệu và đánh giá người Điếc miền Bắc; tách số đo đã có và phép thử tương lai.
- [ ] **3.** Kiểm lại liên kết và tuyên bố theo nguồn; `git diff --check`, stage hai tài liệu, `git commit -m 'docs: assess live pose capture and SignWriting transcription for VSL'`. Rà soát toàn nhánh và xác nhận app cục bộ trước bàn giao.
