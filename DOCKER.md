# Xem một câu ký hiệu Thái Nguyên bằng Docker Compose

`vsl` chạy CLI Python theo từng lệnh. `frontend` phục vụ ứng dụng Angular bằng nginx, chỉ tại `127.0.0.1:8080`. Trình duyệt đọc tệp `.pose` mà bạn thả vào. Hãy nhập câu tiếng Việt ở **dòng lệnh**, không dùng ô dịch trên trang. Cấu hình này thay cho stack Flask và VnCoreNLP cũ.

## 1. Lấy mã và dựng lần đầu

Cần Linux x86-64, Git, Docker Engine với BuildKit và Docker Compose. Cần mạng để lấy mã, dựng image lần đầu và chuẩn bị bộ đệm. Chạy từ bản checkout chứa `docker-compose.yml` và `uv.lock` của mốc này.

Khi clone mới, dùng `git clone --recurse-submodules URL THU_MUC` với URL hoặc đường dẫn tới repo chính **đã có commit này**, rồi vào `THU_MUC`. Để thử từ nhánh cục bộ, chạy `git clone --no-local --recurse-submodules . ../sign-translate-check` tại gốc repo. Không cần khóa SSH.

```bash
git submodule update --init --recursive
git submodule status
mkdir -p .vsl
export VSL_UID="$(id -u)" VSL_GID="$(id -g)"
docker compose config --quiet
docker compose build frontend vsl
docker compose run --rm vsl prepare
```

`git submodule status` phải có một dòng `frontend` bắt đầu bằng khoảng trắng và mã `928d49ffe223fccedca64162851d4951b9152ecc`, không có dấu `-` hoặc `+`.

`prepare` tải dữ liệu [theo README](README.md#chạy-thử) hoặc kiểm tra lại bản có sẵn. Chỉ `vsl` gắn `.vsl/` vào `/app/.vsl` khi chạy. Tạo thư mục trước bằng tài khoản hiện tại. Lặp lại lệnh `export` trong mỗi shell nếu UID/GID khác `1000:1000`. Đặt đầu ra bên trong `.vsl/` để giữ tệp sau khi container thoát.

Sau khi có hai image và bộ đệm, dùng thẳng các lệnh ở mục 2. Chỉ cần dựng lại dịch vụ có mã, phiên bản hoặc cấu hình image thay đổi. Khi không có cache Docker, bước `uv sync` có thể mất nhiều phút để tải các gói xử lý hình ảnh. Dùng `docker compose --progress plain build frontend vsl` nếu cần xem chi tiết trong lần dựng đầu.

## 2. Tạo và xem tệp

```bash
docker compose run --rm vsl lookup 'Mắt tôi bị đau.'
docker compose run --rm vsl pose 'Mắt tôi bị đau.' --output .vsl/poses/mat-toi-bi-dau.pose
docker compose up -d frontend
```

1. Tìm `.vsl/poses/mat-toi-bi-dau.pose` trên máy. Bật hiển thị tệp ẩn nếu cần. Tệp `.json` bên cạnh lưu nguồn, thứ tự clip, người ký, phiên bản, phép biến đổi và trạng thái duyệt. Chọn tên khác nếu đã có một trong hai tệp.
2. Mở [trang dịch](http://127.0.0.1:8080/sign/translate/) trên Chromium cửa sổ rộng. Nếu cần, chuyển sang chiều **văn bản → ký hiệu** và chế độ xem khung xương (`pose`, mặc định của bản mới).
3. Kéo **tệp `.pose`** vào khung dịch. Xem chuyển động ở bên phải. Các nhãn ngôn ngữ mặc định trên trang không xác định vùng của tệp bạn thả vào. nginx giới hạn nguồn mạng của trang; trình duyệt có thể báo chặn phông chữ và mã phân tích của upstream.
4. Dừng giao diện bằng `docker compose down`.

Để kiểm tra trích và ghép khi container **không có mạng**, thay lệnh `pose` bằng lệnh sau, dùng bộ đệm đã chuẩn bị:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/.vsl:/app/.vsl" "$(docker compose config --images vsl)" \
  pose 'Mắt tôi bị đau.' --output .vsl/poses/kiem-tra.pose
```

## 3. Đọc kết quả

Ví dụ dòng 316 là `preview`: `MẮT → TÔI → ĐAU`, ba clip `S010/front` ở Thái Nguyên. Ba clip có 47, 40 và 48 khung hình ở 30 fps. Thư viện ghép cắt bớt phần chuẩn bị và làm mượt chuyển tiếp. Trong lần thử này MP4 có 135 khung, còn `.pose` có 65 khung ở 30 fps. Tọa độ có thể chênh lệch nhỏ giữa các lần trích. Khung vuông được căn một lần cho toàn bộ câu để giữ trọn chuyển động. Đây là kiểm tra kỹ thuật, vẫn cần người sử dụng ký hiệu miền Bắc duyệt nghĩa.

Ở lượt thử trên máy, MediaPipe không nhận được điểm mặt trong cả ba clip; riêng `MẮT` chỉ phát hiện bàn tay phải ở 28/47 khung. Vùng mờ trên mặt che một phần ngón tay. Điểm sau nội suy không thay thế bằng chứng từ video gốc. Để đối chiếu với video ghép nguyên clip, chạy:

```bash
docker compose run --rm vsl lookup 'Mắt tôi bị đau.' --output .vsl/previews/doi-chieu.mp4
```

## 4. Phiên bản và cách nâng

Môi trường đã thử: Linux x86-64, Git 2.53.0, Docker Engine 29.8.1, Compose 5.5.1, FFmpeg 5.1.9 trong image `vsl`, Chromium 159 trên máy.

- **Giao diện:** [fork](https://github.com/hieuwwww/sign-translate-ui) của [sign/translate](https://github.com/sign/translate), `pose-viewer` 1.2.0 theo `package-lock.json`. Dựng bằng Node 22.22.1, phục vụ bằng nginx 1.28. `npm ci` không chạy các hook cài đặt, các bước tạo tài nguyên chạy riêng. Chỉ trong image build, Git chuyển các URL SSH công khai sang HTTPS. Xem [giấy phép](frontend/LICENSE.md).
- **Python:** image Python 3.11.15, uv 0.12.23, `pose-format[mediapipe]` 0.15.0, MediaPipe 0.10.21 và `spoken-to-signed` từ commit `293490b751046de3628ae4fad801a1c7e8c84246`. `pyproject.toml` và `uv.lock` chỉ phục vụ môi trường pose. Để nâng, sửa bản ghim trong `pyproject.toml`, chạy `uv lock --python 3.11`, `uv sync --locked --python 3.11` và `.venv/bin/python -m unittest discover -s tests -v`.
- **Nâng giao diện:** trong `frontend/`, kiểm tra `git remote -v`. Giữ `origin` là fork; nếu thiếu, thêm `git remote add upstream https://github.com/sign/translate.git`. Lấy `git fetch upstream` và tích hợp trên nhánh của fork. Chỉ cập nhật gitlink ở repo chính khi SHA đã có trên nhánh bền vững của fork. Không dùng `git submodule update --remote` khi dựng. Nếu lần đầu clone nông, cần `git fetch --unshallow origin` trước khi hợp nhất lịch sử.
- Mỗi lần nâng, dựng lại bằng Compose rồi thử clone đệ quy và xem câu mẫu từ đầu. Không thêm `.vsl/` hoặc `.venv/` vào Git.
