# VSL Workspace Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dựng lại từ clone sạch và xem “Mắt tôi bị đau.” dưới dạng khung xương trên giao diện cục bộ.

**Architecture:** Repo chính ghim một submodule giao diện và hai thư viện Python. CLI tra cứu chính xác ba MP4, tạo tệp pose và JSON để người dùng kiểm tra bằng viewer của fork.

**Tech Stack:** Git, uv, Python 3.11, FFmpeg, MediaPipe, pose-format, spoken-to-signed, npm, Angular, nginx, Docker Compose, Chromium.

**Spec:** [Thiết kế B1](../specs/2026-12-24-vsl-workspace-design.md)

## Global Constraints

- Linux x86-64, `frontend/` tại `928d49ffe223fccedca64162851d4951b9152ecc` từ `https://github.com/hieuwwww/sign-translate-ui.git`. Không sửa fork, không push, không dùng `--remote`.
- Thử `pose-format[mediapipe]==0.15.0`, `spoken-to-signed` tại `293490b751046de3628ae4fad801a1c7e8c84246`; chỉ đổi pin có lý do và kiểm chứng. CLI cũ vẫn chạy bằng Python 3.10+ không có gói bổ sung.
- Giữ `.vsl/` ngoài Git và Docker build. Không nhập câu vào dịch vụ trên mạng. Chỉ xử lý nhánh `preview` rời cho lệnh pose, không sửa quy tắc tra cứu và nhánh bản tin.

## Review Focus

1. Clone mới lấy được đúng mã fork mà không cần SSH hoặc kho Git con có sẵn (T1, T4).
2. Giữ đúng thứ tự và đường dẫn Unicode cả khi thiếu một clip ở giữa (T2).
3. Tệp đọc được nhưng không có tay, dữ liệu hỏng hay số không hữu hạn phải chặn xuất (T2).
4. Tệp JSON đã có hoặc tranh chấp khi công bố không được làm mất dữ liệu (T2).
5. Trình duyệt tại đường dẫn con tải được tài nguyên viewer, phát được tệp mà không gửi câu hay tệp ra mạng (T3, T4).

---

### Task 1: Khôi phục nguồn giao diện

**Files:** `.gitmodules`, `frontend/`, `pose.code-workspace`, bỏ gitlink `pose`, `translate`, `spoken-to-signed-translation`.

**Interfaces:** Fork HTTPS → thư mục `frontend/` sạch với lockfile npm và mã viewer.

- [x] **1.** Lấy bằng chứng ban đầu bằng `git submodule status` (thiếu mapping), `git ls-files -s` và kiểm tra ba đường dẫn vắng hoặc là thư mục rỗng, không là symlink, không có tệp mới, `frontend/` chưa tồn tại. Dừng nếu khác.
- [x] **2.** Gỡ ba con trỏ bằng `git rm --cached -- pose translate spoken-to-signed-translation`, thêm submodule HTTPS, checkout detached SHA thiết kế, cập nhật workspace IDE về repo chính và frontend.
- [x] **3.** `git submodule status` có một mục không lệch; `git -C frontend rev-parse HEAD` khớp thiết kế; kiểm `git diff --cached --check`. Commit riêng `build: pin the existing UI fork as the only submodule`.

### Task 2: Trích và ghép pose an toàn

**Files:** `pyproject.toml`, `uv.lock`, `.gitignore`, `vsl/pose.py`, `vsl/__main__.py`, `vsl/video.py`, `tests/test_pose.py`.

**Interfaces:** `python -m vsl pose TEXT --data DIR --output OUTPUT.pose` dùng `catalog.lookup` → `vsl.pose.render(result: dict, output: Path) -> None` → `.pose` và `.json`. Mã thoát như `lookup`.

- [x] **1.** Xác nhận môi trường trống thiếu `video_to_pose` và `spoken_to_signed`; khai báo bản ghim, khóa bằng uv, bỏ `.venv/` khỏi Git. `uv sync --locked --python 3.11` rồi kiểm import hàm ghép và `video_to_pose --help`.
- [x] **2.** Viết kiểm thử bằng unittest, tạo pose nhỏ trong bộ test có thư viện tùy chọn; kiểm thử CLI không cần thư viện vẫn phải chạy. Các ca chính:

```python
# test_order: đường dẫn tệp trong fixture
self.assertEqual([p.name for p in inputs], ['MẮT.mp4', 'TÔI.mp4', 'ĐAU.mp4'])
# test_missing_middle
self.assertEqual(status, 'blocked')
self.assertFalse(output.exists())
# test_bad_pose: cụt, rỗng, fps=0, NaN, không có tay
self.assertFalse(output.exists() or sidecar.exists())
# test_collision: JSON đã có hoặc pose xuất hiện lúc liên kết
self.assertEqual(existing.read_bytes(), original)
```

