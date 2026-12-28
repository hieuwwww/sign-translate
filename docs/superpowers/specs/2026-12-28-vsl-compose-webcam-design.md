# B5 — Pose theo mã QIPEDC, ghép câu mới và gợi ý từ qua webcam

28/12/2026 · Tiếp theo [B4](2026-12-27-vsl-paired-playback-design.md) ở `89ac1cf` · Thiết kế để duyệt

## Nhu cầu và cách kiểm

Người học cần xem ký hiệu của từng mục QIPEDC ở cả hai dạng, thử câu chưa có mẫu và tự ký trước webcam để tìm từ tiếng Việt. Mốc thử nghiệm vẫn là miền Bắc, Thái Nguyên. Mọi kết quả ghép hoặc nhận dạng mới là gợi ý, không được ghi là đã duyệt nghĩa.

Trên B4, “tôi không biết” khớp hai dòng 281 và 5361, cùng chuỗi `TÔI BIẾT KHÔNG`. “Tôi không uống” không có dòng mẫu, dù cả ba pose đã có ở S010. Bộ ghép hiện hành chạy riêng cho `TÔI UỐNG KHÔNG` ra 63 khung @30 fps. Chromium xác nhận API trả 404 trước khi ghép, QIPEDC cũng chỉ tra cả câu, còn mũi tên đổi chiều là SVG tĩnh. Kho QIPEDC cục bộ chỉ chứa danh mục và bảng đối chiếu.

## Phương án đã chọn

1. **Nhập trước theo từng mã** như quyết định B4, thay vì trích lúc tra hoặc dùng pose bên thứ ba không rõ nguồn. Người dùng xác nhận quyền tải và trích từ video QIPEDC cho thử nghiệm tại máy. Dùng lựa chọn B3: 534 mã B + 2.759 mã không hậu tố = 3.293 mã cho 3.275 mục từ. Chạy lô có thể tiếp tục sau gián đoạn, rồi làm ghép câu và webcam trong lúc xử lý. Không đưa dữ liệu vào Git hay image, không suy ra quyền phân phối, huấn luyện hoặc nhãn Thái Nguyên từ quyền tải.
2. **Ưu tiên câu có sẵn, rồi mẫu cấu trúc, rồi xem từng từ**. Chỉ cho dùng mẫu cấu trúc thì khó thử câu mới. Buộc tự sắp xếp từng từ tốn nhiều thao tác. Chọn cách tự ghép nhưng cho biết khi nào chỉ đang xem thứ tự tiếng Việt. Không bỏ từ, nhất là phủ định; không tự điền từ gần nghĩa.
3. **Webcam trong trình duyệt, một động tác mỗi lần, gợi ý từ sau khi kết thúc**. Xem pose thật ngay, so với mẫu trên API cục bộ. Cần tải mô hình lần đầu, đổi lại không truyền ảnh liên tục đến Python. Tự tách câu dễ nhầm động tác lặp và khoảng nghỉ; chỉ ghi pose thì chưa giúp tra nghĩa. Chưa làm phiên âm SignWriting, học mô hình hay dịch câu liên tục. Xem [đánh giá B4](../../research/vsl-webcam-signwriting.md).

## 1. Mỗi bản quay một cặp

