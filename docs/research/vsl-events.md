# Từ chuyển động đến SignWriting nháp và gợi ý tiếng Việt

Ngày 30/12/2026 · [Trình chiếu ngoại tuyến](../vsl-slides.html) · [Cách dựng dịch vụ](../../DOCKER.md#nhận-một-từ-hoặc-cả-câu-từ-camera-và-video)

**Mỗi bản quay còn sự kiện tay sau khi lọc nghỉ có một chuỗi SignWriting kèm thời gian.** Khi mở video hoặc dùng webcam, ứng dụng tạo một chuỗi mới từ chính lượt vừa ký. Hãy mở **SignWriting nháp** dưới kết quả, rồi **Mã FSW của lượt ký** để đối chiếu. Một ký hiệu có thể gồm nhiều sự kiện. Một cụm ký tự không tự cho biết nghĩa của từ.

## Đã dùng được gì từ sign/translate?

Đã đối chiếu repo và sơ đồ kiến trúc ở phiên bản `928d49f`, cùng phiên bản với `frontend/`.[1][2]
`HandsService` và `SignWritingState` gợi ý cách biểu diễn hình tay, hướng, phép xoay và vị trí từ các điểm quan sát.[3][4]
Tuy nhiên, dịch vụ dịch SignWriting gọi máy chủ bên ngoài.[5]
Ở màn trình diễn chiều ký hiệu → chữ, `step.sw` và `step.text` lấy từ `FAKE_WORDS` theo `video.currentTime`.[6]
Vì thế đoạn trình diễn không chứng minh có bộ dịch VSL chạy ngoại tuyến.

Dự án tự cài đặt [bộ mã hóa](../../vsl/events.py) và [bộ so chuỗi](../../vsl/sentence.py), tham khảo ý tưởng ở trên. Xem điều kiện sử dụng mã gốc tại [7]. Dùng `@sutton-signwriting/core` 2.0.1 để kiểm cú pháp Formal SignWriting (FSW) và phông `@sutton-signwriting/font-ttf` 1.6.0 để vẽ tại máy.[8][9] Không cần gửi dữ liệu ký tới dịch vụ dịch SignWriting.

## Từ một bản quay tới hai cách biểu diễn

```text
MP4 trong kho → pose đã kiểm mã ─┐
Video/webcam → điểm + thời gian ─┴→ lấy vai làm mốc, lọc nghỉ riêng từng tay
                                     ├→ thời gian gốc → sự kiện → bản nháp FSW
                                     └→ căn thời gian
                                         ├→ so vai của động từ có hướng (câu)
                                         └→ sự kiện → lọc từ hoặc chuỗi → so pose → gợi ý
```

- **Đầu vào:** 2 vai và 21 điểm mỗi tay, tọa độ ảnh và độ tin cậy. `motion.normalized` dùng tâm hai vai theo từng khung và trung vị bề rộng vai của đoạn. Mỗi tay có cờ hiện diện, cổ tay và 10 khớp ngón tương đối với cổ tay. Mất vai hoặc có điểm tay dưới 0,4 thì bỏ quan sát tay đó tại khung ấy.
- **Lọc nghỉ:** `events.active_hands` dùng chung cho kho, bản nháp, nhận từ và nhận câu. Đo vị trí dọc từ đường vai xuống dưới, theo bề rộng vai. Thông thường bỏ cổ tay ở mức 0,9 trở xuống theo chiều ảnh. Nếu không có chuỗi ba khung nào phía trên ngưỡng, giữ lại động tác thấp khi cả cổ tay và ngón chuyển động đủ rõ trong cùng một đoạn liên tục.
- **Tay thấp và yên:** xét riêng từng tay ở đầu, cuối và giữa lượt ký. Từ mức 0,6, cần ít nhất ba quan sát liên tục trong ít nhất 0,2 giây với biên độ từng tọa độ cổ tay và khớp ngón dưới 0,05. Nếu cả lượt của tay đó là một đoạn thấp liên tục và cổ tay di chuyển ít nhất 0,15 theo một trục, giữ cả đoạn để không cắt nhầm động tác chậm ở vùng bụng. Giơ tay giữ yên hoặc cử động riêng một ngón không tự động bị coi là nghỉ.
- **Biên ngắn:** bỏ điểm lẻ không có bằng chứng hỗ trợ. Một cặp khung có thể được giữ khi gần quan sát khác, có ít dữ liệu hoặc có dịch chuyển rõ ở nhịp lấy thưa. Nếu đã có ít nhất năm quan sát khác của tay đó, không dùng cụm 2–3 khung dưới 0,1 giây làm mốc biên khi cổ tay ít dịch chuyển và cách các quan sát còn lại hơn 0,5 giây. Ở khoảng 15 Hz, một điểm sau chỗ mất dấu còn có thể được xác nhận bằng xu hướng nâng/hạ cổ tay qua ba lần quan sát gần nhau. Không cắt một số giây cố định: tốc độ ký và thời gian chuẩn bị khác nhau giữa các lượt.
- **Sự kiện:** `events.split` tách khi thay đổi tay thấy được, khi chuyển động cổ tay đảo hướng, hoặc khi một tọa độ dịch ít nhất 0,15 bề rộng vai so với mốc trước. Dùng độ dịch chuyển ròng để rung nhẹ lúc giữ tay không cộng dồn thành nhiều lần ký. Không nối mũi tên qua đoạn mất tay. Bỏ hộp không thấy bàn tay nào.
- **Bản nháp:** `events.draft` ước lượng ngón duỗi, độ xòe, hướng lòng bàn tay và phép xoay từ ảnh phẳng. Hình tay hiếm được xấp xỉ bằng cấu hình gần nhất. Mũi tên `S22a` chỉ hướng đi trên mặt phẳng khi cổ tay dịch đủ xa. Hình được ghi từ góc nhìn người ký. Bản nháp giữ thời gian gốc; phần đang đưa tay vào vị trí hoặc hạ tay có thể vẫn xuất hiện. Chưa suy nét mặt, tiếp xúc, độ sâu hay ranh giới từ.
- **Nhận dạng:** `motion.resample` cần ít nhất bốn quan sát để giữ một tay. Khi đưa từ về 24 pha, chỉ nội suy giữa hai khung kề nhau cùng thấy tay đó. Ở biên mất dấu, lấy tọa độ quan sát thật nếu gần hơn, nếu không thì đánh dấu vắng. Khi so chuỗi, dùng các khung quan sát thật, rút mỗi khoảng trống giữa hai đoạn còn một khung trống rồi lấy thưa nếu quá 96 bước. Lưới này dùng để lọc và so pose, không thay thời gian hay số hộp của bản nháp. Hệ thống không đo khoảng cách giữa các chuỗi chữ FSW.
- **Mất dấu và khoảng nghỉ:** cả hai chế độ từ chối nếu hai khung liên tiếp cách nhau quá 0,5 giây hoặc quá nửa thời lượng bản ghi. Khi phiên âm riêng, bộ mã hóa bắt đầu lại sau chỗ gián đoạn, không vẽ mũi tên bắc qua phần bị mất. Trước khi rút ngắn khoảng nghỉ, bộ nhận dạng phải thấy cổ tay hoặc ngón thay đổi đủ rõ trong cùng một đoạn quan sát liên tục. Nếu chỉ một khớp ngón chuyển động, cần thêm bằng chứng ở cả hai đầu biên độ để loại nhiễu một khung. Hai tư thế đứng yên ngăn cách bởi đoạn mất tay hoặc hạ tay không đủ để kết luận có chuyển động.

Ví dụ từ `W02110` (“mẹ”): các hộp sau lấy từ **cùng bản quay**, có lược bớt các mốc ở giữa. Trang SignWriting trong báo cáo dùng đúng các cặp ký tự này, phóng to và dàn lại cho dễ đọc.

| Giây từ đầu video | Hộp FSW | Dấu chuyển động ước lượng |
|---:|---|---|
| 1,034 | `M593x581S15a27515x536S22a00553x541` | Lên |
| 1,335 | `M587x518S15a07509x473S22a02547x478` | Sang trái người ký |
| 2,135 | `M596x540S15a00518x495S22a04556x500` | Xuống |

## Bản ghi cục bộ và API

`prepare-motion` đọc lại pose đã kiểm tra, không trích lại video. `.vsl/signwriting.jsonl` có một đối tượng mỗi dòng: `version: 1`, `id` (người ký và nhãn ViSign, mã QIPEDC hoặc `pair:` kèm mã đóng góp), `pose_sha256`, `fsw` và `times`. Các hộp cách nhau bằng dấu cách; mỗi hộp ứng với một thời điểm bắt đầu tính bằng giây. Chạy lại sau khi nhập, đổi, loại mẫu hoặc thay cách mã hóa. Mỗi tệp đầu ra được ghi tạm rồi thay riêng.

Kho thử có **3.376 bản nháp trên 3.383 bản quay**: đầu vào gồm 94 ViSign và 3.289 QIPEDC, không có cặp đóng góp đã duyệt trong lần đo này.[10][11] Sau lọc, bảy mã không còn sự kiện tay: `D0022`, `D0265`, `D0459`, `W01326`, `W03163`, `W03300`, `W03820`. Báo cáo `missing_drafts` nêu rõ lý do; video và pose gốc vẫn được giữ. Đã đối chiếu mã, dấu kiểm và mốc tăng dần. Có 66.031 hộp, trung vị 18 hộp/bản nháp, từ 1 đến 85. Đã đọc rồi ghi lại từng hộp qua `fsw.parse.sign` và `fsw.compose.sign`; Chromium vẽ được cả 871 mã ký tự khác nhau bằng phông nét Sutton. Các phép kiểm này chỉ xác nhận cú pháp và khả năng hiển thị. Cần người Điếc miền Bắc đối chiếu từng hình tay, hướng và nghĩa với video.

`.vsl/motion.npz` v5 chỉ chứa mẫu từ: 2.700 đủ điều kiện về nhãn, 2.692 đủ điểm và chuyển động, 8 bị bỏ qua. **Lập lại từ pose khi nâng từ v4 trở về trước.** So với v4, các mã và dấu kiểm giữ nguyên, 198 mẫu đổi khung có tay, 226 bản nháp thay đổi. So với v3, vẫn có đủ 2.689 khóa cũ và thêm `W01323`, `W01836`, `W02788`. Khi khởi động, API kiểm lại dấu SHA-256 của từng MP4 và pose QIPEDC, đối chiếu với danh mục rồi mới nạp mẫu và tạo đặc trưng lọc. Thử đổi một byte ở từng tệp trong kho tạm cho thấy cặp sai bị loại dù kích thước tệp và chỉ mục cũ còn nguyên. Tệp JSONL không phải chỉ mục tìm kiếm. Ví dụ `D0140` có bản nháp nhưng không làm mẫu đối chiếu từ hoặc câu.

`POST /api/suggest` và `POST /api/sentence` nhận `{frames, times}`. Phản hồi thành công có `suggestions` và `signwriting: {fsw, times}`, kể cả khi không có gợi ý đủ gần. Lỗi đầu vào không đủ điểm hoặc thiếu mẫu có thông báo riêng. Camera và video nhập để dịch không tự thêm dữ liệu vào kho. Trình duyệt chỉ gửi điểm và thời gian, không gửi tên, âm thanh, ảnh hay mã video. Đóng video, tắt camera hoặc đổi chiều sẽ xóa bản nháp.

## Lọc ứng viên mà vẫn giữ nhiều cách đọc

1. `events.project` lấy vị trí cổ tay và trọng tâm các khớp ngón. Với mỗi sự kiện, `bounds` tạo các khoảng nhỏ nhất và lớn nhất theo trục. Khoảng cách đến hộp không lớn hơn khoảng cách đến từng điểm trong hộp. Chuẩn độ lệch giữa hai trọng tâm ngón chia cho căn bậc hai của 2 không lớn hơn sai số RMS trên các tọa độ ngón. Giữ nguyên phạt khi chỉ một phía có tay và mức chặn của `motion.costs`.
2. Khi tìm từ, lọc theo cận dưới ở 24 pha rồi chấm lại bằng đầy đủ khớp. `motion._word_scores` chỉ xếp hạng mẫu có khoảng cách toàn quỹ đạo không quá 0,42 và ít nhất năm quan sát tay chung. Giảm dần trọng số bốn pha ở mỗi đầu để bớt lệ thuộc tốc độ đưa tay vào và ra. So thêm chênh lệch vị trí tương đối giữa ngón trỏ và ngón út (khớp và đầu ngón), giới hạn phần cộng ở 0,15. Lấy tối đa ba nhãn khác nhau. Điểm xếp hạng không phải xác suất và không dùng để nới ngưỡng từ chối.
3. Khi đọc câu, nhánh động từ có hướng so riêng hình tay, đầu, cuối và đường đi. Nếu chưa cho kết quả, `shortlist` dùng quy hoạch động để loại chuỗi quá xa ngay cả khi được chọn pha tốt nhất ở giữa mỗi từ. Mỗi từ vẫn cần đầu, cuối và ít nhất 4 bước. Tính theo thời lượng sự kiện để ranh giới từ có thể nằm bên trong một sự kiện.
4. `sentence.feasible` dùng chi phí tối thiểu trước và sau từng đoạn để bỏ ranh giới không thể thuộc một cách đọc trọn vẹn. Sau đó mới căn đơn điệu trong dải ±3 pha và tìm đường đi phủ hết chuyển động. Giới hạn trung bình 0,25 mỗi từ và 0,17 mỗi chuỗi. Nếu hai chuỗi hợp lệ khác nhau cách dưới 0,025 thì từ chối. Nếu cùng một chuỗi có nhiều cách diễn đạt thì trả lại các lựa chọn. Đây là ngưỡng thử nghiệm, không phải xác suất đúng.

## Kết quả kiểm tra và phạm vi

**Cùng dữ liệu điểm, trước và sau.** So `4041ee1` với `c269a57` trên cùng máy, cùng chỉ mục. Ghép pose theo từng đường đi ViSign, lấy cách một khung ở 15 Hz, chọn 20 chuỗi dài nhất theo số bước đang ký. Thay phiên thứ tự cũ/mới, đo 3 lần mỗi chuỗi bằng `perf_counter`, tính trung vị từng chuỗi rồi lấy trung bình. Cả 20 cho cùng kết quả không rỗng.

| Phép đo | Trước | Sau |
|---|---:|---:|
| Từ mảng điểm đến gợi ý câu, bản mới gồm tạo FSW | 60,70 ms | 28,35 ms |
| Chỉ chấm từ trên 40 vector lấy cách đều trong chỉ mục, một lần mỗi vector | 14,46 ms | 3,28 ms |

Lượt đo câu nhanh hơn khoảng **2,14 lần**. Trung bình 78,2 bước hoạt động thành 45,05 sự kiện để lọc, giữ 4,15 trong 122 đường đi. Chuẩn hóa và tạo riêng bản nháp mất trung bình 4,19 ms. Số đo từ không gồm tạo nháp. Cả hai không tính thời gian đọc MP4, trích điểm MediaPipe, HTTP, khởi động hay hiển thị. Không suy ra tốc độ webcam hoặc mức tăng độ chính xác từ các số này.

**Kiểm tính nhất quán sau khi lọc nghỉ:** lấy các khung chẵn (từ khung 0) của mỗi pose trong v3 làm truy vấn vào toàn kho v5. Cả 2.689/2.689 mẫu có đúng nhãn đứng đầu. 122/122 chuỗi pose ghép khớp và giữ cách đọc; không vector nào trong 2.692 mẫu từ bị hai nhánh nhận thành câu. Không có clip ViSign rời bị nhận thành câu khi thử các nhịp lấy mẫu. Các phép kiểm này dùng lại mẫu tham chiếu, không đo độ chính xác trên người mới. Xem thêm [đối chứng WebM và hai nghĩa của “má”](vsl-reverse.md#đối-chứng-webm-và-hai-nghĩa-của-má).

**Chromium, mô hình thật, camera giả lập.** D0140 đổi tên, bản che chữ bỏ tiếng và luồng phát lại qua webcam ở 0,65× đều gợi ý “Bạn ấy yêu tôi.”[12]
Đầu chuyển động khớp D0142, cuối khớp D0138.[13][14]
Các clip đối chứng tương ứng cho “Bạn ấy yêu bạn.” và “Bạn yêu tôi.” W02110 cho “mẹ” đứng đầu ở chế độ từ và không gợi ý ở chế độ câu; cả hai trả nháp. D0140 đã được quan sát khi chỉnh ngưỡng, nên đây chưa phải phép thử mù. Xem [nguồn video và đối chứng](vsl-reverse.md).

Kết quả MP4 ghép từ clip rời của `S010`, trích lại điểm trong trình duyệt; số dòng theo hai tệp ngữ liệu song song.[10][15][16]

| Dòng | Kết quả trong lượt thử |
|---|---|
| 201, 279, 699 | “Tôi đọc được.”, “Tôi đang ở nhà.”, “Tôi sẽ không đi.” |
| 2681 | “Xin lỗi, tôi đã không biết tên của bạn.” |
| 3134 | Giữ cả “Vui lòng cho tôi biết tên bạn được không?” và phương án có thêm “lại”. |
| 122, 281 | Không gợi ý cho “Tôi đi học.” và “Tôi không biết.” |

Dòng 281 từng có hai cách đọc trong lần thử trước. Lần này chạy mỗi MP4 bị từ chối thêm 3 lần và đưa đúng các mảng điểm ấy cho bộ cũ: cả hai cùng từ chối trong cả 6 lượt. Chưa xác định nguyên nhân khác biệt giữa các lần trích điểm. Từ pose gốc, dòng 281 vẫn giữ cả câu kể và câu hỏi. Cần thử webcam thật và người ký chưa có trong kho trước khi đánh giá khả năng nhận câu tự nhiên.

## Chạy lại

Từ gốc repo, dùng kho đã có quyền xử lý và chuẩn bị theo [hướng dẫn Docker](../../DOCKER.md). Chạy bộ thử trình duyệt với `playwright-core`, Chromium tương ứng và `ffmpeg` có `libx264` và `libvpx`; đặt `NODE_PATH` nếu cần. Chỉ đặt `VSL_EVIDENCE` khi muốn giữ bản ghi màn hình thử cục bộ.

```bash
.venv/bin/python -m vsl prepare-motion
.venv/bin/python -m unittest discover -b
.venv/bin/python -m tests.check_sentence
docker compose build vsl frontend
docker compose up -d --wait api frontend
VSL_EVIDENCE=.vsl/evidence/events-demo node tests/reverse.cjs
VSL_SLIDES_PDF=.vsl/evidence/vsl-slides.pdf node tests/slides.cjs
```

Để kiểm nhanh bản nháp của một mẫu mà không tải video:

```bash
python3 - <<'PY'
import json
with open('.vsl/signwriting.jsonl', encoding='utf-8') as source:
    item = next(row for row in map(json.loads, source) if row['id'] == 'W02110')
for time, box in zip(item['times'], item['fsw'].split(), strict=True):
    print(f'{time:.3f}', box)
PY
```

## Sources

[1] https://github.com/sign/translate/tree/928d49ffe223fccedca64162851d4951b9152ecc — sign/translate: architecture and source tree
[2] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/README.md — sign/translate — Luồng signed-to-spoken
[3] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/modules/sign-writing/hands.service.ts — sign/translate — HandsService
[4] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/modules/sign-writing/sign-writing.state.ts — sign/translate — SignWritingState
[5] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/modules/translate/signwriting-translation.service.ts — sign/translate — SignWritingTranslationService
[6] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/src/app/pages/translate/signed-to-spoken/signed-to-spoken.component.ts — sign/translate · SignedToSpokenComponent
[7] https://github.com/sign/translate/blob/928d49ffe223fccedca64162851d4951b9152ecc/LICENSE.md — sign/translate · Điều kiện sử dụng
[8] https://www.sutton-signwriting.io/core — Sutton SignWriting Core · Formal SignWriting
[9] https://www.sutton-signwriting.io/font-ttf — Sutton SignWriting · TTF
[10] https://zenodo.org/records/23457803 — ViSign-v1
[11] https://qipedc.moet.gov.vn/dictionary — Từ điển QIPEDC
[12] https://qipedc.moet.gov.vn/videos/D0140.mp4 — QIPEDC · D0140 · Bạn ấy yêu tôi
[13] https://qipedc.moet.gov.vn/videos/D0142.mp4 — QIPEDC · D0142 · Bạn ấy yêu bạn
[14] https://qipedc.moet.gov.vn/videos/D0138.mp4 — QIPEDC · D0138 · Bạn yêu tôi
[15] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/Vie10k.txt — BichDiep · Vie10k
[16] https://raw.githubusercontent.com/BichDiep/Parallel-Corpus-Vie-VSL/f57558c3fa79ced8a961cba825157c573fd4c74d/VSL10k.txt — BichDiep · VSL10k
