# B2 — Nhập tiếng Việt và xem ký hiệu miền Bắc ngay trên máy

24/12/2026 · Phương án A · Tiếp theo [B1](2026-12-24-vsl-workspace-design.md)

## Kết quả người dùng cần

Mở `http://127.0.0.1:8080/sign/translate/`, nhập “Mắt tôi bị đau.”, nhận `MẮT → TÔI → ĐAU` và xem khung xương chuyển động ngay trong app. Có thể tra cả một ký hiệu như “mắt” hoặc “bác sĩ”. Giao diện tiếng Việt chỉ có chiều **Tiếng Việt → Ký hiệu miền Bắc (Thái Nguyên)**. Không cần tạo, tìm rồi kéo tệp cho từng câu. Vẫn xem được tệp `.pose` cục bộ từ B1.

Lỗi cũ: [dịch vụ Angular](../../../frontend/src/app/modules/translate/translate.service.ts) ghép URL Cloud Function kể cả khi chọn tiếng Việt. [Compose B1](../../../docker-compose.yml) chỉ có nginx và CLI. CSP chặn cloud; đổi ngôn ngữ hoặc mở CSP không tạo ra từ điển VSL.

## Hai cách tích hợp

| Cách | Đánh đổi |
|---|---|
| **A. Đã chọn: FastAPI trong repo chính** | Dùng lại `vsl/catalog.py`, `vsl/pose.py` và thư viện đã khóa. Giữ kiểm tra đủ nhãn, thứ tự, người ký và truy nguyên. Ta quản lý hợp đồng HTTP và vòng đời cache. |
| B. Chạy thêm server gốc | Có `/gloss-to-pose`, cần chuyển dữ liệu sang `LEXICON_PATH` hoặc SQL và kiểm lại độ phủ vì [lookup_sequence](https://github.com/sign-language-processing/spoken-to-signed-translation/blob/293490b751046de3628ae4fad801a1c7e8c84246/spoken_to_signed/gloss_to_pose/lookup/lookup.py) có thể bỏ qua nhãn thiếu. `/senses-to-gloss` chỉ nhận `en → ase`, vẫn phải tự xử lý tiếng Việt. |

## Phạm vi và quy tắc dữ liệu

- Tra nguyên câu bằng `catalog.key` và `catalog.lookup` trước. Giữ dấu, phủ định, `?` và `!`; không làm mất nhãn lặp hoặc thay người ký. Kết quả `blocked` (kể cả dòng 4202) và `ambiguous` dừng tại đó. Nguồn hiện tại: 178 dòng, 159 khóa, 158 khóa được phép xem thử, một khóa bị cách ly vì lệch nghĩa dù có MP4. B2 chỉ phục vụ mẫu rời Thái Nguyên, không nạp bản tin.
- Chỉ khi `not_found` mới so **toàn bộ** đầu vào với một trong 84 nhãn. Chấp nhận `bác sĩ` hoặc `BÁC_SĨ`. Có 94 cặp người ký/nhãn khác nhau: 81 của `S010`, 13 của `S010_1`. Với 10 nhãn chung, đề xuất dùng `S010` khi tra riêng; chỉ chọn `S010_1` nếu nhãn chỉ có ở đó. Mất tệp đã chọn thì báo thiếu, không đổi người âm thầm. Ví dụ “Cái nào là của bạn?” giữ `CÁI → BẠN` của `S010_1`.
- Câu lạ kể cả chứa các từ đã biết phải báo chưa có mẫu. B2 không ghép tùy tiện theo thứ tự tiếng Việt, huấn luyện mô hình hoặc nhận dạng chiều ngược. Mọi kết quả là **bản xem thử**, chưa được duyệt nghĩa và có thể thiếu nét mặt. Ghi công theo `video.VISIGN_CREDIT`. Không dùng mã `vsl` của danh mục upstream (Venezuela) hay đồng nhất Thái Nguyên với Hà Nội.

### Quyết định kỹ thuật đề xuất sau rà soát

- **Chỉ cần MP4 khi tạo hoặc sửa từ điển.** `prepare-poses` kiểm MP4 với danh mục ViSign đã ghim trước khi trích. Để tra cứu, API chỉ cần `Vie10k.txt` đúng phiên bản, bảng ánh xạ đi kèm mã và `.vsl/lexicon/` có chỉ mục hợp lệ. Đối chiếu từng mục với vùng, người ký, nhãn, đường dẫn thành viên trong bản ViSign đã ghim, phiên bản bộ trích và mã kiểm tra pose. Như vậy có thể phục vụ ngoại tuyến từ bản đã chuẩn bị mà không phải quét lại video. CLI B1 vẫn kiểm tra MP4 khi dùng chúng.
- **Tra nghĩa trước, kiểm tệp sau.** Lập danh sách câu từ ánh xạ đầy đủ và quy tắc cách ly của `catalog`, độc lập với tệp còn trên đĩa. Trả `409` cho câu bị cách ly hoặc có nhiều cách ký chưa phân giải. Với kết quả đã chọn, nếu thiếu một pose, trả `503` kèm người ký và nhãn lỗi. Không để lỗi tệp biến thành `409`, làm mất phương án cạnh tranh hoặc kích hoạt tra nhãn thay thế.
- **Cùng một tiêu chuẩn cho từ và câu.** Kể cả khi chỉ có một ký hiệu, dùng các bước kiểm vùng tay, giới hạn thời lượng, ghép, căn khung và đọc lại của [B1](../../../vsl/pose.py). Pose đọc được nhưng không đủ khung tay ở giữa động tác không được phát dưới dạng bản dịch. Cách này tránh hiện một chuyển động thiếu phần mang nghĩa. Tệp `.pose` người dùng tự mở là chế độ xem tệp riêng.

## Đường chạy đề xuất

1. **Chuẩn bị một lần.** Sau `vsl prepare`, lệnh `vsl prepare-poses --data .vsl` chạy ngoại tuyến trên 94 MP4 theo `assets.sequences()` và `assets.inventory()`. Dùng bộ trích và kiểm tra B1. Lưu pose từng clip dưới `.vsl/lexicon/` theo vùng, người ký, nhãn; ràng buộc với nội dung nguồn, phiên bản bộ trích và checksum kết quả. Ghi qua tệp tạm, chạy lại chỉ làm mục thiếu, hỏng hay lỗi thời. Lỗi một mục phải báo nhãn và người ký, cho phép tiếp tục chuẩn bị mục khác, trả mã khác 0. Phân biệt số tệp đọc được và số mẫu đủ điều kiện ghép. Không hạ ngưỡng kiểm tra để đạt số lượng.
2. **Chạy trên máy.** Thêm `api` dùng cùng môi trường Python 3.11 khóa bằng uv, mount dữ liệu chỉ đọc; `vsl` tiếp tục chạy lệnh ghi và CLI cũ vẫn dùng được khi không cài gói pose/API. Chỉ nginx mở `127.0.0.1:8080`, proxy `/api/` qua mạng Compose riêng, không fallback thành HTML. Chuẩn bị dữ liệu trước khi khởi động API; nạp lại chỉ mục khi khởi động lại. Dữ liệu và cache không nằm trong image/Git.
3. **Dịch.** `POST /api/translate` nhận JSON `{"text":"Mắt tôi bị đau."}` (1–500 ký tự, chặn toàn khoảng trắng, không nhận đường dẫn hay ngôn ngữ tùy ý). Chọn đúng danh sách pose cục bộ. Đọc bản độc lập cho mỗi lần xuất hiện của một nhãn vì thư viện biến đổi dữ liệu. Ghép theo logic B1, kiểm khung và đọc lại trước khi trả về; không gọi MediaPipe, tải mạng hay ghi nội dung truy vấn ra đĩa trong mỗi yêu cầu. Không dùng chuyển hướng `stdout` toàn tiến trình trong API.
4. **Kết quả.** Đề xuất trả `200 application/pose` cùng `X-VSL-Metadata` là JSON ASCII có escape Unicode: `status=preview`, `kind` (`sentence` hoặc `label`), `region`, `ids` (rỗng khi tra nhãn), `signer`, `labels`, `frames`, `fps`, ghi công. Không đưa đường dẫn nội bộ vào HTTP. Lỗi JSON có mã và lời giải thích tiếng Việt: `422` sai đầu vào, `404 not_found`, `409 blocked/ambiguous`, `503` thiếu/hỏng dữ liệu hoặc không thể ghép. Không trả một phần câu. `GET /api/health` báo trạng thái chuẩn bị và số clip dùng được. Giữ cho các câu đủ dữ liệu hoạt động khi một clip khác lỗi.

## App cục bộ

Giữ bố cục nhập và xem của fork, áp dụng cho cả desktop và điện thoại. Phần tùy chỉnh Angular nằm trong repo chính, được đưa vào cây nguồn của fork khi build bản local. Dùng chủ đề, phiên bản và `pose-viewer` đã kiểm của fork. Cách này cho phép clone đệ quy và build lại khi chưa công bố thay đổi trên fork. Không nâng gitlink lên commit chỉ có trên máy. Không push trong mốc cục bộ này.

```text
Tiếng Việt                   →   Ký hiệu miền Bắc (Thái Nguyên)
Mắt tôi bị đau.                  [Khung xương, phát / tạm dừng]
[Xóa]  [Dịch]                    MẮT → TÔI → ĐAU
Thử: Tôi không biết.             Bản xem thử · S010
```

Cho phép nhập trực tiếp hoặc chọn câu mẫu, nhấn **Dịch** để tra. Khi đổi nội dung, hủy kết quả cũ; yêu cầu trả về muộn không được hiện đè lên câu mới. Giữ câu đã nhập và báo lỗi ngay trong trang khi không có mẫu, thiếu dữ liệu, lỗi kết nối hoặc không phát được. Dùng được bằng bàn phím, thông báo lỗi cho trình đọc màn hình khi gửi, không báo liên tục lúc gõ. Giải phóng URL `blob:` khi thay kết quả. Xem tệp riêng trong trình duyệt không gửi tệp cho API.

Không có bộ chọn ngôn ngữ nước ngoài, đổi chiều, mic, SignWriting, reCAPTCHA, analytics hoặc gọi cloud trong luồng local. Giữ CSP, gỡ nguồn tải ngoài gồm cả Google Fonts. Bản local không đăng ký service worker mới; nginx trả đúng `404` cho `ngsw.json` cũ để worker B1 tự hủy đăng ký thay vì đọc HTML. Kiểm cả trình duyệt từng mở B1.

## Điều kiện kiểm nhận

- Kiểm thử CLI cũ, resolver, cache, API (cả truy vấn liên tiếp, đồng thời, Unicode, câu lặp nhãn, lỗi giữa câu và metadata). Dùng dữ liệu tạm khi thử hỏng/mất tệp. Kiểm tra nguyên vẹn cặp tệp B1.
- Chạy trích thật với 94 clip; chạy lại và xác nhận tái dùng. Đo độ phủ thực tế trên 158 câu và 84 nhãn, liệt kê riêng lỗi nếu có, không suy số pose đạt từ số MP4. Ba khóa “lạnh”, “làm ơn”, “có” trùng cả hai tập: kiểm ưu tiên câu và báo riêng độ phủ từ điển, không cộng trùng. Kiểm tra không đổi thứ tự, vùng hay người ký.
- Khởi động API từ bản sao đã chuẩn bị không kèm MP4. Thử thiếu pose `TÔI` trong “Mắt tôi bị đau.”: trả `503` dù có `TÔI` của người ký khác. Câu không liên quan vẫn chạy. Dòng 4202 vẫn trả `409`. Pose thiếu khung tay ở vùng ký phải bị từ chối cả khi tra một nhãn và khi ghép câu.
- Dựng Compose từ mã được quản lý phiên bản. Trình duyệt chặn mạng ngoài: nhập trực tiếp ba câu B1/B2 và một nhãn, thấy chuyển động thật; thử câu chưa biết, lỗi API, thay câu nhanh, xóa, mở tệp, tải lại và màn hình nhỏ. Xác nhận `POST` cùng origin, không gọi dịch vụ ngoài. Tài liệu có lệnh chạy từ clone sạch và phục hồi khi thiếu cache.

Người triển khai quyết định chi tiết lưu chỉ mục, thư viện kiểm thử, tổ chức component và giới hạn tài nguyên. Nếu một clip thật không đủ dữ liệu tay thì ghi rõ giới hạn thay vì gán nhãn cho chuyển động khác.