- Bổ sung lệnh nhập trong `vsl` lấy danh sách từ `qipedc.load` đã ghim. Chỉ mở `https://qipedc.moet.gov.vn/videos/{id}.mp4` của các mã này khi có xác nhận quyền và tham chiếu nội bộ. Có thể chọn vài mã để đo thử. Mặc định lô đầy đủ, ưu tiên một số từ dùng để kiểm giao diện rồi các mã B. Ghi tình trạng từng mã, thời gian, dung lượng, số đã xong/tái dùng/chờ/lỗi, tiếp tục sau lỗi riêng lẻ, thử lại hữu hạn, điều tiết tải và dừng an toàn trước khi cạn ổ. Chạy lại không tải/trích lại bản còn đúng, có thể yêu cầu làm mới nguồn. Chỉ một lệnh nhập vào kho này tại một thời điểm.
- Dùng thư mục riêng dưới `.vsl/qipedc/`, độc lập với `prepare-pairs` thay toàn bộ danh mục đóng góp. Đường dẫn theo **mã**, không theo chữ. Lưu một MP4 phát và một `.pose` đủ khung, dữ liệu nguồn và kiểm tra riêng. Giữ nguyên MP4 khi phù hợp; nếu cần chuyển nhịp hoặc định dạng, trích từ đúng MP4 sau chuyển. Dùng lại kiểm tra B4: mã kiểm tra, phiên bản công cụ, một người ký, FPS, kích thước, thời lượng, số khung, thân/mặt/hai tay/điểm thế giới và tỷ lệ phát hiện. Không trộn trạng thái theo dõi giữa các video. Chỉ công bố mỗi mã sau khi tất cả tệp dùng được; bỏ qua bản dở/hỏng hoặc lệch danh mục. Tệp không thấy tay, không khớp thời gian phải báo lỗi, thiếu hoàn toàn điểm mặt chờ kiểm tra, không tự bịa điểm. Báo tách số pose tạo được, dùng để xem, dùng để ghép và để so mẫu. Không giả định mọi video đều hợp lệ.
- QIPEDC là luồng từ điển xem thử, không phải bằng chứng người ký đã được duyệt. Dùng bộ dò một người với giả định video minh họa một người ký; đối chiếu mẫu thực khi chạy, loại mã có nhiều người ký được báo/quan sát khỏi kho dùng cho tra, ghép và so mẫu. Không mặc định Holistic chứng minh số người, không tự tuyên bố đã duyệt thủ công hàng nghìn mã. Giữ thông tin người ký QIPEDC là chưa biết.
- API chỉ đọc; nạp bản đã hoàn thành khi khởi động lại. Không giải mã hàng nghìn video lúc khởi động hoặc trích pose lúc tra. Khi phục vụ phải kiểm đúng phiên bản, giữ Range và kiểm bản sao như B4. Chỉ số nhận dạng nhẹ lưu cùng phiên bản hoặc tạo từ pose đã kiểm, không nạp toàn bộ tensor vào RAM. Khi rút quyền, dừng dịch vụ và loại dữ liệu liên quan khỏi danh mục trước khi mở lại.
- Trong ứng dụng, khi không có mẫu ưu tiên cao hơn, mục QIPEDC đầy đủ mở **Pose** trước và tải nền đúng **Video** cùng mã. Giữ thông tin về nghĩa, mã, nguồn và vùng; nhiều mã cùng chữ cho phép chọn riêng, B trước, mã không hậu tố là “Không ghi vùng”. Trùng ViSign thì giữ bản đang ưu tiên và cho mở cặp QIPEDC riêng, ví dụ `xin lỗi` S010 và W03990. Chưa có cặp thì chỉ xem video gốc sau khi bấm như B3. Không biến một mục từ điển thành mẫu đã duyệt cho Thái Nguyên. Giữ đồng bộ thời điểm, tốc độ, nghỉ 500 ms và chỉ một nguồn phát.

## 2. Ghép câu mới

Áp dụng trong chế độ mới của trang dịch, giữ tương thích khách B2–B4. Ưu tiên chặn cách ly và mơ hồ, bản đóng góp duyệt, câu ViSign, nhãn ViSign, nguyên mục QIPEDC, rồi mới ghép câu chưa có. Lỗi dữ liệu của mẫu đã chọn, lỗi kết nối và lỗi giải mã không được mở đường ghép khác. Câu bị cách ly 4202 vẫn trả `409`. Không tự tách một nguyên mục QIPEDC chỉ vì nó chưa có pose.

