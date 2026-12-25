# B3 QIPEDC and signing speed Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tra trọn nhãn QIPEDC theo phương án C, xem video gốc khi bấm và điều chỉnh tốc độ cả pose lẫn video.

**Architecture:** Angular điều khiển `playbackRate` của trình phát đang chọn. CLI ghim danh mục ngoài Git, FastAPI đọc một lần và tra nguyên mục trên máy. Sau khi biết kết quả B2, UI mới tra bổ sung; trình duyệt chỉ kết nối đến đúng MP4 khi người dùng yêu cầu.

**Tech Stack:** Python 3.10+ thư viện chuẩn cho CLI, 3.11 + FastAPI cho máy chủ, Angular của fork, `pose-viewer` 1.2.0, nginx, Docker Compose, Chromium/Playwright.

**Spec:** [Thiết kế được duyệt](../specs/2026-12-25-vsl-qipedc-design.md) (`735438a`)

## Global Constraints

- `feat/vsl-qipedc` kế tiếp `3adc8c6`, commit cục bộ từng phần, giữ gitlink, dữ liệu ngoài image/Git, không push.
- Tiếng Việt, ưu tiên nguyên câu B2, 409/422/503 không thay nguồn. Không trộn người ký, không lấy hay trích video hàng loạt.
- B hoặc không hậu tố, không gán vùng cho mã trống; không tự phát video qua mạng. Tra nguyên mục giữ dấu, `?`, `!`, phủ định, số và phần trong ngoặc.
- Dùng `NODE_PATH` trỏ đến thư mục chứa `playwright-core`; chạy `node tests/local-ui.cjs` ở gốc với Compose tại `127.0.0.1:8080`. Dựng lại giao diện bằng `docker compose up -d --build --no-deps frontend`.

## Review Focus

- T1: bộ nhớ bị khóa hoặc tốc độ rác vẫn cho xem; đổi tốc độ khi dừng không tua hoặc tự phát.
- T2: năm mã dài bất thường vẫn được giữ. Đổi thứ tự dòng hợp lệ; sửa nghĩa hoặc trùng mã phải giữ bản cũ.
- T3: danh mục lỗi chỉ ảnh hưởng `/api/dictionary`, không nhầm thiếu dữ liệu với không có từ.
- T4: câu cũ hoặc lỗi tải video muộn không được ghi đè tệp mới, mất chữ hay tiếp tục phát ẩn.
- T4: hai mã cùng vùng và nhãn dài trên điện thoại đều chọn được, không gọi ngoài khi chưa bấm.

---

### Task 1: Tốc độ xem pose

**Files:** `local-ui/src/main.ts`, `local-ui/src/translate.html`, `local-ui/src/translate.scss`, `tests/local-ui.cjs`.

**Interfaces:** `TranslateComponent.speed` là signal số, `changeSpeed(value: string): void` áp mức đã kiểm cho trình phát; giá trị lưu trong `vsl.playbackRate`. T4 dùng lại điều khiển.

- [ ] 1.1 Thêm ca Chromium `checkSpeed`: `assert.equal(await speed.inputValue(), '0.75')`, `assert.equal(await viewer.evaluate(v => v.playbackRate), 0.5)` sau chọn; đo tiến độ tại 0,5×, giữ cùng `src` và số POST. Đổi khi dừng, thử bàn phím, mở tệp và tải lại. Kiểm giá trị lạ, lưu bị chặn và giảm chuyển động ở 320 px.
- [ ] 1.2 `node tests/local-ui.cjs` trên B2: phải thiếu điều khiển “Tốc độ”.
- [ ] 1.3 Dùng `select` có nhãn với `0.25, 0.5, 0.75, 1, 1.25, 1.5`, hiển thị dấu phẩy và `×`. Mặc định 0,75. Đặt `playbackRate` trước `play()` và ngay khi chọn. Bọc truy cập bộ nhớ, hỗ trợ bàn phím, nhãn dài và bố cục hẹp.
- [ ] 1.4 Dựng lại frontend, chạy `node tests/local-ui.cjs`: chuyển động đúng tốc độ, không phát sinh POST, B1/B2 đạt.
- [ ] 1.5 `git add local-ui/src tests/local-ui.cjs` rồi `git commit -m "feat: slow down pose playback and remember viewing speed"`.

### Task 2: Chuẩn bị danh mục QIPEDC

**Files:** tạo `vsl/qipedc.py`, `tests/test_qipedc.py`; sửa `vsl/__main__.py`.

**Interfaces:** `qipedc.prepare(root: Path, source: Path | None = None) -> dict`, `qipedc.load(root: Path) -> dict[str, list[dict]]`, `qipedc.key(text: str) -> str`. Mỗi mục có `id, word, description, tl, type, region`. Thiếu/hỏng ném `OSError`/`ValueError`.

