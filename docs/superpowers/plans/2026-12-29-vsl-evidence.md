# Luật từ corpus, bàn tay sát má và slide — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tìm luật có thể dùng cho câu mới, kiểm tra dấu hiệu mất tay khi ký Mẹ và thuyết trình bằng một HTML độc lập.

**Architecture:** Thống kê ngoại tuyến, kiểm duyệt nhóm luật trước khi dùng cây phụ thuộc để hoán vị chỉ số. Đo lại video mẫu bằng worker thật và bộ dò tay riêng; phân biệt phát hiện, trích đặc trưng, tra nhãn. Slide dùng số đo cuối cùng.

**Tech Stack:** Python, VnCoreNLP, MediaPipe Web, Playwright, HTML/CSS/JS.

**Spec:** `docs/superpowers/specs/2026-12-28-vsl-grammar-design.md` và phần bổ sung do người dùng chọn 29/12: triển khai trực tiếp, đổi thư viện nếu có bằng chứng, trình bày cả pipeline dự kiến cho câu ký liên tục.

## Global Constraints

- Thử nghiệm cục bộ trên `feat/vsl-grammar` từ `1df21e0`; không đưa corpus, ảnh webcam hoặc video mẫu vào Git hoặc slide.
- Ưu tiên bảng luận án, giữ phủ định, mốc thời gian, đơn vị, ký hiệu nguyên cụm. Chỉ gửi 44 điểm và thời gian khi yêu cầu so mẫu. Không lấy mẫu đánh giá lại chính nó làm độ chính xác thực tế.

## Review Focus

1. Phép lược làm rơi phủ định, số, từ chỉ quan hệ hoặc cắt mã ghép.
2. Câu có nhiều đích, từ lặp hoặc thêm từ bị biến thành luật chắc chắn.
3. Nhầm “má” (bộ phận mặt) với “mẹ”, hoặc trả về mã đã cách ly.
4. Mất tay, nhầm bên, nhận tay giả hoặc gửi ảnh khi chạm má.
5. Slide mất nội dung khi ngoại tuyến/in hoặc gọi gợi ý từ đơn là dịch câu.

### Task 1: Đối chiếu và luật

**Files:** `vsl/corpus.py`, `vsl/grammar.py`, `tests/test_corpus.py`.
**Interfaces:** nhận hai dãy dòng và hàm phân tích; xuất báo cáo nhóm biến đổi, số dòng, ứng viên có điều kiện, đối chiếu `Conversion.order` và số khớp.

- [ ] Kiểm kê các cây thật; chạy `.venv/bin/python -m unittest tests.test_corpus` thấy thiếu nhóm xử lý danh ngữ, câu định danh và số lượng; kiểm cả phủ định, lặp, nhiều đích.
- [ ] Cài phép phân loại và luật có bằng chứng, tránh học thuộc câu. Kiểm các ca mới và các phép biến đổi của 10.000 câu so với mốc gốc, xem từng hồi quy.
- [ ] Kiểm GitNexus, commit cục bộ, chạy `.venv/bin/python -m unittest -b tests.test_corpus tests.test_grammar tests.test_grammar_compose` đạt.

### Task 2: Mẹ và webcam

**Files:** `vsl/motion.py`, `tests/test_motion_mother.py`, `local-ui/src/camera.ts`, `local-ui/src/assets/holistic/worker.js`, `tests/hand-replay.cjs` theo kết quả đo.
**Interfaces:** nhận `W02110`/`W02144` từ kho đã kiểm digest, xuất `suggestions` giữ đúng video_id và thống kê số khung thấy tay trong cửa sổ chạm má.

- [ ] Đo worker bằng cùng chuỗi khung, so bộ dò tay riêng, đo đối chứng. Tái hiện chỉ mục không có Mẹ với `.venv/bin/python -m unittest tests.test_motion_mother`.
- [ ] Sửa nhãn theo đúng mã/nghĩa, kiểm điều kiện lọc và gợi ý thật; chỉ chọn thay đổi phát hiện có số đo hỗ trợ. Dựng lại chỉ mục, Docker, kiểm HTTP và `node tests/local-ui.cjs`.
- [ ] Kiểm GitNexus và commit cục bộ; chạy `.venv/bin/python -m unittest discover -b` đạt.

### Task 3: Trình chiếu và bàn giao

**Files:** `docs/vsl-slides.html`, `tests/slides.cjs`.
**Interfaces:** báo cáo corpus và webcam → một HTML tiếng Việt mở qua file://, điều hướng bàn phím, in toàn bộ.

- [ ] Chạy `node tests/slides.cjs` tái hiện thiếu trang trình chiếu, sau đó thực hiện nội dung, nguồn và điều hướng.
- [ ] Kiểm không dùng mạng, không tràn, in đủ trang, phân biệt kết quả với dự kiến; kiểm GitNexus, commit cục bộ và chạy `node tests/slides.cjs` đạt.
- [ ] Rà soát độc lập toàn thay đổi, kiểm lại phần sửa, lưu bằng chứng theo phiên bản và bàn giao.
