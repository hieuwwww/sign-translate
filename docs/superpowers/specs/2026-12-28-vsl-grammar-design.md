# Từ câu tiếng Việt đến các cụm ký hiệu

Người dùng yêu cầu xây lại quy tắc từ luận án Nguyễn Thị Bích Điệp và bật VnCoreNLP cục bộ. Mốc đầu là `26cfe03` (B5). Đích kiểm nhận: nhập `tôi không uống nước` thấy và phát **TÔI → NƯỚC → UỐNG → KHÔNG** theo bảng 3.8, kể cả khi sửa tên đồ uống. Đây là thử nghiệm trật tự ký hiệu, chưa duyệt nghĩa hay biểu cảm ở Thái Nguyên.

## Bằng chứng và phạm vi

- `VSL-DIC/uftai-ve-tai-day30075.pdf`, trang in 47–55: bảng 3.3–3.8, 3.13 và thuật toán Rule-based-MT-VSL. [Liên kết luật trang 53](https://github.com/BichDiep/rules-VSL) trả 404 khi kiểm tra. Từ hai cây đã phân tích trong [corpus ghim](https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/tree/f57558c3fa79ced8a961cba825157c573fd4c74d), bỏ mặt chữ ở lá, gộp cặp cấu trúc trùng, giữ số dòng 1-based, tách cây rỗng, ghi nhận nhiều đích và sai lệch phủ định. Đây là kho **ứng viên** có thể dựng lại, không đồng nhất với 8.025 luật gốc. Dòng 2.873 không đảo tân ngữ, 1.461 mất phủ định. Không suy diễn hoán vị từ cấu trúc mơ hồ.
- Luật chạy dựa trên bảng in, ánh xạ sang [VnCoreNLP 1.2](https://github.com/vncorenlp/VnCoreNLP/tree/62bbc58fe5d113c898eae112656be97dcf50b3a0) thay cho cây VietWS/PARSE. Đếm sau danh từ (giữ số thứ tự), động từ trước phủ định, bổ ngữ trước động từ, từ hỏi cuối, phủ định cuối sau khi đảo bổ ngữ. Giữ cả cụm danh từ và các từ lặp. Chỉ rút gọn theo vai trò xác định như `tên là`, `thì` trước tính từ và `một năm có mấy mùa`; tránh xóa hàng loạt từ bảng 3.3. Giữ từ tình thái, không tự thay từ đồng nghĩa chưa xác nhận. Dùng dòng mẫu của luận án để kiểm tra độc lập với kho pose.
- Chỉ áp dụng nếu một cây căn được với toàn bộ đầu vào và khớp đủ một cấu trúc. Nhiều mệnh đề, câu hỏi có/không chưa rõ, nhiều phủ định, chuỗi động từ nhập nhằng, dấu ngắt ở giữa hoặc phân tích lỗi: giữ nguyên. Không cắt đôi một mã từ điển để ép luật. Nếu thiếu dữ liệu, nêu phần thiếu; có thể xem riêng trật tự dự kiến qua CLI. Không ghi nhật ký câu người dùng.

## Tích hợp

- Tải tệp ghim và kiểm SHA-256 vào `.vsl/` ngoài Git bằng lệnh chuẩn bị. Python 3.11 Linux x86-64, JPype và Java 21 trong môi trường khóa. API nạp một lần khi có đủ mô hình, tối đa 2 GiB heap, tuần tự hóa phân tích. Không tải mạng khi dịch, không mở cổng NLP. Thiếu mô hình vẫn dùng được B5.
- Chỉ tác động nhánh ghép sau kiểm tra cách ly/mơ hồ và tra nguyên mẫu. Dùng vị trí tiếng gốc để đổi thứ tự **chính các pose** đã chọn, giữ nguồn, người ký và mã; chỉ ánh xạ số đếm đã xác định sang mã chữ số tương ứng nếu cần. Tối đa 12 đoạn và 1.800 khung gồm chuyển tiếp. Nhãn phân biệt bản ghép thử với xem từng từ. Kiểm 239 đầu vào cũ, 4202 và Chromium trên kho cục bộ. Chỉ commit cục bộ.

## Trạng ngữ thời gian (29/12)

Với câu đơn có một cụm thời gian rõ nghĩa, người dùng chọn đưa thời gian lên đầu, thay vì giữ vị trí trong câu gốc hay chỉ hỗ trợ cụm đầu câu. `Hôm qua tôi uống nước`, `Tôi hôm qua uống nước` và `Tôi uống nước hôm qua` đều phải phát **HÔM QUA → TÔI → NƯỚC → UỐNG**. Đây là quy ước của dự án; bảng 3.6 chỉ quy định thứ tự chủ ngữ, bổ ngữ và động từ. Giữ nguyên cụm thời gian, áp dụng các bảng 3.4–3.8 lên phần câu còn lại. Không hiểu từ hỏi thời gian, tân ngữ chỉ thời gian hoặc một phần của tên riêng là trạng ngữ. Chấp nhận một dấu phẩy sau cụm thời gian đứng đầu. Các dấu ngắt khác, nhiều mốc thời gian cạnh tranh hoặc nhiều mệnh đề vẫn cần xử lý thận trọng.
