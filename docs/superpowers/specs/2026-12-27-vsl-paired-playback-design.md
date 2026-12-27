# B4 — Một bản quay, hai cách xem: Pose và Video

27/12/2026 · Tiếp theo [B3](2026-12-25-vsl-qipedc-design.md) ở `efb3c5b` · Thiết kế để duyệt

## Mục đích

Người học cần nhìn lại động tác, có thời gian suy nghĩ giữa hai vòng và có thể đối chiếu pose với người ký. Người quản lý dữ liệu muốn nhập nhiều nguồn một lần, tự tạo pose cho từng bản quay để tra cứu và tái sử dụng. Đơn vị lưu là **một lần ký của một người trong một đoạn video**, không phải một từ tiếng Việt. Hai clip cùng chữ không được dùng chung pose chỉ vì trùng nhãn.

Người dùng chọn **trích khi nhập**. Mọi cặp có **Pose** mặc định và **Video** tải nền từ lúc dịch. Tất cả cách phát lặp nghỉ khoảng **0,5 giây thực**. Sau khi làm xong mới nghiên cứu hướng người ký trước webcam hoặc trong video → pose theo thời gian → ghi ký hiệu SignWriting.

## Các phương án

| Thời điểm trích | Đánh đổi |
|---|---|
| **Khi nhập vào kho (đã chọn)** | Tốn công tính toán và lưu trước. Đổi lại, chỉ trích một lần cho mỗi phiên bản, kiểm tra trước khi phát và không chặn người tra. Tận dụng được Python, FFmpeg, MediaPipe và `pose-format` hiện có. |
| Khi có người tra lần đầu | Ít dữ liệu lưu nếu ít người tra; chậm ở lần đầu, cần xử lý các yêu cầu đồng thời và làm cho API có quyền ghi. |
| Trên máy người đóng góp | Có thể dùng chung với webcam; chất lượng và tốc độ phụ thuộc máy, vẫn cần đối chiếu đầu ra với video gốc trước khi nhập kho. |

Giữ bản `.pose` đầy đủ làm định dạng chuyển động chung. Pose không thay cho nhãn nghĩa, vùng, biểu cảm trong video gốc hay bản ghi SignWriting. Trên máy hiện có 94 MP4 ViSign (76.545.311 byte) và 94 pose đầy đủ (43.629.538 byte). Tải nền vẫn tốn băng thông; ưu tiên cho pose hiện sớm, không coi mọi pose đều nhẹ hơn MP4.

Đối chiếu ngày 27/12: 94/94 cặp đúng mã kiểm tra, khớp mốc thời gian từng khung trong 4.583 khung, **0 khung có điểm mặt**. Trong 239 đầu vào B2, có **94 đầu vào một clip** (81 nhãn riêng và 13 câu; dùng 84 bản quay khác nhau theo ưu tiên B2) và 145 câu nhiều clip. Đây là khả năng ghép cặp kỹ thuật, không phải số câu có bản ghi ký liền được duyệt.

## Nhập và kiểm tra trên máy

```text
MP4 + thông tin bản quay → kiểm quyền và đoạn ký → MP4 để phát
                                                    └→ trích .pose đầy đủ
           đối chiếu khung, tay, mặt, nguồn → ghi cặp và báo cáo → API chỉ đọc
```

