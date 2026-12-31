# VSL regional playback and syntax Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thử câu ký liền; tải các mã vùng còn thiếu, cho chọn vùng khi dịch xuôi và giữ đúng từ ghép qua bước rút gọn.

**Architecture:** Mở rộng góc nhìn của danh mục đã ghim, dùng cặp tệp được kiểm tra khi dịch xuôi. Chuyển biên từ VnCoreNLP qua phép sắp thứ tự; hiển thị cả bản dịch chữ khi thiếu media.

**Tech Stack:** Python 3.11, VnCoreNLP, FastAPI, Angular, Chromium, Docker Compose.

**Spec:** Yêu cầu ngày 30/12; `VSL-DIC/uftai-ve-tai-day30075.pdf`, tr. 8–10, 47–55.

## Global Constraints

- Làm tại `feat/vsl-grammar`; không ghi đè cặp đã xác minh; giữ dự phòng 2 GiB. Mẫu ngoài kho ở `.vsl/evidence/regional/samples/`.
- Chọn B/T/N trước không nhãn; không âm thầm gán nhãn vùng khác; giữ kiểm tra mơ hồ và phủ định. Không biến một câu thành ngoại lệ.

## Review Focus

- Cặp vùng sai digest không được ưu tiên.
- Tránh đưa video miền khác vào chỉ mục nhận dạng v5.
- Đổi vùng khi phản hồi cũ đang về phải hủy kết quả cũ.
- Không dùng nghĩa so sánh của “bằng” làm giới từ công cụ.
- Không ghép nửa từ hoặc phát thiếu khi chưa có video.

### Task 1: Regional catalog and import

**Files:** `vsl/qipedc.py`, `vsl/qmedia.py`, `tests/test_regional.py`.
**Interfaces:** `load(root, *, all_regions=False)` → index; explicit `--code` may select T/N. Default index retained for recognition.

- [x] RED `test_regional_import`: import T, N from pinned JSON; assert both region tags, bad pair rejected, default index excludes them. Run `.venv/bin/python -m unittest tests.test_regional` → fail on unknown codes.
- [x] GREEN serve full catalog for explicit imports and launch resumable batch; check extracted/reused/issues. Run same tests → OK.

### Task 2: Grammar, composition and region selection

**Files:** `vsl/grammar.py`, `vsl/compose.py`, `vsl/api.py`, `tests/test_regional.py`, `tests/test_regional_api.py`, `tests/test_reductions.py`.
**Interfaces:** `convert` → source token spans and syllable order; `resolve(..., region=...)` → whole labels or missing; `/api/translate` and `/api/dictionary` accept a region preference.

- [x] RED `test_instrument` expects `viết bút chì`, `test_no_partial_word` expects `['bút chì']`, protect equality and negation. `test_region` expects T/N before neutral and correct fallback for exact and composed results. Run `.venv/bin/python -m unittest tests.test_regional tests.test_reductions` → failures.
- [x] GREEN implement table 1.1 via POS and dependency guards, preserve token boundaries and fixed labels. Verify region, fallback, old clients and same tests → OK. Check examples with JVM.

### Task 3: Interface, measured examples and checklist

**Files:** `local-ui/src/main.ts`, `local-ui/src/translate.html`, `local-ui/src/translate.scss`, `tests/local-ui.cjs`, `tests/regional.cjs`, `docs/research/vsl-rule-checklist.md`, `README.md`, `DOCKER.md`.
**Interfaces:** native select → region preference; `missing_parts` → gloss plus intact missing label.

- [x] RED `node tests/regional.cjs` → fail to find selector. Assert switch during translation, labels, pose playback, missing media.
- [x] GREEN implement control, run browser test, play all three MP4 samples in Cả câu. Verify `unittest discover -s tests`, existing browser flows and API. Check thesis tables against rendered pages and report gaps explicitly.
- [x] Run GitNexus detect_changes before local commit.
- [x] Review the branch independently and verify the outcome. Five findings reproduced and fixed; 203 Python tests passed. Chromium verified regional playback and the ViSign order caption. No gloss changes across 10,000 corpus lines versus `498bba9`.
