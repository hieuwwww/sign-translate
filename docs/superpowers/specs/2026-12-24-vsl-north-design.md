# Thử nghiệm tra câu tiếng Việt và xem ký hiệu Thái Nguyên

Ngày 24/12/2026 · Thiết kế cho bước đầu của phương án C

## Mục tiêu và phạm vi

Người dùng chọn phiên bản miền Bắc, kết hợp kho có sẵn với câu ký liên tục từ bản tin. Mốc đầu tiên là gõ câu tiếng Việt, biết đang dùng dữ liệu nào và xem video mẫu để người sử dụng ký hiệu miền Bắc đánh giá. Thái Nguyên là địa phương thử nghiệm. Một mẫu ở đây không đại diện cho cả miền Bắc.

Ba đường triển khai được cân nhắc **cho dữ liệu** (khác tên các lựa chọn kiến trúc ở mục 5 của báo cáo):

| Phương án | Lợi ích và đánh đổi |
|---|---|
| A. Chỉ dùng từ điển và pose | Thử sớm, khó đánh giá cách chuyển động giữa các từ trong câu. |
| B. Chỉ dùng bản tin | Có thể thu được câu ký liền nhưng phải đợi quyền và xác nhận biến thể. |
| **C. Kết hợp, người dùng đã chọn** | Có thể kiểm tra câu ngay và ưu tiên bản ký liền sau khi duyệt. Phải phân biệt hai loại kết quả. |

Nguồn người dùng xác nhận là *Thời sự 19h* ngày 22/12/2026.[371]
Trang mô tả cả bản có phiên dịch; liên kết chỉ để nhận diện bản tin khi liên hệ. Điều khoản VTVgo giới hạn việc khai thác dữ liệu từ ứng dụng.[353]
Chỉ dùng bản ghi cục bộ đã có quyền và thông tin người duyệt. Chưa huấn luyện, nhận dạng lời nói, tự tách từ, phục dựng ba dự án con, hay suy diễn gloss cho câu lạ.

## Lát cắt chạy được (đề xuất kỹ thuật)

CLI Python và FFmpeg chạy độc lập tại thư mục gốc. Dùng được ngoại tuyến sau bước chuẩn bị. Giữ dữ liệu tải về, đầu vào riêng và MP4 sinh ra ngoài Git. Người triển khai chọn cách chia mô-đun, tên tùy chọn, định dạng chỉ mục và cách kiểm tra tệp.

1. **Chuẩn bị.** Dùng `docs/research/visign-thai-nguyen.csv` và `Vie10k.txt` tại `f57558c` (số dòng từ 1) để tách 140 chuỗi thành 178 dòng tra cứu kèm câu nguồn.[216][219]
   Chỉ lấy 94 MP4 chính diện cần thiết trong `region_03` từ bản ViSign-v1 đã ghim; giữ chính xác thư mục `S010` hoặc `S010_1` trên cả chuỗi.[113][132]
   Có thể dùng tệp cục bộ đúng phiên bản hoặc tải từng phần đã kiểm tra. Không tải cả ZIP nếu máy chủ bỏ qua yêu cầu tải từng phần. Kiểm tra tính toàn vẹn, tái sử dụng tệp đúng khi chạy lại, báo rõ phần thiếu. Dữ liệu Vie–VSL chỉ dùng nghiên cứu/giáo dục và cần trích dẫn.[220]
