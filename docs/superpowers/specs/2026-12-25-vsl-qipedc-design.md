# B3 — Tra QIPEDC và xem chậm ký hiệu

25/12/2026 · Tiếp theo [B2](2026-12-24-vsl-local-api-design.md) ở `3adc8c6` · Đề xuất để duyệt

## Người dùng cần gì?

Người dùng chọn **C**: tra được cả mẫu QIPEDC có mã B và mẫu không ghi vùng ngay trong lúc chờ phản hồi về dữ liệu. Ví dụ hiện chạy quá nhanh để nhìn tay. Cần điều chỉnh tốc độ ngay trên giao diện, kể cả khi đang phát.

Đề xuất cho lần này: nhập **ông bà** hoặc **cấp cứu**, bấm **Dịch**, đọc nghĩa nếu có rồi chọn xem video gốc có cả người ký. Với **Mắt tôi bị đau.**, xem chậm bản ghép trên máy. Không lấy một phần clip “ông bà” thay cho “ông” hoặc “bà”. Kết quả tra từ điển không phải bản dịch cả câu đã thẩm định.

## Các phương án

| Phạm vi | Đánh đổi |
|---|---|
| A. Chỉ một tiếng, mã B | 68 mục chữ thông thường, bỏ cả các đơn vị nghĩa như “kiểm tra”.[2] |
| B. Tất cả mã B | 534 mã, gồm cả nhiều tiếng, bỏ qua “cấp cứu”.[2] |
| **C. Đã chọn: B và không ghi vùng** | 534 + 2.759 = **3.293 mã, 3.275 nhãn** sau chuẩn hóa. Cần hiện rõ vùng và các biến thể.[1][2] |

QIPEDC mô tả việc thu thập từ ba miền, chưa thấy quy ước xác nhận mọi mẫu không hậu tố đều dùng chung toàn quốc.[3]

Có 10 nhãn vừa có mã B vừa có mã không hậu tố, ví dụ “đặc biệt”.[2][5][6] Cho tra cả hai, xếp B trước; không gán mã không hậu tố là Thái Nguyên hay toàn quốc.

**Lựa chọn kỹ thuật đề xuất:** phát video gốc ngay trong khung kết quả khi người dùng chủ động bấm xem. Chỉ mở liên kết ngoài sẽ mất bộ chỉnh tốc độ chung. Tải và trích pose hàng loạt cần có quyền và phải kiểm riêng chất lượng tay, mặt, thời lượng. B3 chưa làm bước đó, chưa dùng kho pose bên thứ ba hay trộn người ký vào câu ViSign. Không nhúng website bên ngoài.

## Từ điển cục bộ

- `python3 -m vsl prepare-qipedc --data .vsl` lấy danh mục một lần bằng `POST /dictionary/getAll` với `group=20&text=` như trang tra cứu.[1][2][15] Chỉ chuẩn bị siêu dữ liệu. Không cần gói pose, không tải ảnh hoặc MP4. Lệnh có thể nhận bản JSON gốc trên máy để chuẩn bị ngoại tuyến. Giữ các tệp nghiên cứu Excel và CSV độc lập.
- Ghim bản 25/12/2026 theo nội dung: lấy các bộ `(_id, word, description, tl, type)` của cả 4.362 dòng, sắp theo ID duy nhất, mã hóa JSON UTF-8 không escape Unicode, không thêm khoảng trắng. SHA-256 `2d96e436e8e3e290542793ebfbbc657decc014b6c8a59057c4ee89e83a8a50ec`. Kiểm kiểu, ID, trùng, thiếu và bản ghim trước khi thay tệp nguyên tử dưới `.vsl/qipedc/`. Ví dụ `D03671`, `W004151` dài hơn đa số mã.[2] Nguồn đổi hoặc lỗi thì báo rõ, giữ bản cũ. Không commit dữ liệu hoặc đưa vào image.
- API đọc và kiểm lại danh mục khi khởi động. Sau khi chuẩn bị, chạy `docker compose restart api`. Chỉ lập chỉ mục cho mã kết thúc bằng `B` hoặc chữ số. So **toàn bộ** chuỗi sau khi đổi `_` thành khoảng trắng rồi dùng `catalog.key`. Giữ dấu tiếng Việt, phủ định, `?`, `!`, số và chữ cái; không xóa phần chú thích như “cao (nhà)”. Từ, cụm và câu có sẵn đều tra nguyên mục. Không tách từ để dịch câu lạ.
- Bản ghim có 3.257 nhãn một kết quả và 18 nhãn hai kết quả. Với cùng ưu tiên vùng, sắp theo ID, hiển thị từng mã để người xem chọn, kể cả hai mã B của “thương yêu”. Hiện nghĩa gốc nếu có, không tự suy nghĩa khi trống. Trong 3.275 nhãn có 20 nhãn trùng chữ với B2, nên có 3.255 nhãn tra thêm, không tính là pose mới.[2]