- Chuẩn hóa Unicode, hoa/thường, khoảng trắng và dấu chấm như hiện tại. Tách thành các cụm liên tiếp phủ kín đầu vào, ưu tiên ít cụm, cụm dài ở đầu, tránh chọn tham lam rồi bỏ sót phần sau. Giữ nguyên cụm `ông bà`, `chúng tôi`, `không có` nếu có mục tương ứng. Giữ từ lặp. Dùng một người ký nếu xác định được, không đồng nhất `S010` với `S010_1`, không suy ra cùng người ký từ hai mã QIPEDC. Khi có nhiều lựa chọn ưu tiên ViSign miền Bắc, rồi B và không ghi vùng; chỉ rõ nguồn và khả năng khác người ký, không gắn nhãn Thái Nguyên cho cả câu hỗn hợp.
- Người dùng chọn **một bản** khi ghép, không dừng hỏi lại nghĩa, ví dụ `tác động`. Tự lấy một mã dùng được theo ưu tiên vùng, đúng chữ hoa/thường nếu có, rồi thứ tự ID ổn định. Giữ nhãn và mã nguồn có thể tra lại; không suy diễn rằng mọi cặp trùng chữ đều đồng nghĩa. Vẫn trích riêng từng mã và cho tra biến thể theo B3. Webcam chỉ gợi ý một lần cho mỗi mục, giữ bản gần nhất.
- Tiêu chí thử do người triển khai đề xuất: ghép theo mục từ/cụm từ nguyên vẹn, bỏ câu và câu hỏi khỏi thành phần ghép. Để so webcam chỉ lấy nhãn ViSign rời và mục QIPEDC có từ loại từ vựng, tối đa hai tiếng, không chứa dấu phân câu, không phải cụm/câu/nhãn chưa rõ. Ví dụ `ông bà` đủ điều kiện, `tôi yêu bạn` chỉ để tra nguyên mục. Đây là cách lọc ứng viên, không khẳng định số động tác ký từ số tiếng. Cụm không đủ tiêu chí so mẫu vẫn tra riêng được.
- Mẫu thử ban đầu: câu kể đơn phủ định với đại từ, `không` đứng riêng và động từ có bằng chứng trong tập mẫu. Ví dụ `Tôi không uống.` → `TÔI → UỐNG → KHÔNG`, dựa trên trật tự ở dòng 281/5361 và 5609, có `UỐNG` ở 5138. Không tự di chuyển từ trong cụm, trong câu hỏi hoặc có nhiều phủ định. Trường hợp đủ cụm ngoài mẫu thì ghi **Xem từng từ · Theo thứ tự tiếng Việt**. Tôn trọng dấu hỏi; không gắn nghĩa câu kể cho câu hỏi. Thiếu từ hay thiếu pose cần ghép thì chỉ rõ phần thiếu, không tự phát câu thiếu nghĩa. Phân biệt thiếu mẫu và lỗi máy chủ.
- Giới hạn động từ của mẫu đầu tiên ở danh sách đối chiếu ViSign Thái Nguyên, không suy rộng từ trường `tl` của QIPEDC. `Tôi không bơi` chỉ là `TÔI → KHÔNG → BƠI` theo thứ tự nhập khi có đủ pose.
- Trả một tệp pose phát liền với nhãn đúng thứ tự, ghi rõ `Bản ghép thử · Chưa duyệt nghĩa`, không gắn Video cho toàn câu. Kiểm và đồng bộ FPS, tỷ lệ, hệ tọa độ trước khi nối. Bảo toàn bản gốc và phần động tác chính; không dùng nhịp cắt cố định của B2 để cắt mất động tác ở nguồn mới. Giới hạn số đoạn, tổng số khung và bộ nhớ trước khi ghép; báo tách câu dài. Một từ nguyên bản vẫn trả pose đầy đủ, không ghép.

```text
Tiếng Việt            [⇄ Đổi chiều]       Ký hiệu miền Bắc
Tôi không uống.                          TÔI → UỐNG → KHÔNG
                       [Dịch]             Bản ghép thử · Chưa duyệt nghĩa
```

## 3. Đổi chiều và thử webcam

```text
Ký hiệu qua webcam     [⇄ Đổi chiều]      Tiếng Việt · Gợi ý từ
[Bật camera]                              Ký một từ rồi bấm Kết thúc.
[Bắt đầu ký] [Kết thúc] [Tắt camera]      [Xem mẫu] [Chọn] [Bỏ qua]
```

