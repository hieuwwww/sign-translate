# Tiếng Việt ↔ ngôn ngữ ký hiệu Việt Nam

Nhập **xin lỗi** rồi nhấn **Dịch**. App mở **Pose** trước và tải nền **Video** của chính lần ký đó. Bấm **Tạm dừng** khi tay đang chuyển động rồi đổi qua lại để so sánh cùng thời điểm. Đổi cách xem giữ tốc độ và trạng thái phát. Mỗi vòng giữ khung cuối khoảng **0,5 giây** ở mọi tốc độ, cả khi xem tệp riêng hoặc video từ điển. Bấm **Tạm dừng** trong khoảng nghỉ để xem lâu hơn, **Phát** để bắt đầu vòng mới.

**Chọn vùng khi dịch sang ký hiệu:** nhập **đặc biệt**, nhấn **Dịch**, rồi đổi **Miền Bắc** (mặc định) → **Miền Trung** → **Miền Nam**. Khi đã [nhập đủ các cặp](DOCKER.md#nhập-pose-qipedc-và-lập-chỉ-mục-webcam), mã phát lần lượt là `W01122B`, `W01122T`, `W01122N`. Có thể chọn **Xem bản W01122** để so với bản không ghi vùng. Đổi vùng dịch lại nội dung đã gửi. Bản nháp chưa dịch và tệp `.pose` mở riêng vẫn ở trên máy.

Thử **viết bằng bút chì** sau khi bật VnCoreNLP: `viết · bằng · bút chì` → **viết bút chì**. Kho hiện thiếu mẫu **bút chì** nên app hiện thứ tự dự kiến và báo thiếu nguyên cụm. Thử **viết bằng bút bi** để xem pose `VIẾT → BÚT BI`. Xem [checklist theo từng bảng trong luận án](docs/research/vsl-rule-checklist.md).

Thử **Tôi không uống nước.** để xem `TÔI → NƯỚC → UỐNG → KHÔNG` sau khi [bật VnCoreNLP](DOCKER.md#ngữ-pháp-và-vncorenlp-cục-bộ). Đây là bản ghép thử từ bốn ký hiệu rời, chưa duyệt nghĩa. Khi không có video trọn câu, app chỉ phát pose. Với **ông bà** hoặc **cấp cứu**, app mở cặp Pose và Video nếu đã [nhập mẫu QIPEDC](DOCKER.md#nhập-pose-qipedc-và-lập-chỉ-mục-webcam). Nếu chưa có cặp, chọn **Xem video QIPEDC** để xem qua mạng.

**Từ ký hiệu sang tiếng Việt:** bấm **Đổi chiều** rồi chọn **Một từ** (0,3–8 giây) hoặc **Cả câu** (0,5–16 giây). Chọn **Mở video** (tối đa 100 MiB) hoặc **Bật camera → Bắt đầu ký → Kết thúc**. Có thể mở WebM, MP4, MOV và các tệp video khác nếu trình duyệt giải mã được. Trình duyệt chỉ gửi thời gian và 44 điểm vai, bàn tay đến API cục bộ.

Thử tải [video QIPEDC D0140](https://qipedc.moet.gov.vn/videos/D0140.mp4), chọn **Cả câu → Mở video**. Khi đã nhập đủ mẫu, kết quả mong đợi là **“Bạn ấy yêu tôi.”** Với **Một từ**, phân biệt [má (phần mặt)](https://qipedc.moet.gov.vn/videos/W02144.mp4) và [mẹ (còn gọi là má)](https://qipedc.moet.gov.vn/videos/W02110.mp4). Xem [phép đối chứng và cách chạy lại](docs/research/vsl-reverse.md) và [báo cáo toàn dự án](docs/vsl-slides.html) (tải HTML để trình chiếu ngoại tuyến).

Hai câu thử thêm: [Bạn yêu tôi](https://qipedc.moet.gov.vn/videos/D0138.mp4) và [Tôi yêu bạn](https://qipedc.moet.gov.vn/videos/W04056B.mp4). Cả hai là mẫu có trong kho đối chiếu. Với [câu chào của VieSign](https://drive.google.com/file/d/1sOqpbuWg1MwaMS1i3fgSbeI2QpYlucfR/preview), lần thử có SignWriting nháp nhưng chưa nhận ra câu. Chọn vùng chỉ áp dụng khi dịch **từ tiếng Việt**; nhận dạng từ video và webcam vẫn dùng kho miền Bắc và không ghi vùng.

Để hai vai trong hình và thả tay xuống trước và sau lượt ký. Ứng dụng lọc riêng từng tay ở hai đầu và trong khoảng nghỉ giữa các ký hiệu, giữ mốc thời gian gốc. Mở **SignWriting nháp** để đối chiếu hình tay và mũi tên với video, hoặc **Mã FSW của lượt ký** để đọc chuỗi văn bản. Một lượt đủ chuyển động vẫn có thể có bản nháp khi không tìm được gợi ý. Đây là ước lượng từ ảnh phẳng, chưa ghi nét mặt, chiều sâu hay tiếp xúc. Xem [cách mã hóa, lọc mẫu và kết quả thử](docs/research/vsl-events.md).

## Mở app

[Dựng lần đầu bằng Docker Compose](DOCKER.md#1-lấy-mã-và-dựng-lần-đầu) để tải dữ liệu và tạo từ điển. Nếu đã có từ điển pose B2 trở lên, cập nhật tại gốc repo:

```bash
export VSL_UID="$(id -u)" VSL_GID="$(id -g)"
docker compose build frontend vsl
docker compose run --rm vsl prepare-qipedc  # bỏ qua nếu đã có danh mục B3
docker compose run --rm vsl prepare-motion  # tạo cả chỉ mục từ và SignWriting cho kho hiện có
docker compose run --rm vsl prepare-grammar
docker compose up -d --wait --force-recreate api frontend
```

`prepare-motion` dùng lại pose trên máy, ghi `.vsl/signwriting.jsonl` cho bản quay có sự kiện tay và `.vsl/motion.npz` v5 cho mẫu từ đủ điều kiện. **Lập lại chỉ mục nếu đang dùng v4 trở về trước** rồi khởi động lại API. Xem `missing_drafts` và `skipped` để biết lý do thiếu. Lượt ký thử từ webcam hay video không được thêm vào kho.

Mở **[trang dịch cục bộ](http://127.0.0.1:8080/sign/translate/)**. Chọn một ví dụ hoặc tự nhập rồi nhấn **Dịch** (`Ctrl+Enter`). Dùng **Xóa** để bắt đầu lại. Khi sửa chữ, app dừng kết quả cũ. Bạn có thể mở hoặc thả tệp `.pose` để xem riêng trong trình duyệt.

Chọn **Tốc độ** cạnh **Phát / Tạm dừng**. Mặc định **0,75×**; chọn **0,5×** hoặc **0,25×** để nhìn kỹ tay, **1×** để xem tốc độ gốc, **1,25×** hoặc **1,5×** để xem nhanh. Đổi ngay tại vị trí hiện tại, kể cả lúc dừng. Trình duyệt nhớ mức chọn cho câu tiếp theo, video và tệp `.pose` nếu cho phép lưu cục bộ. Tốc độ xem không thay đổi tệp gốc.

| Đầu vào | Kết quả đã kiểm qua API (mặc định miền Bắc) |
|---|---|
| Mắt tôi bị đau. | `MẮT → TÔI → ĐAU` · S010 · 65 khung, 30 fps |
| Tôi không biết. | `TÔI → BIẾT → KHÔNG` · S010 |
| Tôi không uống. | `TÔI → UỐNG → KHÔNG` · S010 · 110 khung, 30 fps |
| Tôi không uống nước. | `TÔI → NƯỚC → UỐNG → KHÔNG` · S010 · ghép theo bảng 3.8 |
| Ai uống nước? | `NƯỚC → UỐNG → AI` · ghép theo bảng 3.7 |
| Hai quả táo | `QUẢ TÁO → 2` · cần cặp QIPEDC của `quả táo` và `2` |
| Tôi không uống? | `TÔI → KHÔNG → UỐNG` · theo thứ tự nhập |
| Cái nào là của bạn? | `CÁI → BẠN` · S010_1 |
| Tôi biết, tôi biết. | `TÔI → BIẾT → TÔI → BIẾT` · S010 |
| bác sĩ | `BÁC SĨ` · S010 |
| ông bà hoặc `ÔNG_BÀ` | QIPEDC `D0151B` · Miền Bắc (mã B) |
| cấp cứu | QIPEDC `W00432` · Không ghi vùng |
| đặc biệt | `W01122B` trước, có thể chọn `W01122` |
| xin lỗi | Pose và Video ViSign `S010` · 66 khung, 30 fps. Bản quay khác: QIPEDC `W03990` |
| Xin chào. | Chưa có mẫu trong từ điển này |

**QIPEDC:** danh mục ghim ngày 25/12/2026 có **4.362 mã, 3.314 nhãn**: 534 Bắc (`B`), 522 Trung (`T`), 547 Nam (`N`), 2.759 không ghi vùng. Kho thử cục bộ có **4.358 cặp MP4/pose hợp lệ** cho 3.310 nhãn, đủ các mã có vùng. Bốn mã chưa có cặp đều không ghi vùng: `W00206`, `W01401`, `W01571`, `W01951`. “Không ghi vùng” không có nghĩa là đã xác nhận dùng chung cả nước. Tra chữ, nghĩa và các cặp đã nhập trên máy. Chọn **Xem bản** theo mã để đối chiếu các bản quay khác nhau.

**ViSign:** 94/94 clip đủ điều kiện ghép, 84/84 nhãn có mẫu. API phát được 158/158 câu và 81/81 nhãn ngoài tập câu. Ba khóa `lạnh`, `làm ơn`, `có` trùng cả hai tập và trả về câu, tổng cộng **239 đầu vào khác nhau**. Dòng 4202 bị cách ly. Đây là số mẫu chạy được, không phải điểm chính xác ngôn ngữ.

Trong đó **94 đầu vào một clip** dùng 84 bản quay, giữ đủ thời lượng cả video và pose. **145 câu nhiều clip** chỉ có bản ghép pose. Cả 94 MP4 ViSign có pose tương ứng, nhưng không có điểm mặt trong 4.583 khung: đây là mẫu xem thử, cần người ký tại địa phương kiểm tra nghĩa, nét mặt và chuyển tiếp. Tải nền vẫn dùng băng thông, video lỗi có thể thử lại hoặc quay về Pose.

Trong QIPEDC, app ưu tiên bản hợp lệ **đúng vùng** trước bản không ghi vùng và loại mã của hai vùng còn lại. Với miền Bắc, bản đã duyệt và ViSign Thái Nguyên được ưu tiên. Với Trung/Nam, app tìm nguyên mục QIPEDC trước, rồi chọn từng phần; có thể dùng ViSign Thái Nguyên khi thiếu, chẳng hạn với `tôi`. Xem nguồn từng phần dưới trình phát. Câu ViSign có sẵn giữ thứ tự ký hiệu khi thay mẫu. Câu mới giữ từ lặp và báo cụm thiếu. Không coi hai mã cùng chữ là bằng chứng cùng nghĩa hoặc cùng người ký.

**Ngữ pháp cho câu mới:** VnCoreNLP tách từ, gắn nhãn và tìm quan hệ giữa các từ ngay trên máy. Bộ chuyển đổi dựa trên [năm nhóm quy tắc của Nguyễn Thị Bích Điệp](docs/superpowers/specs/2026-12-28-vsl-grammar-design.md): số đếm sau danh từ, động từ trước phủ định, bổ ngữ trước động từ, từ hỏi ở cuối và phủ định cuối câu. Có rút gọn theo ngữ cảnh, chẳng hạn `Khế thì chua` → `Khế chua`. Giữ cụm có sẵn như `không có`. Với câu hỏi nên nhập dấu `?`. Nếu cấu trúc chưa rõ hoặc việc đảo sẽ cắt đôi ký hiệu, app ghi **Xem từng từ · Theo thứ tự tiếng Việt**. Thiếu mẫu thì app nêu phần thiếu.

**Thời gian trong câu đơn:** Theo quy ước của dự án, app đưa cả cụm thời gian đã nhận diện lên đầu. `Hôm qua, tôi uống nước.`, `Tôi hôm qua uống nước` và `Tôi uống nước hôm qua` đều cho **HÔM QUA → TÔI → NƯỚC → UỐNG**. Với `Hôm qua tôi không uống nước`, `KHÔNG` đứng sau `UỐNG`. Một số cụm như `vé ngày mai` có thể chỉ ngày của vé nên được giữ cùng danh từ.

Để thử riêng ngữ pháp ngay cả khi thiếu pose, chạy `docker compose run --rm vsl gloss 'Cường không ăn táo.'`. Lệnh `gloss` cho trật tự dự kiến trước khi tra kho. `lookup` và `pose` vẫn dành cho mẫu có sẵn.

## Tra câu và xuất MP4 bằng CLI

Cần Python 3.10 trở lên (thư viện chuẩn), `ffprobe` và `ffmpeg` có `libx264` để tra cứu và xuất MP4. Phần [xem khung xương](#xem-khung-xương) dùng thêm thư viện riêng.

```bash
python3 -m vsl prepare
python3 -m vsl lookup 'Mắt tôi bị đau.' --output .vsl/previews/mat-toi-bi-dau.mp4
python3 -m vsl lookup 'Tôi không biết.' --output .vsl/previews/toi-khong-biet.mp4
python3 -m vsl lookup 'Tôi không biết à?'
python3 -m vsl review --output .vsl/review.json
```

`prepare` lấy câu nguồn, chỉ mục ZIP và 94 clip chính diện (khoảng 76,5 MB video) theo [bảng ghép Thái Nguyên](docs/research/visign-thai-nguyen.csv). Nếu Zenodo bỏ qua yêu cầu tải từng phần, công cụ dừng trước khi đọc cả ZIP. Khi kết nối bị ngắt, chạy lại để tiếp tục. Các tệp đã đạt kiểm tra SHA-256 (câu nguồn và chỉ mục) hoặc kích thước và CRC từ chỉ mục (clip) được dùng lại. Có thể chép thư mục `.vsl/` đã chuẩn bị sang máy ngoại tuyến. Mỗi lệnh nhận tùy chọn `--data THƯ_MỤC` thay cho `.vsl/`.

Riêng `python3 -m vsl prepare-qipedc` tải danh mục cho [API từ điển](DOCKER.md#2-tra-câu-hoặc-ký-hiệu). Thêm `--source /đường/dẫn/index.json` để nhập bản JSON gốc ngoại tuyến. Nếu API đang chạy, dùng `docker compose restart api` sau khi chuẩn bị. Các lệnh `lookup` và `pose` không lấy video QIPEDC.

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

Tệp này dùng được với nút **Mở tệp .pose** trong app. Mẫu `MẮT TÔI ĐAU` cho thấy chuyển động thân và tay, **không có điểm mặt**. Đối chiếu với MP4 khi duyệt. Để tạo từ điển phục vụ ô nhập thay vì xuất từng câu, dùng `.venv/bin/python -m vsl prepare-poses` sau `prepare`, rồi [khởi động API](DOCKER.md#2-tra-câu-hoặc-ký-hiệu).

## Hàng đợi duyệt

`review` in JSON ra stdout, hoặc lưu bằng `--output` và in số liệu tổng hợp. `queue` giữ riêng 178 dòng corpus ứng với 140 chuỗi, kèm từng mẫu ký liền nếu có. Đọc `file_status` theo thứ tự `files`, `issues` để biết lý do chặn. Dòng 4202 bị cách ly do câu nguồn dài nhưng đích chỉ có `KHÔNG`. Dòng 5905 dùng chung clip vẫn có thể xem. Không trộn `S010` và `S010_1` trong một chuỗi.

`priorities` xếp [50 nhãn cần xin thêm](docs/research/vsl-news-gaps.csv) theo số câu nguồn riêng chỉ thiếu nhãn đó (`sentences`). `htv_rows` đếm những dòng lời có chứa chữ, không đo số lần phiên dịch viên thực hiện ký hiệu. Xem [phương pháp và nguồn](docs/research/vie-vsl.md) và [đầu mối xin dữ liệu](docs/research/vsl-contacts.md).

## Nhận câu ký liên tục từ nguồn đã cấp quyền

Để **tự tạo pose ngay khi nhập** từng video có một người ký và đưa các cặp đã duyệt lên trang dịch, dùng `docker compose run --rm vsl prepare-pairs --source .vsl/local/samples.csv`. Xem [bảng tổng hợp, kiểm điểm mặt và khóa duyệt từng phiên bản](DOCKER.md#nhập-video-đóng-góp-và-duyệt-từng-cặp). Mỗi lần nhập thay cả danh mục đóng góp. Nạp lại bằng `docker compose restart api`.

### Tra và duyệt riêng bằng `--news`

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

- [Nghiên cứu webcam/video → pose → SignWriting](docs/research/vsl-webcam-signwriting.md): phân biệt lớp vẽ trực tiếp với phiên âm cả ký hiệu, cách lưu mốc và đánh giá trên người ký miền Bắc.
- [Từ điển QIPEDC](https://qipedc.moet.gov.vn/dictionary) · [giới thiệu nguồn ba miền](https://qipedc.moet.gov.vn/slang2) · [thiết kế B3 và đối chiếu mã](docs/superpowers/specs/2026-12-25-vsl-qipedc-design.md). Repo không kèm video hay pose QIPEDC. App dùng cặp cục bộ đã nhập hoặc mở video tại nguồn theo lựa chọn của người dùng.
- [ViSign-V1, Hoang Diep Nguyen và cộng sự](https://zenodo.org/records/23457803), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): `region_03`, góc `front`. Video mẫu rời ghép các clip nguyên vẹn theo thứ tự, bỏ âm thanh, mã hóa lại H.264.
- [Parallel-Corpus-Vie-VSL, BichDiep](https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/tree/f57558c3fa79ced8a961cba825157c573fd4c74d): câu nguồn `Vie10k.txt` và bảng đối chiếu dựa trên chú thích đích. Chỉ dùng cho nghiên cứu và giáo dục; trích dẫn kho khi sử dụng.
- `python3 -m unittest discover -s tests -v` chạy kiểm thử ngoại tuyến với ZIP nhỏ và video màu tạo tạm. Sau `uv sync --locked --python 3.11`, dùng `.venv/bin/python -m unittest discover -s tests -v` để chạy cả kiểm thử pose và API. Xem [kiểm nhận với dữ liệu thật](DOCKER.md#4-kiểm-nhận) và [thiết kế tra cứu cục bộ](docs/superpowers/specs/2026-12-24-vsl-local-api-design.md).