## Luồng tra cứu

1. Giữ `POST /api/translate` và `GET /api/health` của B2. Kết quả câu dùng đúng thứ tự, người ký và nguồn cục bộ. Lỗi `409`, `422`, `503`, lỗi kết nối và lỗi giải mã không kích hoạt nguồn thay thế. Dòng 4202 vẫn bị chặn.
2. Chỉ sau `404 not_found` hoặc `200` với `kind=label`, giao diện gọi `POST /api/dictionary` cùng máy với cùng JSON `{"text":"..."}`. Khi có pose, hiển thị ngay, không chờ từ điển. Không gọi khi mở tệp, gõ chữ hoặc đổi tốc độ. Một lần sửa chữ, xóa, chọn ví dụ, mở tệp hoặc gửi lại phải hủy mọi công việc của lần trước, kể cả khi đã nhận xong pose.
3. Đề xuất `POST /api/dictionary[/]` dùng lại kiểm tra đầu vào B2. Trả JSON `200` gồm `source: "QIPEDC"` và `entries` (có thể rỗng); mỗi mục có `id`, `word`, `description`, `tl`, `type`, `region` (`B` hoặc `null`). Không trả đường dẫn trên máy. `422` cho sai đầu vào, `503` riêng khi chưa chuẩn bị hoặc hỏng chỉ mục; `Cache-Control: no-store`. Dịch vụ đọc từ đĩa, không gửi câu tra ra ngoài. Lỗi từ điển không làm mất pose B2. Nếu B2 không có mẫu, phân biệt “chưa có mẫu” với “không tra được QIPEDC” và nêu cách khắc phục.
4. Hiện tất cả lựa chọn QIPEDC khớp chữ. Khi cùng có pose ViSign, cho phép chuyển sang video rồi quay về pose mà không gửi lại câu. Mỗi lúc chỉ một nguồn phát. Đầu đề kết quả QIPEDC ghi **Từ điển QIPEDC**; vùng từng mục **Miền Bắc (mã B)** hoặc **Không ghi vùng**. Chỉ bản ViSign mang nhãn Thái Nguyên và ghi công ViSign. Tệp riêng giữ nhãn “Tệp trên máy”.

## Xem mẫu và điều chỉnh tốc độ

```text
Mắt tôi bị đau.   →  MẮT → TÔI → ĐAU       Tốc độ [0,75× ▾]  [Tạm dừng]
                     Bản xem thử · S010

cấp cứu          →  Từ điển QIPEDC · W00432 · Không ghi vùng
                     Cứu chữa gấp để thoát khỏi tình trạng nguy kịch.
                     [Xem video QIPEDC]  Cần mạng
```

- Dùng bố cục Angular `local-ui/` hiện có. Bổ sung ví dụ “ông bà”, “cấp cứu” để thử khi đã có danh mục. Chỉ sau thao tác **Xem video QIPEDC**, tạo trình phát `<video playsinline>` và gán `https://qipedc.moet.gov.vn/videos/{id}.mp4` từ mã hợp lệ theo mẫu của nguồn.[15][16][17] Không tự tải trước, lưu kho, gửi câu, tải ảnh ngoài hoặc proxy qua API. Mở đúng đường dẫn video trong `media-src` của nginx, giữ các nguồn khác như B2. Mất mạng, lỗi giải mã hoặc chờ quá lâu: giữ chữ, nghĩa và các lựa chọn, cho thử lại hoặc mở video tại nguồn. Dừng và bỏ nguồn cũ khi đổi kết quả; bỏ qua sự kiện đến muộn.
- Đề xuất bộ chọn có nhãn **Tốc độ** cạnh **Phát / Tạm dừng**: `0,25×`, `0,5×`, `0,75×` (mặc định), `1×`, `1,25×`, `1,5×`. Dùng `playbackRate` cho `pose-viewer` đã ghim và video.[4] Áp dụng từ trước lần phát đầu tiên và đổi tại vị trí đang xem, kể cả khi tạm dừng. Không tạo lại pose, đổi FPS, cắt bớt chuyển động hay phát lại từ đầu để đổi tốc độ. Video gốc không qua giới hạn 0,8 giây của bước ghép B2.
- Nhớ mức chọn giữa các câu, tệp `.pose`, video và lần tải lại trên cùng trình duyệt. Chỉ lưu tốc độ; bỏ qua giá trị lạ hoặc bộ nhớ bị chặn. Tôn trọng giảm chuyển động: không tự phát khi có kết quả, cho phát bằng thao tác rõ ràng. Dùng được bàn phím, thấy tiêu điểm, không tràn ngang ở 320 px, hỗ trợ sáng/tối. Tên dài và hai kết quả không che khung ký.

