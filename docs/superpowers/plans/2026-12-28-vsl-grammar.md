# VSL grammar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Suy ra đúng thứ tự của cả câu mới có tân ngữ và phát pose theo thứ tự đó.

**Architecture:** Tách kho cây đối chiếu khỏi luật khớp thành phần cú pháp. Nạp JVM một lần, áp dụng hoán vị bằng chỉ số trên đầu vào gốc trước khi ghép thật.

**Tech Stack:** Python 3.11, VnCoreNLP 1.2 wseg/pos/parse, JPype, FastAPI, Angular, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-12-28-vsl-grammar-design.md`

## Global Constraints

- Linux x86-64, Python 3.11; Java 21, tối đa 2 GiB heap. Dữ liệu trong `.vsl/` ngoài Git. Không tải mạng khi dịch.
- Chỉ ghép sau tra nguyên mẫu. Tối đa 12 đoạn và 1.800 khung gồm chuyển tiếp. Chỉ commit cục bộ.

## Review Focus

- Một cây cho nhiều đích hoặc mất phủ định phải truy được từng dòng nguồn, không bật mù quáng.
- Máy thiếu mô hình, tệp sai digest hoặc NLP tách thiếu một tiếng phải giữ được B5 và báo đúng phần thiếu.
- Từ hỏi, `không` cuối câu hỏi, phủ định kép và ranh giới mệnh đề không bị chuyển như câu kể đơn.
- Từ ghép, số thứ tự, từ lặp và bản ghi nhiều tiếng không bị cắt, lặp thêm hoặc mất khi đảo.
- Phải đổi cả dữ liệu pose, nhãn và nguồn tương ứng, vẫn ưu tiên nguyên câu và chặn 4202.

---

### Task 1: Nguồn ghim, kho cấu trúc và bộ phân tích cục bộ

**Files:** `vsl/vncorenlp.py`, `vsl/rules.py`, `vsl/__main__.py`, `pyproject.toml`, `uv.lock`, `tests/test_vncorenlp.py`.

**Interfaces:** `python -m vsl prepare-grammar [--data .vsl]`; `vncorenlp.load(root: Path)` → hàm phân tích câu đã chuẩn hóa thành `list[Token]` với `text, pos, head, rel` (head 1-based, 0 root), hoặc `None` khi chưa cài. `rules.extract` → các cặp cây kèm số dòng và cảnh báo.

- [ ] Kiểm cây rỗng, cặp trùng, nhiều đích, mất phủ định, băm sai và cây không khớp văn bản. Chạy `.venv/bin/python -m unittest tests.test_vncorenlp` → thiếu bộ phân tích.
- [ ] Ghim URL và digest, chỉ thay sau kiểm, lập kho đối chiếu, khóa Java/JPype. Chuẩn hóa và kiểm đủ một cây. Chạy `uv sync --locked --python 3.11` và `python -m vsl prepare-grammar` trong venv → có báo cáo 10.000 dòng, chạy lại dùng cache.
- [ ] Kiểm JVM thật với `tôi không uống nước` → `sub adv root dob`; chạy lại `tests.test_vncorenlp` → xanh. Phân tích GitNexus và commit `feat: prepare reproducible syntax candidates and local VnCoreNLP`.

### Task 2: Năm nhóm chuyển đổi và CLI xem gloss

**Files:** `vsl/grammar.py`, `vsl/__main__.py`, `tests/test_grammar.py`.

**Interfaces:** `grammar.convert(text, analyze)` → thứ tự tiếng gốc, `rule`, gloss và phép thế số được phép. `python -m vsl gloss '...'` trả JSON để tra khi thiếu pose. Đọc token của T1.

- [ ] Viết kiểm thử bảng 3.4–3.8, 3.13, cụm nhiều tiếng, rút gọn, câu hỏi, phủ định lặp, mệnh đề ghép và thiếu căn chỉnh. `.venv/bin/python -m unittest tests.test_grammar` → thiếu `convert`.
- [ ] Khớp cả cây bằng lớp danh ngữ, vị ngữ, trạng ngữ và mẫu rút gọn có ràng buộc. Khi không khớp trả `literal`. Thử `gloss` → đúng `Tôi nước uống không` và các ca trong luận án; kiểm `tests.test_grammar` → xanh.
- [ ] Phân tích GitNexus và commit `feat: turn Vietnamese dependencies into thesis-based sign order`.

### Task 3: Phát đúng thứ tự và kiểm nhận ứng dụng

**Files:** `vsl/compose.py`, `vsl/api.py`, `tests/test_grammar_compose.py`, `local-ui/src/main.ts`, `local-ui/src/translate.html`, `tests/local-ui.cjs`, `README.md`, `DOCKER.md`.

**Interfaces:** `resolve(..., analyze=None)` dùng thứ tự của T2 trên đoạn đã chọn, API `X-VSL-Playback: compose` kèm `rule`, `parts`, `labels`. Nạp T1 lúc khởi động API.

- [ ] Kiểm cả thân pose, `không có`, `hai quả táo`, câu chưa đủ mẫu, chọn biến thể và các nhãn trong Chromium. `.venv/bin/python -m unittest tests.test_grammar_compose` và `node tests/local-ui.cjs` → thứ tự cũ sai.
- [ ] Gắn bộ chuyển đổi vào API và nhãn. Cập nhật cách chạy lệnh, đánh giá và giới hạn. `docker compose build frontend vsl`, `docker compose up -d --wait api frontend` → healthy.
- [ ] Chạy `.venv/bin/python -m unittest discover`, `.venv/bin/python -m tests.check_coverage`, `node tests/local-ui.cjs` (NODE_PATH playwright-core) và `git diff --check 26cfe03` → xanh, 239 × 3 và 4202 bị chặn. Phân tích GitNexus và commit `feat: play and label composed poses in grammatical order`.

### Task 4: Trạng ngữ thời gian kết hợp với luật câu đơn

**Files:** `vsl/grammar.py`, `vsl/compose.py`, `tests/test_grammar.py`, `tests/test_grammar_compose.py`, `tests/local-ui.cjs`, `README.md`.

**Interfaces:** `convert(text, analyze) -> Conversion` dùng cây đầy đủ của T1. `resolve` của T3 ghép theo chỉ số tiếng, giữ dấu phẩy sau thời gian ngoài các nhãn ký hiệu.

- [ ] Viết kiểm thử: ba vị trí của “hôm qua” và dấu phẩy đầu câu cho cùng `HÔM QUA → TÔI → NƯỚC → UỐNG`; phủ định, câu hỏi, số đếm, mốc nhiều từ. Chặn tách nhầm cụm danh từ, mốc kép, ranh giới câu, mất từ hoặc sai mã pose. Kiểm bằng cả mô hình thật và Chromium.
- [ ] `.venv/bin/python -m unittest -b tests.test_grammar tests.test_grammar_compose` và `node tests/local-ui.cjs` → đỏ vì `literal` hoặc sai thứ tự.
- [ ] Phân biệt một trạng ngữ với danh ngữ, đặt nó trước phần câu được luật hiện có chấp nhận. Đồng bộ nguồn ghép và ghi ví dụ trong README. Kiểm lại hai nhóm Python → xanh.
- [ ] So với `f4331fb` trên corpus và kiểm tra chéo thời gian, động từ, dạng câu; API phải phát đúng byte pose. Chạy `tests.check_coverage`, Chromium và `git diff --check f4331fb` → xanh.
- [ ] GitNexus detect-changes và commit cục bộ `fix: compose time-first sign order across simple Vietnamese clauses`. Chạy `.venv/bin/python -m unittest discover -b` → xanh.
