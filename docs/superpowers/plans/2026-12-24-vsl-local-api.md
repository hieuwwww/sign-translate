# VSL B2 — Local Translation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nhập tiếng Việt ngay tại `/sign/translate/` và xem thử câu hoặc một ký hiệu Thái Nguyên từ từ điển cục bộ.

**Architecture:** CLI tạo từ điển pose đã kiểm. FastAPI chọn đúng chuỗi trước khi đọc từng pose và ghép trong bộ nhớ. nginx chuyển `/api/` cùng origin cho bản Angular local dựng từ fork đã ghim.

**Tech Stack:** Python 3.11 Linux x86-64, uv, pose-format/MediaPipe, spoken-to-signed, FastAPI, Uvicorn, unittest, Angular, pose-viewer, Docker Compose, Playwright.

**Spec:** [Thiết kế B2 đã duyệt](../specs/2026-12-24-vsl-local-api-design.md)

## Global Constraints

- Chỉ **Tiếng Việt → Ký hiệu miền Bắc (Thái Nguyên)**. `preview` chưa duyệt nghĩa, ghi công `video.VISIGN_CREDIT`. Không nạp bản tin.
- Giữ `S010` và `S010_1` riêng, không bỏ nhãn, không suy diễn câu ngoài từ điển, giữ dấu, `?`, `!` và phủ định.
- Giữ CLI B1 và lệnh cũ Python 3.10+ không cần gói tùy chọn. Không đổi phiên bản bộ trích, ghép hoặc gitlink. Chỉ commit cục bộ trên `feat/vsl-local-api`.
- Chỉ nginx mở `127.0.0.1:8080`. Không đưa dữ liệu vào image/Git. Không gửi nội dung ra ngoài, ghi truy vấn ra đĩa hoặc gọi MediaPipe lúc dịch.

## Review Focus

1. Đổi hai clip cùng nhãn khác người hoặc gián đoạn khi ghi: phát hiện sai nguồn, chạy lại chỉ sửa mục cần thiết.
2. Một khung tay lẻ vẫn đọc được: không phát cả khi đứng riêng.
3. Câu trùng nhãn hoặc tranh chấp phương án khi thiếu tệp: không đổi nghĩa theo trạng thái ổ đĩa.
4. Yêu cầu đồng thời và ký hiệu lặp: không dùng lại đối tượng đã bị sửa, không trộn kết quả hay đổi stdout toàn tiến trình.
5. Tab cũ, gõ tiếp hoặc mở tệp khi đang đợi: giao diện không hiện kết quả cũ, không tải nguồn ngoài.

---

### Task 1: Từ điển chạy lại được

**Files:** tạo `vsl/lexicon.py`, `tests/test_lexicon.py`; sửa `vsl/__main__.py`, `vsl/pose.py`.

**Interfaces:** Dùng `assets.inventory(root)`, `assets.member(signer, label)` và `assets.sequences()`. Xuất `lexicon.prepare(root: Path) -> dict`, `lexicon.load(root: Path) -> dict[tuple[str, str], str]` ánh xạ (người, nhãn) → SHA-256 pose dùng được, `lexicon.read(root: Path, signer: str, label: str, digest: str) -> Pose`, `pose.signing_span(item: Pose) -> tuple[int, int]`.

- [ ] **1.** Dùng `tests.test_pose.sample`, giả lập bộ trích và nguồn nhỏ. `test_repair`: `assert second['reused'] == 2`, đổi chéo pose hoặc metadata, đổi nguồn/phiên bản, bỏ dở một cặp: `assert repaired['extracted'] == 1` cho một mục bị lỗi. `test_partial`: `assert (r['readable'], r['usable']) == (2, 1)` với `single frame`; lỗi một mục không chặn mục sau, CLI trả 2.
- [ ] **2.** `.venv/bin/python -m unittest tests.test_lexicon -v` phải thất bại vì chưa có lệnh/từ điển.
- [ ] **3.** Tách kiểm khoảng ký từ `_encode`, thêm lệnh `prepare-poses --data .vsl` nạp gói trễ. Lưu `.vsl/lexicon/region_03/<signer>/<label>.pose` và chỉ mục JSON từng mục qua thay thế nguyên tử. Kiểm nguồn theo `assets.TAIL_SHA`, member, SHA-256 MP4, phiên bản trích, checksum pose. Không dùng đường dẫn do chỉ mục cung cấp.
- [ ] **4.** `.venv/bin/python -m unittest discover` phải đạt. Chạy `.venv/bin/python -m vsl prepare-poses` hai lần: kiểm số trích, số đọc được, số đạt và từng lỗi trên 94 clip; lần hai không trích lại mục tốt.
- [ ] **5.** Commit `feat: prepare a verified offline Thái Nguyên pose dictionary`.

### Task 2: Tra cứu và trả pose qua HTTP

**Files:** tạo `vsl/api.py`, `tests/test_api.py`; sửa `vsl/catalog.py`, `vsl/pose.py`, `pyproject.toml`, `uv.lock`.

**Interfaces:** Từ Task 1, dùng `load`, `read`, `signing_span`. `catalog.isolated(root, sentences, inventory=None)` dùng `None` cho ánh xạ độc lập tệp; `catalog.resolve(rows: list[Candidate], text: str) -> dict`; `pose.stitch(poses: list[Pose]) -> Pose`, `pose.binary(poses: list[Pose]) -> tuple[bytes, int, float]`. `api.create_app(root: Path = Path('.vsl')) -> FastAPI`.

