# Nhận một lượt ký từ video và bỏ phần nghỉ

Người dùng cần mở bản quay WebM, hiểu vì sao các từ có tay gần mặt lẫn nhau và tránh ký hiệu thừa khi chuẩn bị hoặc thả tay. Một người ký chính, một từ hoặc một câu mỗi lượt. Giữ quyền tự quyết kỹ thuật theo kết quả thử cục bộ.

**Đầu vào.** Dùng bộ giải mã video sẵn có trong trình duyệt cho MP4, WebM và các định dạng video khác khi được hỗ trợ. Không buộc đổi đuôi, không tải video lên, không thêm bộ chuyển mã. Kiểm tra có hình, thời lượng hữu hạn, tối đa 100 MiB, 0,3–8 giây cho từ hoặc 0,5–16 giây cho câu. Thông báo tiếng Việt khi không giải mã được. Giữ một khung đang xử lý, quyền hủy, xem lại và dọn tài nguyên.

**Ranh giới.** Cắt theo bằng chứng từng tay thay vì chặt một số giây cố định hoặc coi mọi đoạn đứng im là nghỉ. Loại tay hạ thấp, nhận nhầm đơn lẻ ở hai biên và tư thế nghỉ thấp kéo dài. Bảo toàn cử động ngón, tư thế giơ tay giữ yên, khoảng ngừng giữa câu, thời gian gốc và ranh giới mất khung. Áp dụng cùng tiêu chuẩn cho trích kho, bản nháp và truy vấn. Không suy diễn dấu khi chỉ có tay buông thõng. Lập lại chỉ mục từ pose đã kiểm; báo rõ mẫu thiếu.

**Xếp hạng.** Thử giảm ảnh hưởng đoạn đưa tay lên/hạ xuống và so hướng tương đối giữa các ngón. Giữ chuẩn từ chối dựa trên toàn quỹ đạo, số quan sát chung và đối chứng câu. Không dùng nhãn, tên tệp, thời điểm cụ thể hay video người dùng làm mẫu. Cả “má” (phần mặt) và “mẹ” (cách gọi má) vẫn độc lập. Báo thứ hạng thực tế và các khác biệt quan sát được, không coi điểm là xác suất hoặc phán quyết đúng sai VSL.