- **ViSign:** dùng lại `prepare-poses` và cặp MP4/pose đã kiểm của từng `(signer, label)` trong `.vsl/`. 94 video đều H.264, 30 fps, không âm thanh. Kiểm đúng tệp nguồn theo mã kiểm tra trong JSON, số khung và tốc độ. Không gọi bộ ghép hay cắt 0,8 giây cho cặp một clip. Mẫu ViSign thiếu điểm mặt hiện rõ **Bản xem thử · Thiếu nét mặt**. Không vẽ bù biểu cảm.
- **Đóng góp:** đề xuất `python3 -m vsl prepare-pairs --source .vsl/local/samples.csv`, chạy theo lô tại máy quản lý, không cần giao diện tải lên. Mỗi dòng là một clip độc lập hoặc một đoạn đã xác định trong video, một người ký được người nhập xác nhận. CSV UTF-8 tương thích các trường của [mẫu ký liên tục](../../../README.md#nhận-câu-ký-liên-tục-từ-nguồn-đã-cấp-quyền): `id,source,permission,rights_ref,region,signer,text,file,review,reviewer`, có thể thêm `sign_start,sign_end` và `speech_start,speech_end`. Bỏ trống cả hai mốc ký nghĩa là lấy toàn clip; nếu có thì lấy `[start,end)` theo giây từ khung đầu, không suy diễn từ lời nói. Mốc lời chỉ để truy nguyên. Một bảng tổng hợp có thể chứa nhiều nguồn. Không thay giao kèo `--news`.
- **Người dùng chọn đầu vào chỉ có một người ký.** Nếu là bản tin, người nhập phải cắt sẵn khung hình còn phiên dịch viên. B4 không tự phát hiện nhiều người, tìm ô phiên dịch hoặc theo dõi khi bố cục thay đổi. Mốc ký vẫn dùng để cắt theo thời gian.
- Chỉ mở MP4 cục bộ thuộc thư mục bảng khi `permission=allowed` và có căn cứ `rights_ref` cho phép xử lý và phát nội bộ. Không tự lấy URL. Kiểm trường bắt buộc, ID duy nhất trong bảng, văn bản không rỗng tối đa 500 ký tự và đường dẫn, mốc ký, giải mã toàn đoạn. Giữ cách viết tên tệp. Người duyệt xác nhận đúng người, nghĩa, vùng và nét mặt nhìn được. Mẫu có quyền nhưng chưa duyệt có thể trích để kiểm tra.
- **Gắn duyệt với bản cụ thể (đề xuất):** lần nhập đầu trả `review_key` cho mỗi cặp, tính từ ID, nguồn, người, vùng, chữ, mã kiểm tra tệp gốc, mốc ký và hai tệp phát. Để đưa lên trang dịch, cần vùng Thái Nguyên, `review=approved`, `reviewer` và cột `review_key` tùy chọn trong bảng khớp với khóa đã xem. Nếu thiếu hoặc khác khóa, báo chờ duyệt kèm khóa mới; thay clip, mốc, nghĩa hoặc kết quả trích không thừa hưởng duyệt cũ. Nhập lại khi chỉ thêm kết quả duyệt không phải trích lại. Không yêu cầu cột mới cho lệnh `--news` cũ.
- Tạo MP4 phát cục bộ H.264 không âm thanh từ đúng đoạn; giữ nhịp gốc nếu đều, nếu biến thiên thì chuyển sang nhịp đều 30 fps theo thời gian thực và ghi phép đổi. **Trích từ chính MP4 sẽ phát**, giữ đủ thời lượng, tư thế thân, mặt, hai bàn tay, điểm thế giới, độ tin cậy, kích thước, FPS và số khung. Dùng cấu trúc `pose.decode` của dự án. Không ghép mượt, không `reduce_holistic`. So số khung và FPS với video phát, sai số thời lượng tối đa một khung. Từ chối tệp không đọc lại được, dưới hai khung, không thấy tay hoặc không khớp thời gian. Ghi tỷ lệ khung có mặt, từng tay và ít nhất một tay; không đòi cả hai tay luôn xuất hiện. Mẫu mới không thấy điểm mặt ở bất kỳ khung nào phải chờ kiểm tra, kể cả khi đã đánh dấu duyệt. Có điểm mặt không tự động chứng minh đúng biểu cảm.
- Lưu trong `.vsl/`, ngoài Git/image. Một bản ghi gắn ID, nguồn, người ký, vùng, chữ gốc, xét duyệt, mốc, phiên bản trích và mã kiểm tra của đầu vào, MP4 phát, pose. Chạy lại dùng lại cặp còn đúng; đổi clip, khoảng cắt hoặc bộ trích phải kiểm lại. Cập nhật thông tin duyệt độc lập với việc trích. Không ghi đè video đóng góp.
- Một lệnh thành công thay toàn bộ danh mục đóng góp theo bảng, **không cộng dồn**. Một tiến trình nhập tại một thời điểm. Hoàn tất tệp trước, công bố chỉ mục nguyên tử cuối cùng. Dòng lỗi, thiếu quyền hoặc bị rút khỏi bảng không được trỏ tới cặp cũ trong chỉ mục mới. Trả số đã trích/dùng lại, đủ điều kiện/chờ và lỗi theo ID; trả mã 2 nếu có lỗi. Lỗi cấu trúc bảng hoặc gián đoạn trước khi công bố: giữ chỉ mục cũ, báo chưa cập nhật. Sau khi đổi kho, nạp lại bằng `docker compose restart api`; nếu rút quyền, dừng API trước khi nhập và chỉ bật lại sau khi xác nhận loại mẫu. Không xóa dữ liệu gốc tự động.

## Tra đúng mẫu

- Giữ ứng dụng Angular `local-ui`, API FastAPI chỉ đọc và B2/B3 cho khách cũ. Đề xuất trang dịch gọi `POST /api/translate` với JSON cũ và tiêu đề `X-VSL-Playback: paired`. Không có tiêu đề thì giữ kết quả B2. Ở chế độ mới vẫn trả `application/pose`, `X-VSL-Metadata`; khi có cặp thêm mã video, nguồn, tình trạng mặt và thông tin ghi công. Không đưa đường dẫn máy hay tài liệu quyền lên trình duyệt.
- Giữ chuẩn hóa cả đầu vào và quy tắc cách ly (đặc biệt dòng 4202). Không dùng nhãn gần giống, mất dấu hỏi hay tự dịch một phần. Nếu có đúng một bản đóng góp đã duyệt khớp nguyên văn thì ưu tiên bản ấy; nhiều bản đóng góp đã duyệt cùng khớp thì báo `409 ambiguous` để đối chiếu như CLI. Nếu không, tra câu rồi mới đến nhãn ViSign, giữ nguyên người ký (ưu tiên `S010` cho nhãn riêng). Một clip có cặp thì trả pose đầy đủ của nó. Khi chỉ có pose B2 hợp lệ mà chưa có video đối chiếu, vẫn xem được pose. Với câu ghép từ nhiều clip như “Mắt tôi bị đau.”, tiếp tục trả bản ghép pose thử nghiệm đến khi có bản quay cả câu. Không gán video một từ hoặc video ghép khác nhịp cho cả câu.
- `GET /api/videos/{id}.mp4` chỉ phục vụ MP4 có trong chỉ mục hợp lệ bằng mã nội bộ của **phiên bản** cặp, hỗ trợ yêu cầu theo khoảng byte. Không mở thư mục dữ liệu cho web. Sai mã hoặc thiếu video báo lỗi; khi video lỗi vẫn xem được pose hợp lệ. Nếu pose của mẫu đã chọn bị hỏng thì báo lỗi, không tự đổi nguồn. Chưa có chỉ mục đóng góp thì tra ViSign bình thường. Đã có nhưng không đọc được danh mục thì `paired` báo `503` kèm cách nhập lại, tránh bỏ qua mẫu đã duyệt. API B2 và từ điển B3 vẫn độc lập.
- Tra danh mục QIPEDC cục bộ cho toàn kết quả `200` và `404 not_found` như một lựa chọn độc lập, không cản phát pose. Giữ chặn `409`, `422`, `503`, lỗi kết nối và giải mã. Hiện có 20 nhãn trùng chữ, không có câu nào trong 158 câu B2 trùng QIPEDC. `W03990` không phải video sinh ra pose `S010`. Các video QIPEDC chưa được phép trích hàng loạt vẫn là liên kết xem riêng theo B3, lấy từ nguồn sau khi bấm xem. Không nhập kho pose bên thứ ba. Khi có quyền, từng bản quay có thể đi qua cùng lệnh nhập với thông tin vùng thật.

## Trình phát

```text
xin lỗi        XIN LỖI · ViSign · S010 · Bản xem thử · Thiếu nét mặt
               [● Pose] [○ Video]    Tốc độ [0,75× ▾]   [Tạm dừng]
               Bản quay khác: QIPEDC · W03990 · Không ghi vùng  [Xem video QIPEDC]

một câu đã duyệt   Nguồn · mã người ký · Thái Nguyên
                   [● Pose] [○ Video]    Tốc độ [0,75× ▾]   [Phát]
```

- Khi bấm **Dịch**, bắt đầu tải nền đúng **một** video ngay khi biết mã cặp, không chờ pose vẽ xong và không chờ chọn Video. Dùng lại cùng trình phát đã tải, không phát ẩn. `preload` là gợi ý cho trình duyệt. Dù video chậm hoặc lỗi thì pose vẫn chạy; khi chọn Video có thể thử lại. Chỉ có một cách xem thì không hiện công tắc giả. Mặc định Pose cho mỗi lần tra. Giữ sáu tốc độ, nhớ lựa chọn và tôn trọng giảm chuyển động.
- Đổi cách xem cùng cặp giữ thời điểm tính bằng giây (sai số một khung khi dừng), tốc độ và trạng thái đang phát/tạm dừng. Nếu phải đợi video, dừng pose trước. Đổi sang bản quay QIPEDC khác thì bắt đầu ở đầu clip, quay lại giữ khung pose đã dừng như B3. Một lúc chỉ một nguồn phát. Không tra lại để đổi cách xem.
- Tắt lặp tức thời của hai trình phát. Khi hết vòng giữ khung cuối **500 ms** tính theo đồng hồ thực, kể cả ở 0,25× hay 1,5×, rồi phát từ đầu. Áp dụng cả tệp `.pose` riêng và video QIPEDC. Trong khoảng nghỉ vẫn bấm **Tạm dừng** được; khi đó giữ nguyên khung cuối đến khi bấm **Phát** để bắt đầu lại. Đổi tốc độ không rút ngắn thời gian nghỉ. Đổi cách xem trong khoảng nghỉ hủy hẹn cũ và bắt đầu vòng mới ở nguồn được chọn nếu vẫn muốn phát. Sửa chữ, xóa, dịch lại, mở tệp, đổi nguồn, gặp lỗi hoặc rời trang phải hủy việc liên quan và bỏ qua sự kiện cũ.

## Kiểm nhận và bước tiếp

1. Kiểm 94 cặp thật; lô đóng góp thử trong thư mục tạm có clip được phép, trích đoạn, người ký khác, một tay, thiếu mặt, sai mốc, tệp hỏng, đổi quyền, chạy lại và ngắt giữa chừng. Không biến dữ liệu thử thành câu thật được duyệt. Báo riêng số cặp có mặt và số mẫu đủ điều kiện. Không có mẫu thật đủ điều kiện thì nói rõ giới hạn kiểm chứng.
2. Kiểm API cũ 239 đầu vào và dòng 4202, cặp một clip, câu ký liền thử, lỗi chỉ mục, thiếu video, sai nguồn, ID cũ và HTTP Range. Kiểm QIPEDC vẫn giữ đúng vùng, nghĩa, mã và chữ hoa/thường. Không phát sinh lệnh trích khi tra.
3. Chromium: đo tải nền lúc dịch kể cả khi trì hoãn MP4, xác nhận pose phát trước, chuyển cùng cặp lúc dừng/đang chạy, không tải lại toàn video, không phát song song. Đo khung cuối và lúc lặp lại quanh 500 ms (cho phép độ trễ lịch trình duyệt), cả khi đổi tốc độ và hủy giữa chừng. Kiểm màn hình 320 px, bàn phím, giảm chuyển động, lỗi, đổi nhanh và tệp riêng. Cập nhật README, Docker, dựng và thử ứng dụng trên máy. Chỉ commit cục bộ.
4. **Sau trình phát:** nghiên cứu riêng webcam/video → pose có thời gian → phân đoạn → bản ghi SignWriting, cách lưu và kiểm chứng trên người ký miền Bắc. [Luồng gốc](../../../frontend/docs/docs/technology/introduction.md#signed-to-spoken-language-translation) tại `928d49f` có [lấy và vẽ khung hình](../../../frontend/src/app/components/video/video.component.ts) và [ước lượng ký hiệu từng khung](../../../frontend/src/app/modules/sign-writing/sign-writing.state.ts); [chuỗi demo](../../../frontend/src/app/pages/translate/signed-to-spoken/signed-to-spoken.component.ts) dùng `FAKE_WORDS`. Cần phân biệt lớp vẽ trực tiếp với phiên âm cả ký hiệu và dịch nghĩa. Đầu ra nghiên cứu là báo cáo khả thi, nguồn và cách đo độ trễ/chất lượng. Chưa yêu cầu đo thực nghiệm phiên âm, triển khai webcam hay huấn luyện trong B4.

Người triển khai chọn chi tiết chia mô-đun, tên trường bổ sung, bố trí tệp dẫn xuất, cách giữ thời gian trong trình phát và bộ dữ liệu kiểm thử phù hợp. Tiếp tục dùng gitlink giao diện đã ghim.
