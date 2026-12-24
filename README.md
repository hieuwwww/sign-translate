# Xem thử ký hiệu Thái Nguyên từ một câu tiếng Việt

Chạy `python3 -m vsl` tại thư mục gốc để tra **nguyên câu**, xem thứ tự ký hiệu và xuất video cho người duyệt. Công cụ dùng mẫu ở Thái Nguyên làm mốc thử nghiệm miền Bắc. Kết quả `preview` là các clip từ rời ghép theo thứ tự trong corpus. Cần người sử dụng ký hiệu tại địa phương kiểm tra nghĩa, nét mặt và sự chuyển tiếp giữa các từ.

## Chạy thử

Cần Python 3.10 trở lên (thư viện chuẩn), `ffprobe` và `ffmpeg` có `libx264` để tra cứu và xuất MP4. Phần [xem khung xương](#xem-khung-xương) dùng thêm thư viện riêng.

```bash
python3 -m vsl prepare
python3 -m vsl lookup 'Mắt tôi bị đau.' --output .vsl/previews/mat-toi-bi-dau.mp4
python3 -m vsl lookup 'Tôi không biết.' --output .vsl/previews/toi-khong-biet.mp4
python3 -m vsl lookup 'Tôi không biết à?'
python3 -m vsl review --output .vsl/review.json
```

`prepare` lấy câu nguồn, chỉ mục ZIP và 94 clip chính diện (khoảng 76,5 MB video) theo [bảng ghép Thái Nguyên](docs/research/visign-thai-nguyen.csv). Chỉ lệnh này dùng mạng. Nếu Zenodo bỏ qua yêu cầu tải từng phần, công cụ dừng trước khi đọc cả ZIP. Khi kết nối bị ngắt, chạy lại để tiếp tục. Các tệp đã đạt kiểm tra SHA-256 (câu nguồn và chỉ mục) hoặc kích thước và CRC từ chỉ mục (clip) được dùng lại. Có thể chép thư mục `.vsl/` đã chuẩn bị sang máy ngoại tuyến. Mỗi lệnh nhận tùy chọn `--data THƯ_MỤC` thay cho `.vsl/`.

`lookup` in JSON. Khi có `--output`, công cụ xuất MP4 không âm thanh và tệp `.json` cùng tên ghi lại nguồn, người ký, thứ tự tệp hoặc mốc cắt, tình trạng duyệt và phép biến đổi. Chọn tên mới nếu tệp đã tồn tại. Thư mục `.vsl/` nằm ngoài Git, thích hợp cho cả đầu vào nội bộ và kết quả.

| Câu tra | Dòng corpus | Chuỗi mẫu rời |
|---|---|---|
| Mắt tôi bị đau. | 316 | `MẮT TÔI ĐAU` |
| Tôi không biết. | 281, 5361 | `TÔI BIẾT KHÔNG` |
| Tôi không biết à? | 5596 | `TÔI BIẾT KHÔNG` |

Hai câu cuối có cùng chuỗi rời. Video ghép chưa biểu đạt sự khác nhau giữa câu kể và câu hỏi. Ở clip `MẮT`, vùng làm mờ trên mặt còn che một phần ngón tay. Xem [kết quả kiểm tra hình ảnh](docs/research/vie-vsl.md#2-nguồn-video-và-pose). Khi tra, giữ dấu tiếng Việt, dấu hỏi, dấu chấm than, dấu câu bên trong và mọi từ. Có thể thay đổi hoa thường, khoảng trắng và bỏ dấu chấm cuối câu.

Mã thoát `0`: thao tác thành công (`preview` cho mẫu rời, `approved` cho câu ký liền đã duyệt). Mã `1`: không có câu (`not_found`), có lý do chặn (`blocked`) hoặc nhiều kết quả (`ambiguous`); xem `ids` và `issues` nếu có. Mã `2`: lỗi tham số, dữ liệu hoặc xuất tệp; đọc thông báo ở stderr.

## Xem khung xương

Sau `prepare`, dùng [Docker Compose](DOCKER.md) để tạo tệp `.pose` và mở trình xem trên máy. Hoặc trên Linux x86-64, nếu đã có FFmpeg và [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked --python 3.11
.venv/bin/python -m vsl pose 'Mắt tôi bị đau.' --output .vsl/poses/mat-toi-bi-dau.pose
```

Lệnh `pose` cần `--output`, chỉ dùng chuỗi `preview` từ clip rời, không nhận `--news`. Lệnh tra đủ câu, trích MediaPipe từng clip, ghép theo đúng thứ tự và ghi JSON cùng tên. Hãy dùng tên mới cho mỗi lần xuất. Thiếu clip, không thấy bàn tay trong một clip hoặc gặp pose không hợp lệ thì dừng cả câu.

Kéo tệp `.pose` vào vùng dịch trên [giao diện desktop cục bộ](http://127.0.0.1:8080/sign/translate/) sau khi khởi động `frontend`. Ô nhập văn bản của giao diện gốc chưa nối với CLI tiếng Việt. Mẫu `MẮT TÔI ĐAU` cho thấy chuyển động thân và tay, **không có điểm mặt**. Đối chiếu với MP4 khi duyệt.

## Hàng đợi duyệt

`review` in JSON ra stdout, hoặc lưu bằng `--output` và in số liệu tổng hợp. `queue` giữ riêng 178 dòng corpus ứng với 140 chuỗi, kèm từng mẫu ký liền nếu có. Đọc `file_status` theo thứ tự `files`, `issues` để biết lý do chặn. Dòng 4202 bị cách ly do câu nguồn dài nhưng đích chỉ có `KHÔNG`. Dòng 5905 dùng chung clip vẫn có thể xem. Không trộn `S010` và `S010_1` trong một chuỗi.

`priorities` xếp [50 nhãn cần xin thêm](docs/research/vsl-news-gaps.csv) theo số câu nguồn riêng chỉ thiếu nhãn đó (`sentences`). `htv_rows` đếm những dòng lời có chứa chữ, không đo số lần phiên dịch viên thực hiện ký hiệu. Xem [phương pháp và nguồn](docs/research/vie-vsl.md) và [đầu mối xin dữ liệu](docs/research/vsl-contacts.md).

## Nhận câu ký liên tục từ nguồn đã cấp quyền

Lưu CSV UTF-8, ví dụ `.vsl/local/samples.csv`. Đây là ví dụ về định dạng, ở trạng thái chờ; không kèm bản tin thật.

```csv
id,source,permission,rights_ref,region,signer,text,file,speech_start,speech_end,sign_start,sign_end,review,reviewer
demo-01,Nguồn thử nghiệm,pending,,Thái Nguyên,P01,Xin chào.,video/clip.mp4,1.0,2.5,1.4,3.0,pending,
```

```bash
python3 -m vsl review --news .vsl/local/samples.csv
python3 -m vsl lookup 'Xin chào.' --news .vsl/local/samples.csv
```

- Mỗi dòng cần `id` duy nhất, `source` ghi nguồn và thông tin ghi công, mã `signer`, câu tiếng Việt và tệp MP4 có đường dẫn tương đối bên trong thư mục chứa CSV. Sao chép chính xác tên tệp vào `file`: công cụ giữ nguyên cả khoảng trắng và cách mã hóa dấu tiếng Việt trong trường này.
- Chỉ ghi `permission=allowed` và điền căn cứ `rights_ref` khi được phép sử dụng nội bộ. Chỉ ghi `review=approved` cùng mã `reviewer` sau khi người duyệt đã kiểm tra câu và địa phương `Thái Nguyên`. Đây là thông tin do người nhập xác nhận. Cập nhật lại khi quyền sử dụng thay đổi.
- Mốc lời và mốc ký tính bằng giây từ khung hình đầu tiên, `0 ≤ start < end ≤ thời lượng hình`. Chỉ lấy khung có mốc `sign_start ≤ t < sign_end`. `frame_range` ghi chỉ số khung đầu tiên và giới hạn trên không bao gồm trong đoạn, đếm từ 0. Không suy ra mốc ký hay nhãn từ lời đọc.
- Công cụ giải mã từng tệp ứng viên một lần trong mỗi lệnh. Mẫu có tệp hỏng (`invalid_video`) hoặc mốc ký không chứa khung hình (`sign`) bị chặn. `lookup` chỉ kiểm tra video của câu đang tra; `review` kiểm tra cả bảng.
- Một đoạn hợp lệ được ưu tiên, kể cả với câu ngoài 178 dòng và khi bộ đệm corpus hỏng. Hai đoạn cùng hợp lệ cho một câu sẽ trả `ambiguous`. Nếu không có đoạn đạt, công cụ tìm mẫu rời và kiểm tra bộ đệm trước khi dùng. Khi chưa có bộ đệm corpus, có thể dùng riêng `--news`.

## Nguồn và kiểm tra

- [ViSign-V1, Hoang Diep Nguyen và cộng sự](https://zenodo.org/records/23457803), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): `region_03`, góc `front`. Video mẫu rời ghép các clip nguyên vẹn theo thứ tự, bỏ âm thanh, mã hóa lại H.264.
- [Parallel-Corpus-Vie-VSL, BichDiep](https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/tree/f57558c3fa79ced8a961cba825157c573fd4c74d): câu nguồn `Vie10k.txt` và bảng đối chiếu dựa trên chú thích đích. Chỉ dùng cho nghiên cứu và giáo dục; trích dẫn kho khi sử dụng.
- `python3 -m unittest discover -s tests -v` chạy kiểm thử ngoại tuyến với ZIP nhỏ và video màu tạo tạm. Dùng `.venv/bin/python -m unittest discover -s tests -v` để chạy thêm các ca trích và ghép pose với dữ liệu mô phỏng đầu ra MediaPipe. Xem [thiết kế tra câu](docs/superpowers/specs/2026-12-24-vsl-north-design.md) và [thiết kế tích hợp](docs/superpowers/specs/2026-12-24-vsl-workspace-design.md).