2. **Tra cứu.** Chuẩn hóa NFC, chữ hoa/thường, khoảng trắng và dấu chấm kết câu; giữ dấu tiếng Việt, phủ định, nghi vấn, cảm thán, số và dấu câu bên trong câu. Chỉ tra theo câu nguồn đầy đủ. Gộp dòng trùng khi cùng phương án, giữ mọi số dòng. Không bỏ từ, đổi vùng, chọn ngẫu nhiên khi mơ hồ hay tự thay bằng từ gần nghĩa. Cách ly dòng 4202 (câu dài chỉ còn `Không`).[216][217]
3. **Nhánh bản tin.** Bảng cục bộ là nguồn độc lập, có thể thêm câu mới ngoài 178 dòng. Các trường: mã mẫu, nguồn, căn cứ quyền sử dụng nội bộ, địa phương, người ký (mã), câu nguồn, tệp video, mốc lời và mốc ký độc lập tính bằng giây, trạng thái và mã người duyệt. Chỉ một đoạn đúng câu, đúng Thái Nguyên, quyền còn được đánh dấu cho phép, đã duyệt, có tệp và mốc hợp lệ mới được ưu tiên. Mốc ký quyết định điểm cắt. Mẫu chưa đạt xuất hiện trong báo cáo duyệt kèm lý do, không tự học từ transcript. Khi không có đoạn đạt, tiếp tục tra chuỗi rời; nhiều đoạn đạt cùng câu phải báo mơ hồ. Việc cách ly chỉ áp dụng cho bản ghép từ dòng 4202.
4. **Xem thử.** In kết quả có cấu trúc: câu, nguồn, dòng/mã mẫu, vùng, người ký, danh sách nhãn/tệp theo thứ tự hoặc mốc ký và mức kiểm duyệt. Chỉ tạo MP4 không âm thanh khi yêu cầu xem thử và có đầy đủ đầu vào; in rõ cảnh báo với chuỗi rời. Không ghi đè sản phẩm cũ khi gặp lỗi. Ghi công, đường dẫn nguồn, phép biến đổi trong thông tin đi kèm đầu ra; video ghép là mẫu nghiên cứu chưa kiểm duyệt, không được báo như câu đã xác nhận nghĩa.
5. **Kiểm kê.** Xuất bảng hàng đợi xét duyệt theo từng dòng với câu, nhãn, vùng, người ký, tình trạng tệp và lý do chặn. Đếm riêng dòng, chuỗi, tệp hợp lệ, mẫu ký liền khả dụng. Ưu tiên xin thêm ở **cấp nhãn** theo số câu nguồn riêng chỉ thiếu nhãn này (`docs/research/vsl-news-gaps.csv`). Hiển thị số dòng HTV có chứa chữ làm gợi ý tìm mẫu, không coi đó là số ký hiệu đúng. Chưa cần tính lại danh sách những câu chỉ thiếu một nhãn từ toàn bộ cây cú pháp.

## Điều kiện nghiệm thu

- Chạy được từ dữ liệu đã ghim. Tái chạy từ bộ đệm không cần mạng. Đối chiếu số dòng và tệp thực trên máy, không lấy tổng trong thiết kế làm kết quả đo.
- `Mắt tôi bị đau.` → `MẮT TÔI ĐAU` và `Tôi không biết.` → `TÔI BIẾT KHÔNG` theo corpus, có MP4 đọc được và truy được từng nguồn.[216][217][132]
- `Tôi không biết à?` giữ dấu hỏi và liên kết riêng với dòng 5596 dù chuỗi trùng câu kể.[216][219] Câu chưa có, tệp sai, thiếu một clip hay dòng cách ly không được cho ra video rút ngắn.
- Kiểm tra với một đoạn kiểm thử cục bộ có hai cặp mốc khác nhau, cùng các ca thiếu quyền, chưa duyệt, sai vùng và vượt thời lượng. Không dùng tư liệu VTV thật để giả lập kết quả. Nêu rõ số mẫu ký liền thật đã xác nhận.
- Kiểm tra bằng ca tự động và giải mã đầu ra thực. Đánh giá khả năng hiểu câu cần người Điếc sử dụng biến thể tương ứng xem và phản hồi ở bước sau.

## Sources

[113] https://zenodo.org/records/23457803 — ViSign-V1, Hoang Diep Nguyen và cộng sự, CC BY 4.0
[132] https://zenodo.org/api/records/23457803/files/ViSign-v1.zip/content — ViSign-v1.zip, tệp gốc
[216] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt — Câu nguồn tiếng Việt
[217] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k.txt — Văn bản đích
[219] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k_phantich.txt — Cây cú pháp đích
[220] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/README.md — Điều kiện dùng corpus
[353] https://vtvgo.vn/privacy — VTVgo – Điều khoản sử dụng
[371] https://vtvgo.vn/watch/59Fj — VTVgo – Bản tin Thời sự 19h ngày 22/12/2026