- [x] **3.** Chạy `.venv/bin/python -m unittest tests.test_pose -v`, thấy thất bại do thiếu lệnh/chức năng.
- [x] **4.** Thêm lệnh vào `vsl/__main__.py`, yêu cầu `--output`, không nhận `--news`, từ chối xuất khi `status != preview`. Chỉ nạp lớp pose sau khi tra cứu. Dùng `video_to_pose --format mediapipe` trên từng tệp, `Pose.read`, `validate(pose: Pose) -> None` kiểm cấu trúc, fps, dữ liệu và điểm bàn tay; bọc lỗi với nhãn. Gọi `concatenate_poses` một lần theo thứ tự rồi ghi và đọc lại kết quả. Tách cơ chế công bố cặp tệp không ghi đè của `video.render` để dùng chung. JSON chứa kết quả tra, ghi công, phiên bản, phép biến đổi, số khung và fps.
- [x] **5.** `python3 -m unittest discover -s tests -v` và `.venv/bin/python -m unittest discover -s tests -v`: CLI cũ đạt cả hai, toàn bộ ca pose đạt trong môi trường khóa. Commit `feat: export an exact isolated-sign preview as a verified pose`.

### Task 3: Dựng giao diện và CLI bằng Compose

**Files:** `docker-compose.yml`, `.dockerignore`, `docker/frontend.Dockerfile`, `docker/vsl.Dockerfile`, `docker/nginx.conf`.

**Interfaces:** `docker compose up -d --build frontend` → `http://127.0.0.1:8080/sign/translate/`; `docker compose run --rm vsl …` → `python -m vsl …` trong `/app` với `.vsl/` gắn khi chạy.

- [x] **1.** `docker compose config --services` chứng minh cấu hình cũ không có `vsl`. Kiểm cổng 8080 và dung lượng trống trước khi dựng.
- [x] **2.** Thay stack cũ bằng hai dịch vụ từ T1, T2. Chỉ đưa tệp cần thiết vào build. Build UI nhiều giai đoạn với Node 22, `npm ci`, Git SSH công khai đổi sang HTTPS trong bước build, tạo tài nguyên cần thiết, dùng nginx phục vụ đúng base path và chuyển `/` tới đó. Image Python cài các gói hệ thống, FFmpeg và `uv sync --locked`; dùng user phù hợp quyền ghi bộ đệm, CLI chạy theo yêu cầu.
- [x] **3.** `docker compose config --quiet` và `docker compose build frontend vsl` đạt không cần SSH. Mở trang và tải lại ở đường dẫn con để kiểm tra app và JS. `docker compose run --rm vsl lookup 'Mắt tôi bị đau.'` trả `preview` khi có cache. Commit `build: run the pinned viewer and VSL commands with Compose`.

### Task 4: Kiểm chứng từ bản clone mới và bàn giao

**Files:** `DOCKER.md`, `README.md`, tiến độ trong tệp này.

**Interfaces:** T1–T3 → quy trình người dùng tái lập được trên desktop.

- [x] **1.** `git clone --no-local --recurse-submodules . "$CHECKOUT"` trong đường dẫn tạm mới; kiểm đúng một submodule và SHA. Từ clone này dựng lại hai image bằng Compose với tên dự án riêng. Gắn bản sao bộ đệm đã kiểm tra, không dùng chung đầu ra.
- [x] **2.** Chạy image CLI với `docker run --network none` và các mount tương đương, tham số `pose 'Mắt tôi bị đau.' --output .vsl/poses/mat-toi-bi-dau.pose`. Kiểm `Pose.read`, JSON `ids == [316]`, `signer == 'S010'`, `labels == ['MẮT','TÔI','ĐAU']`, `status == 'preview'`. Thử lại cùng đích phải thất bại, byte hai tệp không đổi.
- [x] **3.** Chọn chế độ khung xương trong Chromium, chặn request ngoài localhost, thả tệp thật và đối chiếu hai khung chuyển động khác nhau cùng video gốc. Kiểm hai câu MP4 cũ và lưu cặp `.pose`/JSON đã đạt vào `.vsl/poses/` ở máy làm việc nếu tên còn trống.
- [x] **4.** Ghi hướng dẫn clone, bootstrap có mạng, lệnh ngoại tuyến, đường dẫn, phiên bản thực tế, giới hạn vùng mặt và bước nâng pin. Dọn tài nguyên tạm do thử nghiệm tạo; kiểm `git diff --check`, `git status -sb` và `git submodule status`. Commit `docs: describe reproducible local pose preview and UI updates`.