- [ ] **1.** Thêm FastAPI/Uvicorn và httpx cho test qua uv, kiểm phiên bản cũ. TestClient từ bản sao không MP4: `test_sentence`: `assert meta['ids'] == [316]`, `assert len(Pose.read(r.content).body) == meta['frames']`; kiểm Unicode NFD, `bác sĩ`/`BÁC_SĨ`, câu trùng nhãn, từ chỉ có S010_1 và từ chung. `test_errors`: `assert codes == [422, 404, 409, 409, 503]` cho sai kiểu/độ dài, câu lạ, 4202, mơ hồ, thiếu `TÔI` S010 dù còn S010_1. Kiểm cả hỏng sau nạp, một khung, thiếu corpus và câu khác còn dùng được. `test_parallel`: `assert response.content == baseline` với nhãn lặp và hai câu xen kẽ.
- [ ] **2.** `.venv/bin/python -m unittest tests.test_api -v` thất bại vì chưa có API.
- [ ] **3.** Ưu tiên `catalog.lookup` rồi so trọn nhãn, `S010` trước. Tái sử dụng kiểm B1 và đọc lại nhị phân, chỉ chuyển stdout trong CLI. GET `/api/health`; POST `/api/translate` chỉ nhận `text` 1–500 ký tự không trắng, trả `application/pose`, `X-VSL-Metadata` ASCII đúng thiết kế hoặc JSON tiếng Việt. Giới hạn đồng thời khi ghép.
- [ ] **4.** `.venv/bin/python -m unittest discover` và `python3 -m unittest discover` không lỗi, gói tùy chọn được phép bỏ qua ở môi trường sau. `uv sync --locked --check` không đổi.
- [ ] **5.** Commit `feat: serve verified local sentence and sign previews with FastAPI`.

### Task 3: Dịch trực tiếp trong app

**Files:** tạo `local-ui/{angular.json,tsconfig.app.json,src/index.html,src/main.ts,src/translate.html,src/translate.scss}`, `tests/local-ui.cjs`; sửa `.dockerignore`, `docker/frontend.Dockerfile`, `docker/nginx.conf`, `docker-compose.yml`.

**Interfaces:** `uvicorn vsl.api:create_app --factory --host 0.0.0.0 --port 8000` với `.vsl` chỉ đọc; gọi hai URL Task 2 qua nginx. Angular `TranslateComponent` với `translate(): Promise<void>`, `reset(): void`, `open(file: File): void`; `pose-viewer/loader` từ fork.

- [ ] **1.** Viết kiểm thử Chromium `testLocalTranslation`: `assert.equal(meta.signer, 'S010')`, `assert.equal(outbound.length, 0)`, kiểm khung thay đổi, tạm dừng, báo lỗi, xóa, đổi chữ giữa yêu cầu, mở/kéo tệp B1 không upload, bàn phím và màn hình 390px. Chuẩn bị hồ sơ có service worker B1 trước khi đổi bản dựng.
- [ ] **2.** `node tests/local-ui.cjs` với `playwright-core` qua `NODE_PATH` trên trang B1 phải lỗi vì thiếu ô nhập Việt hóa/nút Dịch.
- [ ] **3.** Dùng image Python chung, mạng API riêng. Giữ CSP, trả 404 `ngsw.json`. Chép nguồn Angular local khi build, dùng theme fork, bỏ SSR/worker/nguồn ngoài. Mẫu thử, nhãn cố định, xử lý lỗi khi gửi, hủy yêu cầu, thu hồi URL blob, điều khiển phát. Không gọi dịch vụ dịch upstream.
- [ ] **4.** `docker compose config --quiet`, `docker compose build frontend vsl`, `docker compose up -d api frontend` và `node tests/local-ui.cjs` phải đạt. Kiểm giao diện desktop/điện thoại, tab B1 sau cập nhật và phục hồi khi API lỗi.
- [ ] **5.** Commit `feat: connect the Vietnamese translator to the local pose API`.

### Task 4: Kiểm độ phủ và bàn giao

**Files:** tạo `tests/check_coverage.py`; sửa `README.md`, `DOCKER.md`.

**Interfaces:** dùng HTTP Task 2 qua địa chỉ Task 3; đọc `assets.sentences` và `assets.sequences` để đối chiếu độc lập.

- [ ] **1.** Kiểm đủ `assert (len(sentences), len(labels), len(shared)) == (158, 84, 3)`; đối chiếu `ids`, người, thứ tự, khung/fps, dòng cách ly và báo thiếu theo từng mục.
- [ ] **2.** `python -m tests.check_coverage` trong môi trường uv cần báo số đạt thực tế; điều tra sai khác. Kiểm checksum cặp B1 và bộ kiểm thử CLI.
- [ ] **3.** Ghi lệnh clone, dựng, chuẩn bị, chạy, ví dụ, phục hồi từ điển và giới hạn đã đo. Commit `docs: record offline setup and verify the local VSL inventory`.
- [ ] **4.** Từ clone đệ quy sạch, thử dựng và chạy với bộ đệm, kết nối dịch chỉ trong mạng cục bộ. Kiểm `git diff --check 88ef77f..HEAD`, gitlink, không có dữ liệu trong Git/image; ghi kết quả và dọn riêng tài nguyên kiểm thử.
