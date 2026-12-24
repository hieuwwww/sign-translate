# Phương án B: một fork giao diện, hai thư viện xử lý pose

24/12/2026 · Quyết định tổ chức mã nguồn và đề xuất mốc tích hợp đầu tiên

## Mục tiêu

Từ một bản clone sạch của `sign-translate`, người phát triển phải lấy được đúng mã giao diện, cài đúng thư viện và xem được một câu ký hiệu Thái Nguyên ở dạng khung xương. Tránh lặp lại sự cố trước đây: Git ghi ba mã commit nhưng thiếu `.gitmodules` và không tìm lại được hai bản tùy chỉnh (xem [khảo sát](../../research/vie-vsl.md)).

**Đã chọn:** phương án B dưới đây, áp dụng cho mã nguồn. Chiến lược dữ liệu vẫn là [kết hợp từ điển và câu ký liền](2026-12-24-vsl-north-design.md).

| Phương án | Đánh đổi |
|---|---|
| A. Fork cả ba kho | Sửa được mọi thuật toán, nhưng phải duy trì thêm hai bản sao khi chưa cần thay mã Python. |
| **B. Chỉ fork giao diện** | Tùy chỉnh được ứng dụng. Repo chính giữ logic VSL, cấu hình và các phiên bản đã thử cùng nhau. Phải kiểm tra tương thích khi nâng thư viện. |
| C. Chép cả ba vào repo chính | Một nơi để sửa nhưng khó đối chiếu và cập nhật từng phần từ dự án gốc. |

## Cách quản lý mã và phiên bản

- `hieuwwww/sign-translate` giữ `vsl/`, kiểm thử, tài liệu, Docker Compose, tệp khóa và phần kết nối thư viện. Tiếp tục chạy CLI hiện có bằng Python 3.10+ và FFmpeg, không bắt buộc cài MediaPipe khi chỉ xuất MP4.
- Dùng fork đã tồn tại `hieuwwww/sign-translate-ui` của `sign/translate`.[51] Ghi đúng **một** submodule `frontend/` với URL HTTPS trong `.gitmodules`. Ghim `928d49ffe223fccedca64162851d4951b9152ecc`, đã kiểm tra bằng `git ls-remote` trên fork. Khi sửa UI sau này, chỉ nâng con trỏ ở repo chính sau khi commit UI đã có trên một nhánh bền vững của fork và clone sạch lấy được. Không dùng `--remote` trong quy trình dựng.
- Gỡ ba gitlink cũ `translate/`, `pose/`, `spoken-to-signed-translation/` sau khi xác nhận chúng vẫn trống. Có checkout hoặc dữ liệu mới thì dừng và báo đường dẫn. Cập nhật `pose.code-workspace`, Compose, [DOCKER.md](../../../DOCKER.md) và [README](../../../README.md). Giữ lịch sử khảo sát, `VSL-DIC/` và dữ liệu trên máy.
- Ứng viên để khóa bằng `pyproject.toml` và `uv.lock`: Python 3.11 trên Linux x86-64, `pose-format[mediapipe]==0.15.0` và `spoken-to-signed` từ `sign-language-processing/spoken-to-signed-translation` tại `293490b751046de3628ae4fad801a1c7e8c84246`. Backend yêu cầu Python ≥3.11 và `pose-format` ≥0.15.0; extra MediaPipe đặt giới hạn `<0.10.30`.[40][52][60] Chỉ chốt sau khi đồng bộ môi trường sạch, chạy được trích xuất và ghép thật. Nếu không tương thích, ghi lý do và phiên bản thay thế đã thử, không tự theo `main` hay `latest`.

## Mốc đầu đề xuất: kiểm chứng cả ba thành phần

```text
CLI tra “Mắt tôi bị đau.” → dòng 316 → 3 MP4 của S010
    → pose-format + MediaPipe → 3 pose → spoken-to-signed → một tệp .pose
    → kéo tệp vào giao diện Sign Translate trên localhost → xem khung xương
```

1. **Dựng bằng Docker Compose.** Thay các đường dẫn build cũ đã mất bằng hai thành phần: `frontend` chạy trên `127.0.0.1:8080` và `vsl` chạy từng lệnh Python. Dùng cấu hình build của repo chính, không cần sửa hay đẩy mã lên fork ở mốc này. Dùng `npm ci` với lockfile của fork, `uv sync --locked` với lockfile repo chính. Lockfile npm có URL Git SSH; chỉ ở môi trường build chuyển các URL GitHub công khai đó sang HTTPS, giữ nguyên SHA.[57] Phục vụ đúng đường dẫn `/sign/translate/` của app.[58] Loại `.vsl/`, `.git/` và dữ liệu ngoài nguồn cần thiết khỏi ngữ cảnh build; chỉ gắn dữ liệu vào tác vụ Python khi chạy.
2. **Dùng một câu thật để kiểm tra.** Dùng lại [tra cứu](../../../vsl/catalog.py) và [kiểm tra bộ đệm](../../../vsl/assets.py) của CLI. Từ kết quả `preview` của “Mắt tôi bị đau.”, lấy đúng ba clip `MẮT TÔI ĐAU` ở `S010/front`. Trích pose từng clip, kiểm tra đọc lại, số khung > 0, tốc độ hợp lệ, tọa độ hữu hạn ở các điểm có độ tin cậy dương và có phát hiện bàn tay. Dùng trực tiếp `concatenate_poses` của thư viện trên ba pose đã chọn vì đường tra cứu mặc định có thể bỏ qua một nhãn bị thiếu.[53][56] Không phát hành kết quả nếu một đầu vào không đạt.
3. **Xem thử.** Ghi `.pose` và thông tin nguồn dưới `.vsl/`, gồm trạng thái `preview`, ID, nhãn, người ký, ghi công, phiên bản và phép biến đổi. Không ghi đè hay để lại kết quả dở dang. App desktop nhận tệp `.pose` kéo thả và có chế độ xem khung xương.[64][66][70] Đối chiếu với MP4 gốc; vùng mặt mờ ở `MẮT` vẫn là giới hạn, không đánh đồng kiểm tra kỹ thuật với duyệt nghĩa.