## Kiểm nhận

- Kiểm bộ nạp bằng mẫu nhỏ, bản ghim thật và lỗi dữ liệu; xác nhận đủ số mã, nhãn và tất cả biến thể. Tra `ÔNG_BÀ`, `cấp cứu`, `đặc biệt`, `thương yêu`, `mệt không?`, `bạn yêu tôi`, `xin lỗi`. So với `ông`, `bà`, `mệt không`, `con rùa` (chỉ N), câu chứa một cụm đã biết. Kiểm lại 239 đầu vào B2 và `409` cho dòng 4202.
- Trong Chromium: đo tiến độ phát thật ở các tốc độ với “Mắt tôi bị đau.”, tạm dừng rồi đổi tốc độ, đổi nguồn, mở tệp, tải lại, giảm chuyển động. Kiểm màn hình nhỏ, bàn phím, lỗi và phản hồi cũ. Xác nhận không có yêu cầu ra ngoài trước khi bấm xem. Dùng video kiểm thử cục bộ thay mạng trong bộ kiểm tự động; thử riêng một mẫu B và một mẫu không hậu tố từ nguồn thật. Không suy ra tất cả video đều hoạt động từ số dòng danh mục.
- Cập nhật hướng dẫn chạy Docker và CLI, ghi rõ phần nào cần mạng và cách phục hồi khi chưa có danh mục. Cài đặt trên nhánh cục bộ kế tiếp B2, dùng phiên bản frontend và gitlink hiện có. Chi tiết tổ chức tệp, bộ nhớ, mã kiểm thử và xử lý vòng đời trình phát do người triển khai chọn.

### Mẫu để đối chiếu vùng khi kiểm thử

- “Đặc biệt”: cả bốn mã cùng tồn tại; loại `W01122N` và `W01122T`, ảnh ghi tương ứng miền Nam và miền Trung.[7][8]
- Hai mã được chọn `W01122B` và `W01122` có URL video riêng, trả HTTP 206 khi đọc 64 byte đầu ngày 25/12.[18][19]
- “Thường xuyên”: `D0156` và `D0156B` minh họa khác biệt giữa ảnh không ghi vùng và ảnh ghi miền Bắc.[9][10]
- “Chiếu”: cùng cách phân biệt với `W00598` và `W00598B`.[11][12]
- “Cấp cứu” và “điện thoại”: ảnh không ghi vùng.[13][14]

## Sources

[1] https://qipedc.moet.gov.vn/dictionary
[2] https://qipedc.moet.gov.vn/dictionary/getAll
[3] https://qipedc.moet.gov.vn/slang2
[4] https://unpkg.com/pose-viewer@1.2.0/dist/types/components/pose-viewer/pose-viewer.d.ts
[5] https://qipedc.moet.gov.vn/thumbs/W01122.png
[6] https://qipedc.moet.gov.vn/thumbs/W01122B.png
[7] https://qipedc.moet.gov.vn/thumbs/W01122N.png
[8] https://qipedc.moet.gov.vn/thumbs/W01122T.png
[9] https://qipedc.moet.gov.vn/thumbs/D0156.png
[10] https://qipedc.moet.gov.vn/thumbs/D0156B.png
[11] https://qipedc.moet.gov.vn/thumbs/W00598.png
[12] https://qipedc.moet.gov.vn/thumbs/W00598B.png
[13] https://qipedc.moet.gov.vn/thumbs/W00432.png
[14] https://qipedc.moet.gov.vn/thumbs/W01208.png
[15] https://qipedc.moet.gov.vn/js/user/viewDictionary.js
[16] https://qipedc.moet.gov.vn/videos/D0151B.mp4
[17] https://qipedc.moet.gov.vn/videos/W00432.mp4
[18] https://qipedc.moet.gov.vn/videos/W01122.mp4
[19] https://qipedc.moet.gov.vn/videos/W01122B.mp4
