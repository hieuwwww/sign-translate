# Dịch hai chiều tiếng Việt và ký hiệu bằng Docker Compose

`frontend` phục vụ Angular và chuyển `/api/` đến FastAPI. Chỉ nginx mở cổng trên máy, tại `127.0.0.1:8080`. `api` chỉ tham gia mạng nội bộ Compose, đọc `.vsl/` ở chế độ chỉ đọc. `vsl` dùng chung image Python với `api` và có quyền ghi để chuẩn bị dữ liệu hoặc xuất tệp theo lệnh.

## 1. Lấy mã và dựng lần đầu

Cần Linux x86-64, Git, Docker Engine 25+ với BuildKit và Docker Compose 2.20.2+ (`start_interval`). Cần mạng để lấy mã, dựng image lần đầu và tải dữ liệu. Chạy từ bản checkout chứa `docker-compose.yml` và `uv.lock` của mốc này.

Khi clone mới, dùng `git clone --recurse-submodules URL THU_MUC` với URL hoặc đường dẫn tới repo chính **đã có commit này**, rồi vào `THU_MUC`. Để thử từ nhánh cục bộ, chạy `git clone --no-local --recurse-submodules . ../sign-translate-check` tại gốc repo. Không cần khóa SSH.

```bash
git submodule update --init --recursive
git submodule status
mkdir -p .vsl
export VSL_UID="$(id -u)" VSL_GID="$(id -g)"
docker compose config --quiet
docker compose build frontend vsl
docker compose run --rm vsl prepare
docker compose run --rm vsl prepare-poses
docker compose run --rm vsl prepare-qipedc
docker compose run --rm vsl prepare-motion
docker compose run --rm vsl prepare-grammar
```

`git submodule status` phải có một dòng `frontend` bắt đầu bằng khoảng trắng và mã `928d49ffe223fccedca64162851d4951b9152ecc`, không có dấu `-` hoặc `+`.