- Nút đổi chiều thật dùng được bằng bàn phím và ở 320 px. Giữ chữ đã nhập khi quay lại, dừng trình phát và hủy tác vụ cũ. Camera chỉ mở sau khi bấm bật và cấp quyền, không xin micro. Báo rõ cách xử lý và lỗi quyền, máy không có camera, trình duyệt không hỗ trợ hoặc mô hình lỗi; có thể thử lại. Tắt camera, đổi chiều hoặc rời trang phải dừng track, dọn bộ đệm, ngừng suy luận, hủy yêu cầu và bỏ kết quả cũ, cả khi quyền vừa cấp muộn.
- Nạp MediaPipe từ cùng ứng dụng khi cần, ưu tiên bản đã ghim, giữ giao diện phản hồi. Theo dõi thân, mặt và hai bàn tay, hiển thị pose trực tiếp, báo mất dấu. Phản chiếu hình xem trước, giữ trái/phải của người ký trong dữ liệu. Mốc thời gian tăng dần, không tích lũy hàng chờ. Chỉ giữ tạm các điểm của một đoạn ngắn có giới hạn do người dùng đánh dấu. Không lưu hoặc truyền hình/âm thanh.
- Khi kết thúc, gửi đến API cùng origin **chỉ** điểm, độ tin cậy và thời gian cần cho so khớp. Kiểm chiều, giới hạn khung, số hữu hạn và đủ dữ liệu hai vai, ít nhất một tay có chuyển động hữu ích. Chuẩn hóa theo vai, lấy đặc trưng vị trí, hướng, hình tay và quỹ đạo, so khớp theo thời gian với mẫu đơn có nguồn rõ (ViSign và QIPEDC đủ điều kiện). Không lấy câu ghép làm mẫu. Đề xuất tối đa ba từ khác nhau gần nhất, có nhãn thử nghiệm, nguồn/vùng, cho xem lại mẫu, chọn một từ, bỏ qua hoặc thử lại. Độ gần không phải xác suất đúng. Khi thiếu dấu, không đủ chuyển động, quá xa hoặc không có kho so sánh thì nói rõ, không dùng `FAKE_WORDS`. Không lưu đoạn webcam vào kho.

## Kiểm nhận và phần giao người triển khai

1. Đo lô nhỏ trên nguồn thật, theo dõi dung lượng, chạy lô đủ 3.293 mã và báo tiến độ thật. Kiểm tải lại, mất mạng, bản dở, quyền, hỏng tệp, thiếu tay/mặt, sai nhịp, hai biến thể. Đối chiếu phát cặp thật và mục chưa có cặp. Giữ kho đóng góp riêng.
2. Chạy lại kiểm 239 đầu vào cũ, 4202, thêm `tôi không uống`, câu đủ từ ngoài mẫu, cụm nhiều tiếng, thiếu từ, lặp, dấu hỏi, trộn nguồn/nhịp và giới hạn. Mở pose trả về bằng trình phát, không chỉ kiểm HTTP 200.
3. So mẫu từ đoạn chuẩn và phiên bản thay đổi tốc độ, tịnh tiến/tỷ lệ, thêm đối chứng thiếu tay, đứng yên và ngoài kho. Đo nhận dạng lại mẫu tách biệt với khả năng trên người mới. Kiểm Chromium với luồng camera giả lập từ video có phép, chạy mô hình thật nếu môi trường hỗ trợ, từ chối/cấp quyền muộn, tắt và quay lại, xem và chọn gợi ý. Kiểm không gửi ảnh hoặc tải mô hình ở chiều nhập chữ. Ghi cách người dùng tự thử webcam thật, không báo độ chính xác trên người mới nếu chưa đo.
4. Chi tiết lệnh, giao kèo HTTP, ngưỡng và thuật toán xếp hạng, giới hạn tài nguyên, bố trí điều khiển và phiên bản bộ trích do người triển khai quyết định dựa trên đo thử. Giữ Angular `local-ui`, FastAPI nội bộ, Docker Compose, gitlink hiện tại; hướng dẫn chạy và kiểm. Chỉ commit cục bộ.