**Ranh giới:** bản UI gốc lấy URL pose trên cloud và gọi dịch SignWriting riêng.[46][48] Mốc này kiểm chứng bằng tệp cục bộ, không nhập câu mẫu vào dịch vụ từ xa. Mốc tiếp theo mới nối ô nhập với API VSL cục bộ và mở rộng sang toàn bộ 94 clip. Chưa huấn luyện mô hình hoặc phục dựng VnCoreNLP. Phần giao diện tiếp tục tuân theo giấy phép của fork.[50]

## Nghiệm thu

- Clone đệ quy từ commit repo chính đã tạo **trên máy**, không dựa vào `.git/modules` sẵn có; chỉ có `frontend/`, khớp SHA trên fork. Hướng dẫn ghi rõ cần mạng khi lấy mã, cài gói và chuẩn bị dữ liệu lần đầu.
- Môi trường trống dựng được cả hai thành phần; không cần khóa SSH cá nhân. `docker compose config` hợp lệ, giao diện mở được trong trình duyệt. Ghi lại lệnh và phiên bản chạy thành công.
- Với bộ đệm hợp lệ, thực hiện trích và ghép câu mẫu mà không cần mạng, đọc lại pose và thấy chuyển động trên viewer. Nếu thiếu clip, không thấy tay hoặc pose hỏng, báo rõ nhãn lỗi thay vì ghép câu ngắn hơn. Kiểm tra cả tình huống chạy lại khi tệp đích đã tồn tại.
- Kiểm thử CLI cũ vẫn đạt, hai ví dụ MP4 cũ vẫn tra được, chỉ tệp nguồn và cấu hình dự kiến xuất hiện trong Git. Không cần push repo chính hoặc thay đổi fork để nghiệm thu.

Người triển khai chọn cách đặt lệnh kiểm tra, nơi đặt Dockerfile, phiên bản chi tiết của công cụ build, cách lưu tệp tạm và cách kiểm chứng trên trình duyệt. Mọi thay đổi phiên bản sau này phải đi kèm kiểm tra lại câu mẫu từ môi trường sạch.

## Sources

[40] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/293490b751046de3628ae4fad801a1c7e8c84246/pyproject.toml
[46] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/modules/translate/translate.service.ts
[48] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/modules/translate/translate.state.ts
[50] https://raw.githubusercontent.com/sign/translate/928d49ffe223fccedca64162851d4951b9152ecc/LICENSE.md
[51] https://github.com/hieuwwww/sign-translate-ui
[52] https://raw.githubusercontent.com/sign-language-processing/pose/5119d5aed321f32f0ce952949ca5f187438e5248/src/python/pyproject.toml
[53] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/293490b751046de3628ae4fad801a1c7e8c84246/spoken_to_signed/gloss_to_pose/lookup/lookup.py
[56] https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/293490b751046de3628ae4fad801a1c7e8c84246/spoken_to_signed/gloss_to_pose/concatenate.py
[57] https://raw.githubusercontent.com/hieuwwww/sign-translate-ui/928d49ffe223fccedca64162851d4951b9152ecc/package-lock.json
[58] https://raw.githubusercontent.com/hieuwwww/sign-translate-ui/928d49ffe223fccedca64162851d4951b9152ecc/base-path.json
[60] https://pypi.org/pypi/pose-format/0.15.0/json
[64] https://raw.githubusercontent.com/hieuwwww/sign-translate-ui/928d49ffe223fccedca64162851d4951b9152ecc/src/app/pages/translate/drop-pose-file/drop-pose-file.component.ts
[66] https://raw.githubusercontent.com/hieuwwww/sign-translate-ui/928d49ffe223fccedca64162851d4951b9152ecc/src/app/pages/translate/spoken-to-signed/signed-language-output/signed-language-output.component.html
[70] https://raw.githubusercontent.com/hieuwwww/sign-translate-ui/928d49ffe223fccedca64162851d4951b9152ecc/src/app/pages/translate/translate-desktop/translate-desktop.component.html