`prepare` [lấy dữ liệu nguồn](README.md#tra-câu-và-xuất-mp4-bằng-cli) hoặc kiểm tra lại bản có sẵn. `prepare-poses` chạy ngoại tuyến, trích từng clip và lưu cặp `.pose`/`.json` theo `lexicon/region_03/<người ký>/<nhãn>` trong `.vsl/`. Mỗi mục liên kết với tệp nguồn, chỉ mục ViSign, phiên bản bộ trích và mã kiểm tra. `readable` đếm pose đọc được; `usable` đếm mẫu đủ khung tay để ghép. Khi đo lần đầu, cả hai đều là 94, `issues` rỗng. Lần hai `reused=94`, `extracted=0`.

`prepare-qipedc` chỉ lấy danh mục từ QIPEDC và lưu `.vsl/qipedc/index.json`. Kết quả mong đợi: `total=4362`, `selected=3293`, `labels=3275`. Nếu nguồn thay đổi nội dung đã ghim, lệnh sẽ dừng và giữ bản cũ. Để chuẩn bị ngoại tuyến, đặt bản JSON gốc đúng phiên bản tại `.vsl/ban-sao.json` rồi chạy `docker compose run --rm vsl prepare-qipedc --source .vsl/ban-sao.json`. Thao tác này không đọc bảng Excel, không tải video hay ảnh.

Tạo `.vsl/` bằng tài khoản hiện tại. Lặp lại lệnh `export` trong mỗi shell nếu UID/GID khác `1000:1000`. Đặt đầu ra bên trong `.vsl/` để giữ tệp sau khi container thoát. Dùng `docker compose --progress plain build frontend vsl` để xem chi tiết khi tải gói lần đầu. Nếu đã có hai image và bản sao `.vsl/Vie10k.txt`, `.vsl/lexicon/` cùng `.vsl/qipedc/index.json` đúng phiên bản, có thể đi thẳng tới mục 2 kể cả trên máy không có MP4 hoặc chỉ mục ZIP.

### Ngữ pháp và VnCoreNLP cục bộ

Nếu đã có kho B5, chỉ cần dựng lại `frontend` và `vsl`, chạy `docker compose run --rm vsl prepare-grammar` rồi `docker compose up -d --wait --force-recreate api frontend`. Lệnh chuẩn bị tải [VnCoreNLP 1.2](https://github.com/vncorenlp/VnCoreNLP/tree/62bbc58fe5d113c898eae112656be97dcf50b3a0), giấy phép, mô hình và hai tệp cây cú pháp vào `.vsl/vncorenlp/`, kiểm SHA-256 và dùng lại tệp đúng. Có thể chép cả thư mục này sang máy ngoại tuyến. API nạp một bộ `wseg,pos,parse` trong tiến trình Python qua JPype và Java 21 của `jdk4py` (heap tối đa 2 GiB). Khi dịch không cần mạng hay cổng Java riêng.

Thử riêng chuyển đổi văn bản, không phụ thuộc kho pose:

```bash
docker compose run --rm vsl gloss 'Tôi không uống nước.'
# Hoặc trên máy Linux, tại gốc dự án:
uv sync --locked --python 3.11
.venv/bin/python -m vsl prepare-grammar
.venv/bin/python -m vsl gloss 'Cường ăn mấy quả táo?'
```

Kết quả lần lượt là `Tôi nước uống không` và `Cường táo ăn mấy`. Để kiểm tra **API đang chạy**, dùng yêu cầu `compose` ở mục 2: `labels` phải là `TÔI, NƯỚC, UỐNG, KHÔNG`. Nếu thiếu mô hình hoặc không nạp được, API vẫn tra mẫu và dùng quy tắc phủ định ba cụm của B5. Kiểm `docker compose logs api`, chạy lại `prepare-grammar` và `docker compose restart api`. Khi phân tích không khớp toàn câu, giữ thứ tự nhập. Giới hạn phân tích là 48 tiếng, một câu đơn; giữ cả dấu hỏi cuối câu khi nhập.

**Thử rút gọn:** `docker compose run --rm vsl gloss 'viết bằng bút chì'` cho `viết bút chì`. Ghép mẫu chỉ dùng trọn từ đã tách. Để thử cả phát pose, dùng `viết bằng bút bi` sau khi nhập `W00381`.

**Đối chiếu nguồn:** xem [checklist từng luật, ví dụ và phần còn thiếu](docs/research/vsl-rule-checklist.md) theo bảng 1.1, 3.3–3.13 và trang 54–55 [luận án](VSL-DIC/uftai-ve-tai-day30075.pdf). `syntax.json` ghi các cặp cấu trúc trích từ [kho 10.000 cặp](https://github.com/BichDiep/Parallel-Corpus-Vie-VSL/tree/f57558c3fa79ced8a961cba825157c573fd4c74d), kèm số dòng từ 1. Có 82 cặp có cây rỗng, 8.039 cặp cấu trúc khác nhau, 474 cấu trúc nguồn có nhiều đích và 142 dòng thay đổi số lần xuất hiện của các từ phủ định. Đây là dữ liệu đối chiếu; không tự động áp dụng các mẫu đó như 8.025 luật gốc. Ví dụ dòng 1.461 mất `không`, dòng 2.873 có thứ tự khác bảng 3.8.

### Nhập pose QIPEDC và lập chỉ mục webcam

Khi có quyền tải và trích cho thử nghiệm cục bộ, thay `CAN_CU_NOI_BO` bằng tham chiếu nội bộ. Chạy thử vài mã trước, sau đó chạy cả lô với cùng tham chiếu. Lệnh không có `--code` duyệt 3.293 mã miền Bắc và không ghi vùng, có thể cần nhiều giờ và nhiều GB trống. Chỉ định `--code` để nhập mã bất kỳ trong cả 4.362 mã.

```bash
docker compose run --rm vsl prepare-qipedc-poses --rights-ref CAN_CU_NOI_BO --jobs 2 \
  --code D0151B --code W00432 --code W03990 --code W01122B --code W01122T --code W01122N --code W01122
docker compose run --rm vsl prepare-qipedc-poses --rights-ref CAN_CU_NOI_BO --jobs 3 \
  > .vsl/qipedc/import.json 2> .vsl/qipedc/import.log
docker compose run --rm vsl prepare-motion
docker compose restart api  # nếu dịch vụ đang chạy
```

**Bổ sung miền Trung và miền Nam** khi đã có danh mục và lô mặc định. Đoạn Bash sau lấy 1.069 mã `T`/`N` từ JSON đã ghim; CLI kiểm lại danh mục và dùng lại cặp đúng nếu chạy tiếp. Có thể bỏ qua bước này khi chỉ cần miền Bắc. Lập chỉ mục webcam v5 vẫn chỉ dùng phạm vi cũ; nếu đã có v5 thì chỉ cần nạp lại API sau khi thêm `T`/`N`.

```bash
mapfile -t codes < <(python3 -c 'import json
for row in json.load(open(".vsl/qipedc/index.json", encoding="utf-8"))["data"]:
    if row["_id"].endswith(("T", "N")):
        print("--code=" + row["_id"])')
if (( ${#codes[@]} == 1069 )); then
  docker compose run --rm vsl prepare-qipedc-poses --rights-ref CAN_CU_NOI_BO --jobs 3 \
    "${codes[@]}" > .vsl/qipedc/regions.json 2> .vsl/qipedc/regions.log
else
  echo 'Kiểm tra lại danh mục QIPEDC trước khi nhập.' >&2
fi
docker compose up -d --wait --force-recreate api frontend
```

- Mỗi mã có `.mp4`, `.pose` và `.json` trong `.vsl/qipedc/media/`. Pose trích từ chính MP4 phát, giữ đầy đủ khung và điểm mặt. API chỉ nhận mã có bản ghi hoàn tất. Công cụ giả định một người ký trong video minh họa; đây không phải kiểm duyệt thủ công từng video hay xác nhận vùng Thái Nguyên.
- Chỉ chạy một lô tại một thời điểm (`--jobs` từ 1 đến 4). Chạy lại cùng lệnh sau gián đoạn hoặc lỗi mạng để kiểm mã và dùng lại cặp đúng. Dùng `--refresh --code MÃ` nếu cần tải lại một bản. Dừng trước khi dung lượng trống xuống dưới 2 GiB. Xem `extracted` + `reused` là số tạo được, `ready` là số dùng được, `pending` gồm bản thiếu điểm mặt hoặc bị loại, `issues` là lỗi theo mã (mã thoát 2). Không dùng `prepare-pairs` cho lô này.
- Nếu phát hiện nhiều người ký, mặt bị che hoặc bản có vấn đề, dừng API, tạo tệp rỗng `.vsl/qipedc/media/MÃ.exclude`, lập lại chỉ mục và mở lại dịch vụ. Mã đó không còn dùng làm cặp, thành phần ghép hoặc mẫu webcam. Danh mục gốc vẫn cho xem nguồn trực tuyến như mục chưa nhập. Nếu rút quyền xử lý, dừng dịch vụ và loại dữ liệu liên quan trước khi chạy lại.
- `prepare-motion` đọc pose ViSign, cặp QIPEDC hoàn tất và cặp đóng góp đã duyệt. `.vsl/signwriting.jsonl` ghi mỗi bản quay có tay quan sát được trên một dòng, gồm `version`, `id`, `pose_sha256`, `fsw` và `times` (giây). Kiểm `drafts` và `missing_drafts` trong báo cáo. Một ký hiệu có thể có nhiều sự kiện. Bản nháp không phải nhãn đã duyệt.
- `.vsl/motion.npz` v5 lưu đặc trưng sau khi lọc tay nghỉ, mã và dấu kiểm pose của mẫu từ, gồm **má** (`W02144`) và **mẹ** (`W02110`) nếu có. `eligible`, `usable`, `skipped` chỉ đếm mẫu từ; `qipedc_ready` đếm các cặp QIPEDC. Có bản nháp không đồng nghĩa với đủ điều kiện nhận dạng. API không dùng tệp nháp để tra đáp án.
- Khi lập kho và khởi động API, hệ thống đọc cả MP4 và pose QIPEDC để kiểm SHA-256. Nếu một tệp đổi nội dung dù giữ nguyên kích thước, cặp đó bị loại cả khi còn chỉ mục cũ. Kho lớn có thể mất thêm thời gian khởi động. Chờ `docker compose up -d --wait api frontend` báo dịch vụ sẵn sàng.
- **Nâng cấp:** chạy `docker compose build frontend vsl`, `docker compose run --rm vsl prepare-motion` rồi `docker compose up -d --wait --force-recreate api frontend`. API bỏ qua chỉ mục v4 trở về trước. Lệnh dùng lại pose đã kiểm, không cần trích lại video. Sau mỗi lần nhập, sửa hay loại mẫu, lập lại chỉ mục rồi khởi động lại API.

## 2. Tra câu hoặc ký hiệu

```bash
docker compose up -d --wait api frontend
curl -sS http://127.0.0.1:8080/api/health
```

Mở **[trang dịch](http://127.0.0.1:8080/sign/translate/)**, nhập `Mắt tôi bị đau.` hoặc `bác sĩ`, nhấn **Dịch**. Khi thiết bị bật giảm chuyển động, nhấn **Phát** để bắt đầu. Nếu còn thấy giao diện B1, để tab mở vài giây rồi tải lại: worker cũ kiểm tra `ngsw.json`, nhận 404 và tự gỡ. Dừng bằng `docker compose down`.

Để xem chậm, chọn **Tốc độ** bên cạnh nút phát (0,25× đến 1,5×, mặc định 0,75×). Thử `ông bà`, `cấp cứu`, `đặc biệt` và `xin lỗi`. Với cặp đã nhập, đổi **Pose / Video** hoặc chọn **Xem bản** theo mã. Mục chưa có cặp chỉ lấy video từ `https://qipedc.moet.gov.vn/videos/{id}.mp4` sau khi bấm **Xem video QIPEDC**. Văn bản chỉ gửi tới API cục bộ. Khi ngoại tuyến, vẫn tra được nghĩa và xem cặp cục bộ.

API trả `{"status":"ready","usable":94,"total":94}` khi đủ dữ liệu **pose ViSign** lúc khởi động. `partial` nghĩa là chỉ một số mẫu dùng được; `unavailable` nghĩa là thiếu bộ câu hoặc không có mẫu đạt. Trạng thái Docker `healthy` cho biết máy chủ phản hồi. Kiểm riêng QIPEDC bằng lệnh bên dưới.

| Phản hồi khi dịch | Cách xử lý |
|---|---|
| 422 | Nhập một từ hoặc câu có nội dung, tối đa 500 ký tự. |
| 404 `not_found` | Thử một ví dụ có sẵn; kiểm tra dấu tiếng Việt và dấu hỏi. |
| 404 `missing_parts` | `words` là các từ trước khi rút gọn, `gloss` là thứ tự dự kiến, `missing` là các cụm chưa có mẫu phù hợp. `viết bằng bút chì` thiếu nguyên `bút chì`. `Bạn đi bằng xe đạp không?` thiếu `bằng` vì mẫu so sánh không phù hợp. Không có pose một phần. |
| 422 `too_long` | Chia nhỏ câu ghép (tối đa 12 đoạn, 1.800 khung kể cả chuyển tiếp). |
| 409 `blocked` hoặc `ambiguous` | Mẫu cần đối chiếu nghĩa hoặc có nhiều cách ký. Không thay bằng cách ghép khác. |
| 503 `unavailable` | Kiểm tra `docker compose ps` và `/api/health`. Nếu báo thiếu hoặc hỏng dữ liệu, chạy các lệnh phục hồi dưới đây. |

```bash
docker compose run --rm vsl prepare         # khi thiếu hoặc hỏng câu, chỉ mục hay MP4
docker compose run --rm vsl prepare-poses   # kiểm và trích lại mục thiếu, hỏng hoặc lỗi thời
docker compose run --rm vsl prepare-qipedc  # khi /api/dictionary báo thiếu hoặc hỏng danh mục
docker compose restart api                  # nạp lại chỉ mục sau khi sửa
```

Nếu `prepare-poses` trả mã 2, đọc `issues` theo người ký và nhãn. Mẫu thiếu khung tay cần kiểm tra lại nguồn. Mỗi lần tra, API kiểm mã tệp pose theo chỉ mục đã nạp; mất `TÔI (S010)` sẽ chặn câu có mẫu đó dù còn `TÔI (S010_1)`. Câu đủ dữ liệu vẫn chạy. Nếu chỉ mất kết nối, dùng `docker compose up -d --wait api frontend` rồi nhấn **Dịch** lại.

`POST /api/translate` và `POST /api/dictionary` nhận JSON gồm `text` và tùy chọn `region`: `B` (mặc định), `T` hoặc `N`. Giá trị khác trả `422`. Khi dịch thành công, nội dung là `application/pose`; `X-VSL-Metadata` là JSON ASCII mô tả kết quả. Ví dụ lưu vào tệp tạm mới:

```bash
out="$(mktemp --suffix=.pose)"
curl --fail -sS -D - -H 'Content-Type: application/json' \
  --data '{"text":"Mắt tôi bị đau."}' http://127.0.0.1:8080/api/translate -o "$out"
curl --fail -sS -D - -H 'Content-Type: application/json' -H 'X-VSL-Playback: paired' \
  --data '{"text":"xin lỗi"}' http://127.0.0.1:8080/api/translate -o /dev/null
curl --fail -sS -D - -H 'Content-Type: application/json' -H 'X-VSL-Playback: compose' \
  --data '{"text":"Tôi không uống nước."}' http://127.0.0.1:8080/api/translate -o /dev/null
curl --fail -sS -H 'Content-Type: application/json' \
  --data '{"text":"ÔNG_BÀ"}' http://127.0.0.1:8080/api/dictionary
curl --fail -sS -H 'Content-Type: application/json' -H 'X-VSL-Playback: compose' \
  --data '{"text":"đặc biệt","region":"T"}' http://127.0.0.1:8080/api/dictionary
curl --fail -sS -D - -H 'Content-Type: application/json' -H 'X-VSL-Playback: compose' \
  --data '{"text":"đặc biệt","region":"N"}' http://127.0.0.1:8080/api/translate -o /dev/null
```

Với `X-VSL-Playback: paired`, một bản quay khớp có thêm `video_id` và `coverage`. App hiển thị **Pose** mặc định, tải nền `GET /api/videos/{video_id}.mp4` (hỗ trợ `Range`) và chuyển **Video** đúng vị trí. Sau mỗi vòng, khung cuối dừng khoảng 500 ms thực. Mẫu đóng góp đủ điều kiện trả `kind: "continuous"`, `status: "approved"`. Nhiều mẫu được duyệt cùng khớp trả 409. Danh mục đóng góp hỏng trả 503; kiểm và chạy lại `prepare-pairs` trước khi khởi động lại API. Không gửi tiêu đề phát và không chỉ định `region` thì API giữ kết quả B2.

Khi nạp danh mục, nếu MP4 đóng góp thiếu hoặc sai mã kiểm tra, API chỉ trả pose đã duyệt còn hợp lệ. Nếu thiếu dữ liệu câu tiếng Việt, API tạm ngừng phục vụ các video đóng góp vì không thể kiểm tra các câu bị cách ly. Mỗi yêu cầu MP4, kể cả `Range`, cần chỗ tạm trong container bằng dung lượng clip. API kiểm tra và gửi cùng một bản sao, rồi dọn bản sao khi kết thúc yêu cầu. Kho `.vsl/` vẫn được gắn chỉ đọc.

`POST /api/dictionary` trả `200` với `source: "QIPEDC"` và `entries` (ở đây có `D0151B`, `region: "B"`). `region: null` là không ghi vùng. Danh sách rỗng nghĩa là không khớp nguyên mục; `422` là sai đầu vào, `503` là chưa có danh mục hợp lệ. Giao diện tra thêm nguyên văn khi `/api/translate` trả `404 not_found` hoặc phát được pose. Lỗi QIPEDC không chặn pose. Câu bị chặn, lỗi dịch vụ hay lỗi giải mã không chuyển sang nguồn khác.

`X-VSL-Playback: compose` hoặc chỉ định `region` khi dịch sẽ bật tra cặp từ điển (`kind: dictionary`) và ghép (`kind: composed`). Miền Bắc ưu tiên bản duyệt và ViSign. Với Trung/Nam, API tìm nguyên mục QIPEDC trước, sau đó có thể thay từng ký hiệu trong chuỗi ViSign theo thứ tự đã có. Trong QIPEDC ưu tiên mã thuộc vùng đã chọn, sau đó đến mã không ghi vùng. Ví dụ trên trả `W01122T` trước `W01122` khi tra, và phát `W01122N` khi dịch nếu có cặp hợp lệ. `/api/dictionary` với tiêu đề `compose` trả `paired` theo mã. Gửi thêm `X-VSL-Entry: W01122` khi dịch `đặc biệt` để chọn bản không ghi vùng. Mã phải thuộc mục và phạm vi vùng đang tra.

`parts` và `labels` theo thứ tự phát; xem nguồn và vùng thực của từng phần, kể cả mẫu ViSign dự phòng từ Thái Nguyên. `rule` ghi phép chuyển chính: `negative` (phủ định cuối), `object` (bổ ngữ trước động từ), `number` (số đếm), `question` (từ hỏi), `reduced` (rút gọn), `literal` (giữ thứ tự tiếng Việt) hoặc `corpus` (giữ thứ tự ký hiệu của câu mẫu ViSign khi thay mẫu theo vùng). Ví dụ `Ai nói thế?` ở miền Trung trả `NÓI → AI` với `rule: "corpus"`.

Nếu `kind: "composed"` chỉ có một phần và có cặp đã xác minh, API trả nguyên pose cùng `video_id` của bản quay đó. Thử `đặc biệt!` hoặc `Chạy!` ở miền Trung. Với nhiều phần, API chỉ trả pose ghép, giữ thời lượng từng mẫu, căn vai ở 30 fps và thêm bốn khung chuyển tiếp mỗi chỗ nối.

### Nhận một từ hoặc cả câu từ camera và video

1. Mở trang dịch ở `127.0.0.1` trên Chromium hỗ trợ WebGL và OffscreenCanvas. Bấm **Đổi chiều**, chọn **Một từ** hoặc **Cả câu**. Mỗi lượt chỉ có một người ký, thấy rõ cả hai vai và tay. MediaPipe Holistic 0.5.1675471629 và Hands chạy trên máy, tải từ chính frontend khi bắt đầu dùng.
2. **Mở video** nhận một tệp tối đa 100 MiB, dài 0,3–8 giây cho từ hoặc 0,5–16 giây cho câu. Đã thử WebM (VP8), MP4 và MOV (H.264) trên Chromium. Các định dạng khác phụ thuộc bộ giải mã của trình duyệt. Với WebM thiếu thời lượng, ứng dụng thử tua để tìm điểm cuối. Tệp chỉ có tiếng, không đọc được hình hoặc không xác định được thời lượng sẽ báo lỗi. Video được đọc theo thời gian gốc khoảng 15 khung/giây, mỗi lần một khung. Có thể **Hủy** hoặc xem lại rồi **Đóng video**. Không cần quyền camera.
3. **Bật camera** yêu cầu quyền webcam, không dùng micro. Bấm **Bắt đầu ký** rồi **Kết thúc** trong 8 hoặc 16 giây tương ứng. Chỉ hình xem trước webcam phản chiếu. Quá hạn sẽ bỏ đoạn. **Tắt camera**, đổi chiều hoặc rời trang dừng luồng và hủy yêu cầu đang chờ.
4. Cả hai nguồn chỉ gửi JSON `times` (giây tăng dần) và `frames` (44 điểm `[x,y,độ tin cậy]` theo pixel: hai vai, 21 điểm tay trái, 21 điểm tay phải). Không gửi hình, tên tệp, điểm mặt hoặc âm thanh. API không ghi đoạn vào kho. `422` nếu thiếu điểm hoặc sai dữ liệu, `503` khi không có mẫu dùng được, `suggestions: []` khi không đủ gần.
5. `POST /api/suggest` (5–180 khung, 0,2–8 giây) lọc theo sự kiện, so cổ tay và ngón trên 24 mốc, trả tối đa ba từ. `POST /api/sentence` (8–360 khung, 0,4–16 giây) so động từ có hướng trước, sau đó lọc và căn chuỗi ViSign nếu cần. Mỗi gợi ý câu có `text`, `method`, `source`, `labels`, `references`. Đây là tập đóng, chưa đo trên người mới.
6. Cả hai API trả thêm `signwriting: {fsw, times}` khi thành công, kể cả khi `suggestions` rỗng. Mở **SignWriting nháp** để xem từng hình tay từ phía người ký và **Mã FSW của lượt ký** để đọc chuỗi. Mỗi cụm cách nhau bằng một dấu cách ứng với một mốc trong `times`. Phông Sutton có sẵn trong ảnh frontend. Khi đóng video hoặc tắt camera, giao diện xóa kết quả.
7. Thả lỏng tay thấp ở đầu và cuối lượt. Hệ thống xét từng tay, lọc tư thế thấp và yên từ 0,2 giây kể cả giữa câu, giữ tư thế giơ tay đứng yên trong lượt ký và không vẽ mũi tên qua chỗ mất tay. Nếu hai khung cách nhau quá 0,5 giây hoặc quá nửa thời lượng ghi, API trả `422` và yêu cầu ký lại. Hai tư thế đứng yên trước và sau lúc mất dấu tay cũng không đủ để suy ra chuyển động. Vẫn có thể nghỉ giữa các ký hiệu khi camera tiếp tục ghi hình.

Khi khởi động, API cũng đọc pose QIPEDC từ các cặp hợp lệ `D0138`, `D0139`, `D0141`, `D0142`, `W04056B` để so hướng của động từ “yêu”. Xem [điều kiện dữ liệu](docs/research/vsl-reverse.md) và [phép kiểm SignWriting](docs/research/vsl-events.md).

### Nhập video đóng góp và duyệt từng cặp

Đặt MP4 có **một người ký** trong `.vsl/local/`, cắt sẵn khung hình nếu có người dẫn. Lập bảng UTF-8 `.vsl/local/samples.csv` cho **toàn bộ** kho đóng góp, ví dụ:

```csv
id,source,permission,rights_ref,region,signer,text,file,sign_start,sign_end,review,reviewer,review_key
tn-01,Nguồn thử nghiệm,pending,,Thái Nguyên,P01,Xin chào.,video/clip.mp4,1.4,3.0,pending,,
```

1. Điền `permission=allowed` và `rights_ref` khi có quyền xử lý và phát nội bộ; dùng `id` duy nhất, đường dẫn tương đối từ CSV. Mốc ký tính bằng giây từ khung đầu, lấy `[sign_start,sign_end)`. Để trống cả hai nếu lấy toàn clip. Có thể thêm `speech_start,speech_end` để ghi mốc lời. Dòng mẫu chưa có quyền nên sẽ bị loại.
2. Chạy một lần nhập tại một thời điểm: `docker compose run --rm vsl prepare-pairs --source .vsl/local/samples.csv`. Hoặc `.venv/bin/python -m vsl prepare-pairs --source .vsl/local/samples.csv` trên máy. Công cụ xuất MP4 H.264 không tiếng, đưa video có nhịp khung biến thiên về 30 fps và trích pose **từ MP4 sẽ phát**. Xem `items`, `issues`, `pending` và tỷ lệ khung có mặt, tay trái, tay phải, ít nhất một tay trong `coverage`.
3. Mở `.vsl/pairs/<video_sha256>.mp4` và `.vsl/pairs/<pose_sha256>.pose` theo báo cáo. Sau khi đối chiếu nghĩa, vùng, người ký, nét mặt và chuyển động, người duyệt điền `review=approved`, `reviewer` và chép `review_key` của chính cặp đã xem. Chạy lại lệnh; cặp không đổi được tính vào `reused`. Đổi nội dung, người ký, chữ hoặc mốc thì cần duyệt lại. Chỉ mẫu Thái Nguyên đã duyệt có phát hiện mặt mới vào `ready`. Không ghi đè nguồn, không đưa dữ liệu thử vào bảng chính.
4. Sau khi kiểm tra báo cáo, chạy `docker compose run --rm vsl prepare-motion` để cập nhật bản nháp rồi `docker compose restart api`. Lệnh nhập **thay** danh mục, không cộng dồn: những dòng lỗi trả mã 2 và bị loại, dòng hợp lệ vẫn được ghi. Bảng sai cấu trúc hoặc bị gián đoạn trước lúc thay `index.json` thì bản cũ còn hiệu lực. Khi rút quyền, `docker compose stop api` trước, bỏ dòng khỏi bảng, nhập lại, lập lại chỉ mục và xác nhận đã loại rồi `docker compose up -d --wait api frontend`. Tệp cũ ngoài danh mục không được phục vụ; tự quản lý thời hạn lưu trên máy.

Nếu mốc ký rơi vào khoảng mất khung, công cụ giới hạn thời lượng theo mốc kết thúc đã chọn và báo lỗi khi lệch quá một khung. Khi nhập lại, cặp 30 fps từng bị đổi nhịp và lệch quá một khung sẽ được trích lại; kiểm tra `review_key` mới trước khi duyệt.

## 3. Xuất tệp riêng và đối chiếu video

Nếu cần tệp có JSON truy nguyên, CLI B1 vẫn dùng MP4 và chỉ mục ZIP từ `prepare`. Chọn tên khác nếu đã có tệp đầu ra hoặc JSON cùng tên.

```bash
docker compose run --rm vsl lookup 'Mắt tôi bị đau.'
docker compose run --rm vsl pose 'Mắt tôi bị đau.' --output .vsl/poses/mat-toi-bi-dau.pose
```

Chọn **Mở tệp .pose** hoặc kéo `.vsl/poses/mat-toi-bi-dau.pose` vào vùng dịch. Bật hiển thị tệp ẩn nếu cần. Tệp chỉ được đọc trong trình duyệt. JSON bên cạnh lưu nguồn, thứ tự clip, người ký, phiên bản, phép biến đổi và trạng thái duyệt.

Để kiểm tra trích và ghép khi container **không có mạng**, thay lệnh `pose` bằng lệnh sau, dùng bộ đệm đã chuẩn bị:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/.vsl:/app/.vsl" "$(docker compose config --images vsl)" \
  pose 'Mắt tôi bị đau.' --output .vsl/poses/kiem-tra.pose
```

Ví dụ dòng 316 là `preview`: `MẮT → TÔI → ĐAU`, ba clip `S010/front` ở Thái Nguyên. Ba clip có 47, 40 và 48 khung hình ở 30 fps. Thư viện ghép cắt bớt phần chuẩn bị và làm mượt chuyển tiếp. Trong lần thử này MP4 có 135 khung, còn `.pose` có 65 khung ở 30 fps. Tọa độ có thể chênh lệch nhỏ giữa các lần trích. Khung vuông được căn một lần cho toàn bộ câu để giữ trọn chuyển động. Đây là kiểm tra kỹ thuật, vẫn cần người sử dụng ký hiệu miền Bắc duyệt nghĩa.

Ở lượt thử trên máy, MediaPipe không nhận được điểm mặt trong cả ba clip; riêng `MẮT` chỉ phát hiện bàn tay phải ở 28/47 khung. Vùng mờ trên mặt che một phần ngón tay. Điểm sau nội suy không thay thế bằng chứng từ video gốc. Để đối chiếu với video ghép nguyên clip, chạy:

```bash
docker compose run --rm vsl lookup 'Mắt tôi bị đau.' --output .vsl/previews/doi-chieu.mp4
```

## 4. Kiểm nhận

Khi app đang chạy và có bộ dữ liệu đã chuẩn bị, kiểm tra từ gốc repo với uv, FFmpeg và Node.js 22.22.1. Hai lệnh `npm` và `playwright-core install` cần mạng nếu máy chưa có các gói và Chromium. Bài kiểm giao diện cần năm mã thử ở mục 1, chỉ mục chuyển động đã nạp và tệp B1 ở mục 3; có thể đặt `VSL_POSE` trỏ tới tệp `.pose` hợp lệ khác.

```bash
uv sync --locked --python 3.11
.venv/bin/python -m unittest discover
.venv/bin/python -m tests.check_coverage
tools="$(mktemp -d)"
npm install --prefix "$tools" playwright-core@1.65.1
"$tools/node_modules/.bin/playwright-core" install chromium
NODE_PATH="$tools/node_modules" node tests/local-ui.cjs
NODE_PATH="$tools/node_modules" node tests/regional.cjs  # cần VnCoreNLP và cặp cả ba miền
NODE_PATH="$tools/node_modules" node tests/reverse.cjs
```

Các phép đối chiếu dùng kho ViSign và QIPEDC gốc, trước khi thêm bản đóng góp trùng chữ. `tests.check_coverage` kiểm B2, `paired` và `compose`: 94/94 pose, 84/84 nhãn, 158/158 câu, 81/81 nhãn ngoài tập câu, 3/3 trường hợp trùng ưu tiên câu, 4202 trả `409 blocked`. Chế độ cặp kiểm thêm 94 đầu vào có pose toàn đoạn và video (`206`), 145 câu chỉ ghép pose. `tests/local-ui.cjs` thử trình phát, bàn phím, mở tệp, 320 px, câu mới, đổi mã và phát video chỉ khi bấm ở kho chưa nhập (MP4 màu thay cho mạng ngoài). Kiểm webcam phát MP4 `D0151B` cục bộ qua luồng camera giả lập, chạy mô hình thật, thử từ chối/cấp quyền muộn và đổi chiều giữa yêu cầu. Không cần camera vật lý cho bài kiểm này.

## 5. Phiên bản và cách nâng

Môi trường đã thử: Linux x86-64, Git 2.53.0, Docker Engine 29.8.1, Compose 5.5.1, FFmpeg 5.1.9 trong image `vsl`, Chromium 159 trên máy.

- **Giao diện:** [fork](https://github.com/hieuwwww/sign-translate-ui) của [sign/translate](https://github.com/sign/translate), `pose-viewer` 1.2.0 theo `package-lock.json`. Dựng bằng Node 22.22.1, phục vụ bằng nginx 1.28. Docker dùng trình dựng, theme và thư viện của fork với mã Angular trong `local-ui/` của repo chính. `npm ci` tắt hook cài đặt. Chỉ trong image build, Git chuyển các URL SSH công khai sang HTTPS. Xem [giấy phép](frontend/LICENSE.md).
- **Python:** image Python 3.11.15, uv 0.12.23, `pose-format[mediapipe]` 0.15.0, MediaPipe 0.10.21 và `spoken-to-signed` từ commit `293490b751046de3628ae4fad801a1c7e8c84246`. `pyproject.toml` và `uv.lock` khóa môi trường pose, FastAPI, Uvicorn và các gói kiểm thử. Để nâng, sửa bản ghim trong `pyproject.toml`, chạy `uv lock --python 3.11`, `uv sync --locked --python 3.11` và `.venv/bin/python -m unittest discover -s tests -v`. Dựng lại `vsl`, kiểm tra lại `prepare-poses` và chạy `docker compose up -d --wait api frontend`.
- **Nâng giao diện:** trong `frontend/`, kiểm tra `git remote -v`. Giữ `origin` là fork; nếu thiếu, thêm `git remote add upstream https://github.com/sign/translate.git`. Lấy `git fetch upstream` và tích hợp trên nhánh của fork. Chỉ cập nhật gitlink ở repo chính khi SHA đã có trên nhánh bền vững của fork. Không dùng `git submodule update --remote` khi dựng. Nếu lần đầu clone nông, cần `git fetch --unshallow origin` trước khi hợp nhất lịch sử.
- Mỗi lần nâng, dựng lại bằng Compose rồi thử clone đệ quy và xem câu mẫu từ đầu. Không thêm `.vsl/` hoặc `.venv/` vào Git.