- [ ] 2.1 `test_prepare_and_load` với JSON nhỏ, ghim test độc lập: `self.assertEqual([e['id'] for e in index['đặc biệt']], ['W01122B', 'W01122'])`. Thử hai mã B, N/T riêng, `W004151`, `D03671`, Unicode, số, `?`, đảo dòng. `test_preserve_cache`: `self.assertEqual(cache.read_bytes(), before)` khi thiếu/sai/trùng, cấu trúc hỏng hoặc nguồn lỗi. Kiểm gửi POST đúng form, đường đọc JSON không dùng mạng.
- [ ] 2.2 `python3 -m unittest tests.test_qipedc -v`: phải thiếu lệnh hoặc module mới.
- [ ] 2.3 Cài đặt xác minh danh mục theo đúng bộ trường, SHA-256 và quy tắc sắp trong spec, lưu nguyên JSON bằng replace tại `.vsl/qipedc/index.json`. Đọc lại kiểm như khi ghi, `catalog.key(text.replace('_', ' '))`, sắp B trước rồi ID. Thêm CLI `prepare-qipedc [--data .vsl] [--source PATH]` trước `_candidates`, xuất số mã và nhãn.
- [ ] 2.4 Chạy lại 2.2 và `python3 -m vsl prepare-qipedc`: 4.362 mã nguồn, 3.293 mã chọn, 3.275 nhãn; kiểm đối chiếu với bản ghi thực.
- [ ] 2.5 `git add vsl/qipedc.py vsl/__main__.py tests/test_qipedc.py` rồi `git commit -m "feat: prepare a pinned local QIPEDC dictionary for option C"`.

### Task 3: API tra từ điển độc lập

**Files:** `vsl/api.py`, `tests/test_api.py`.

**Interfaces:** nhận chỉ mục T2. `POST /api/dictionary[/]` với `Translation` trả `200 {source:'QIPEDC', entries:[...]}`, `422` hoặc `503`, `Cache-Control: no-store`.

- [ ] 3.1 `test_dictionary`: `self.assertEqual(result.json(), {'source': 'QIPEDC', 'entries': [entry]})` với `ÔNG_BÀ`, rỗng với `ông`, `bà`, câu chứa cụm. Kiểm hai URL, Unicode, input sai. `test_dictionary_unavailable`: `self.assertEqual(result.status_code, 503)` khi thiếu/hỏng, câu cũ vẫn 200. Kiểm chỉ đọc index khi tạo app.
- [ ] 3.2 `.venv/bin/python -m unittest tests.test_api -v`: mới nhận 404 do chưa có route.
- [ ] 3.3 Nạp tách biệt trong `create_app`, thêm `dictionary(body: Translation) -> Response`, chia sẻ kiểm 1–500 ký tự và từ chối trắng. Giữ nguyên hợp đồng health/translate.
- [ ] 3.4 Chạy `.venv/bin/python -m unittest discover`, `docker compose build vsl`, `docker compose up -d --wait api frontend`. Thử HTTP thật cho `ông bà`, `thương yêu`, `đặc biệt`, `cấp cứu`, `mệt không?`, `con rùa`, `/api/dictionary/` không chuyển hướng.
- [ ] 3.5 `git add vsl/api.py tests/test_api.py` rồi `git commit -m "feat: serve exact QIPEDC matches from the local API"`.

### Task 4: Xem video tại nguồn ngay trong giao diện

**Files:** `local-ui/src/main.ts`, `local-ui/src/translate.html`, `local-ui/src/translate.scss`, `docker/nginx.conf`, `tests/local-ui.cjs`, `README.md`, `DOCKER.md`.

**Interfaces:** `DictionaryEntry` theo T2; `lookupDictionary(text: string, request: AbortController): Promise<void>` theo T3. `watch(entry: DictionaryEntry): void` và `showPose(): void` dùng tốc độ T1.

- [ ] 4.1 Bổ sung Chromium với MP4 màu tạo cục bộ bằng FFmpeg, chặn mạng ngoài: `assert.deepEqual(outbound, [])` trước bấm, sau bấm kiểm đúng URL và `assert.equal(await video.evaluate(v => v.playbackRate), 0.5)`. Thử `xin lỗi` đổi về pose, 2 biến thể, 404/409/503, danh mục và video lỗi/trễ, tệp thay thế, 320 px và nhãn dài. Kiểm số POST từng route riêng.
- [ ] 4.2 `node tests/local-ui.cjs` trên T1: thiếu kết quả QIPEDC.
- [ ] 4.3 Chỉ gọi T3 sau 404 `not_found` hoặc khi pose loại `label` đã giải mã. Cô lập hủy/tải/lỗi của các nguồn, giữ blob đến khi bỏ kết quả; nút xem từng mã, đổi nguồn không tra lại. Giới hạn `media-src` bổ sung ở `https://qipedc.moet.gov.vn/videos/`, video phát trong trang sau bấm, có thử lại/mở nguồn, không tự tải trước. Cập nhật vùng, ghi công và ví dụ.
- [ ] 4.4 Dựng lại frontend, chạy `node tests/local-ui.cjs`. Kiểm trình duyệt với hai video thật, sáng/tối, màn hình hẹp; chạy detector Impeccable. Xác nhận không có tải ngoài ngầm hay lỗi CSP.
- [ ] 4.5 Viết cách cài, tra, đổi tốc độ, dữ liệu ngoại tuyến và khôi phục. Kiểm `docker compose config --quiet`, `.venv/bin/python -m tests.check_coverage` (239 đầu vào và 4202), `git diff --check`.
- [ ] 4.6 `git add local-ui/src docker/nginx.conf tests/local-ui.cjs README.md DOCKER.md` rồi `git commit -m "feat: view QIPEDC signs on demand alongside local poses"`. Rà soát độc lập toàn nhánh và kiểm lại phần sửa nếu có.
