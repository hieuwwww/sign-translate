# Từ video hoặc webcam đến bản ghi SignWriting cho ký hiệu miền Bắc

28/12/2026 · Mốc thử nghiệm: Thái Nguyên · [Thiết kế B4](../superpowers/specs/2026-12-27-vsl-paired-playback-design.md)

**Nên thử lấy pose trực tiếp, rồi phiên âm từng đoạn sau khi người ký kết thúc động tác.** Trước tiên cho người dùng tự đánh dấu đầu và cuối đoạn. Cách này cho phép kiểm tra hình tay, hướng, chuyển động và nét mặt trước khi ghép thêm bộ tự chia đoạn. Kết quả đầu tiên cần là một bản ghi có thể phát lại, đối chiếu và sửa. Chưa có bằng chứng trong các nguồn khảo sát cho phép coi đầu ra tự động là bản dịch tiếng Việt đáng tin cậy cho Thái Nguyên.

Đây là đánh giá mã nguồn và dữ liệu, chưa bật webcam, chạy mô hình phiên âm hay huấn luyện. Phần mềm B4 hiện chỉ phục vụ chiều tiếng Việt → ký hiệu và nhập MP4 ngoại tuyến.

## 1. Repo gốc thực sự làm gì?

Đối chiếu [sơ đồ signed → spoken](../../frontend/docs/docs/technology/introduction.md#signed-to-spoken-language-translation) và mã frontend ghim tại `928d49ffe223fccedca64162851d4951b9152ecc`:

| Bước | Bằng chứng trong mã | Ý nghĩa khi dùng lại |
|---|---|---|
| Video/webcam → khung | [`setCamera`, `appLoop`, `scaleCanvas`](../../frontend/src/app/components/video/video.component.ts#L90) gắn `src` hoặc `srcObject`, kiểm `currentTime`, đợi `PoseVideoFrame`; canvas lật ngang khi hiển thị. | Có luồng ảnh thật. Thời gian vòng lặp không phải thời điểm thu hình. |
| Khung → pose | [`PoseService`](../../frontend/src/app/modules/pose/pose.service.ts#L48) khởi tạo Holistic, làm nóng bằng canvas, `send` và nhận `onResults`. [Gói đã ghim](../../frontend/package.json#L60) là `@mediapipe/holistic` 0.5.1675471629. | Dùng để đối chiếu cách lấy kết quả; phải đo trên thiết bị đích. |
| Pose → hình vẽ | [`SignWritingState`](../../frontend/src/app/modules/sign-writing/sign-writing.state.ts#L69) ước lượng thân, mặt, hai bàn tay khi bật `drawSignWriting`. [`drawChanges`](../../frontend/src/app/components/video/video.component.ts#L192) vẽ chồng lên canvas. | Đây là mô tả từng khung. Một tư thế tĩnh không cho biết tay vừa đi theo hướng nào, lặp mấy lần hay ký hiệu đã kết thúc chưa. |
| Chuỗi ký hiệu và chữ trong bản demo | [`ngOnInit`](../../frontend/src/app/pages/translate/signed-to-spoken/signed-to-spoken.component.ts#L126) lấy `step.sw` và `step.text` từ `FAKE_WORDS` theo `video.currentTime`, rồi gán vào trạng thái giao diện. | Không dùng kết quả demo để tính độ chính xác hay suy ra đã có bộ dịch ký hiệu miền Bắc. |

`local-ui` dùng [điểm vào riêng](../../docker/frontend.Dockerfile#L14). Các lớp của frontend gốc là tài liệu tham khảo; danh mục và API hiện tại không phải bộ nhận dạng camera.

## 2. Dữ liệu nào kiểm được ngay?

Đọc 94 tệp `.vsl/lexicon/region_03/*/*.pose` bằng [`pose.decode`](../../vsl/pose.py), đếm khung có ít nhất một điểm với `confidence > 0` cho từng nhóm như [`inspect_clip`](../../vsl/pairs.py). Đối với mất cả hai tay, đếm các khung liên tiếp mà cả hai nhóm đều vắng trong từng clip, không nối hai clip. Đây là độ phủ của bộ dò, không phải tỷ lệ động tác đúng.

| Phép đếm trên 4.583 khung ViSign | Kết quả |
|---|---:|
| Có điểm mặt `FACE_LANDMARKS` | 0 |
| Có tay trái / phải | 4.426 / 4.006 |
| Có cả hai tay / ít nhất một tay | 3.910 / 4.522 |
| Mất cả hai tay | 61 khung trong 18 clip |
| Khoảng vắng dài nhất | 8 khung, khoảng 267 ms ở 30 fps (`GIƯỜNG`) |
| Bản đóng góp thật đạt điều kiện trong `pairs.load` | 0 |

Không tự tách đoạn khi vắng tay 200 ms: ngay trong bộ này đã có khoảng trống dài hơn. Phải phân biệt nghỉ thật, động tác một tay, tay khuất mặt và lỗi theo dõi. Có thể dùng 94 clip để kiểm đọc, thời gian và cờ thiếu dữ liệu. Chưa có căn cứ dùng chúng để chấm nét mặt, xác nhận câu ký liền hoặc độ đúng SignWriting. Không lấy 145 bản ghép làm mẫu chuẩn về ranh giới tự nhiên; không lấy MP4 QIPEDC làm dữ liệu trích hàng loạt khi chưa có quyền.

## 3. Đường đi đề xuất

```text
video một người ký ─┬─ khung + thời điểm → pose trực tiếp → xem ngay + báo mất dấu
                    └─ nếu chọn lưu: bản ghi gốc → chuẩn hóa MP4 → pose đủ khung B4
                                                      ↓
                         mốc tay hoặc mốc dự đoán → đoạn SIGN, SENTENCE
                                                      ↓
                             FSW nháp + khoảng thời gian → đối chiếu, sửa, duyệt
                                                      ↓
                              từ điển/ánh xạ nghĩa tiếng Việt (bước nghiên cứu riêng)
```

### Thu nhận và theo dõi trực tiếp

- Camera chỉ bắt đầu sau thao tác rõ ràng; `getUserMedia` cần môi trường an toàn và quyền của người dùng.[6] Đề xuất `video: true, audio: false`, xem trước tại máy, tắt track, hủy callback và dọn bộ đệm khi dừng. Nếu không cấp quyền thì cho mở tệp. Chỉ lưu phiên khi có lựa chọn ghi; quyền bật camera không thay cho quyền nhập kho.
- Dùng `requestVideoFrameCallback` khi có. `mediaTime` tính bằng giây trên dòng thời gian video, `presentedFrames` giúp phát hiện bước nhảy; `captureTime` có thể xuất hiện với WebRTC. Callback có thể đến trễ một nhịp hiển thị.[5] Lưu cả thời gian nội dung và thời gian nhận trên đồng hồ đơn điệu. Không trừ trực tiếp `mediaTime` với `performance.now()`. Khi tua, thay nguồn hoặc đồng hồ lùi, mở phiên mới và bỏ kết quả cũ.
- Holistic Landmarker trên web hỗ trợ `VIDEO` và `detectForVideo(frame, timestampMs)` đồng bộ với mốc tăng dần.[4] Thử trong worker với một khung đang xử lý, tối đa một khung chờ mới nhất; giải phóng khung đã thay, đếm số bỏ, không để hàng chờ dài dần. Vẽ ảnh chụp và mốc của **cùng khung**, không ghép bàn tay cũ lên khung mới. Nếu worker không chạy được trên thiết bị thì đo riêng đường xử lý đơn luồng với giới hạn nhịp.
- Giữ trái/phải theo **người ký**, chỉ phản chiếu bản xem trước. Kiểm bằng giơ đúng một tay trái, một tay phải rồi bắt chéo, với camera trước và tệp không lật. Ghi cách xoay, cắt, lật đầu vào để đảo phép biến đổi khi vẽ. Mặt mất → cờ thiếu, không vẽ nét mặt phỏng đoán; tay vắng → giữ mặt nạ thiếu, không dùng `(0,0)` như vị trí hợp lệ.

### Lưu chung với B4

1. Tệp nhập đã có mốc: đi thẳng qua [`prepare-pairs`](../../DOCKER.md#nhập-video-đóng-góp-và-duyệt-từng-cặp). Với webcam, nếu muốn lưu, giữ bản ghi có thời gian riêng với luồng xem trước. Nếu trình duyệt tạo WebM hoặc định dạng khác, cần bước chuyển sang MP4 có kiểm mốc trước khi đưa vào B4. Trích lại **từ MP4 phát**, không coi các khung đã bỏ trong vòng lặp trực tiếp là toàn bộ bản quay.
2. `pose-format` 0.15.0 của dự án dùng `holistic_components()` gồm 33 thân ảnh + 468 mặt + 21 trái + 21 phải + 33 thân thế giới = **576**. Tài liệu Tasks liệt kê **478** điểm mặt ở bảng Outputs, dù phần đầu trang ghi tổng 543 và phần cuối ghi 553.[4] Phải ghi phiên bản và kiểm tên, thứ tự, số điểm, hệ tọa độ, độ tin cậy thực tế. Không ép mảng mới thành 576 bằng cách cắt tuỳ ý. Giữ đầu ra thô phiên bản mới riêng cho đến khi kiểm được ánh xạ; dùng bộ trích B4 cho tệp chuẩn. Điểm thế giới không phải pixel màn hình.
3. Bản nháp thời gian có thể ghi JSONL theo phiên: `session_id`, `frame_id`, `media_us`, `capture_ms?`, `received_ms`, `inference_end_ms`, `presented_frames`, `model_version`, `transform`, `missing`, tham chiếu khung pose tương ứng. Tách khoảng bỏ do thiết bị, do callback và do worker. Lưu bảng ánh xạ mốc gốc ↔ MP4 đều nhịp nếu đổi FPS. Chỉ suy ra `t = frame/fps` trên chuỗi đều nhịp đã kiểm.
4. Ghi riêng từng đoạn `[start_us,end_us)`, `tier`, `pair_version`, `boundary_source`, `model_revision`, `fsw_draft`, `fsw_reviewed`, `reviewer`, `status`. Một đoạn có thể có nhiều cách ghi; giữ lịch sử sửa và cờ không chắc. Đổi video, pose hoặc mốc thì kiểm lại nhãn. Khóa duyệt cặp B4 xác nhận bản quay, **không tự duyệt** một phiên âm mới.

### Chia đoạn, phiên âm rồi mới xét nghĩa

**Vòng đầu:** mỗi đoạn do người ký đánh dấu; tạo một tầng `SIGN` cho đoạn rời đã xác nhận. Với câu liên tục, người gán nhãn bổ sung `SIGN` trong `SENTENCE`, cho phép ghi chú nét mặt kéo qua nhiều ký hiệu. Chạy phiên âm sau khi đóng đoạn, lưu mọi kết quả ở trạng thái nháp. So sánh cùng clip với mốc thủ công và tự động để biết lỗi đến từ đâu.

**Vòng sau:** thử `pose_to_segments` ngoại tuyến. Repo dùng `.pose` → ELAN `.eaf` với hai tầng `SIGN` và `SENTENCE`, mô tả huấn luyện với DGS Corpus.[1] `run_inference` dựng thời gian từ chỉ số khung và FPS, đưa cả chuỗi vào mô hình; đây chưa phải giao diện xử lý từng khung trực tiếp.[10] Nếu cần hiển thị sớm, thử cửa sổ trượt có phần chồng, chỉ chốt khi biên ổn định; đo riêng thời gian phải đợi khung tương lai và số lần sửa dự đoán.

Hai chi tiết cần kiểm khi nối mã ở `22ca3a6`:

- Bộ giải mã gộp các dự đoán B/I liên tiếp, nên cần thử hai ký hiệu liền nhau và động tác lặp, không chỉ có khoảng nghỉ.[16]
- `end` là chỉ số khung cuối **có tính vào đoạn**; code lưu lát pose đến `end + 1`, nhưng khi xuất ELAN dùng `end/fps`.[10][16] Với 30 fps và `start=3, end=14`, B4 cần 12 khung `[0,1; 0,5)` giây. Chuyển từ chỉ số sang mốc kết thúc loại trừ bằng `(end + 1)/fps` đúng một lần; kiểm khung cuối sau khi xuất rồi nhập lại, không tự cộng một khung cho mọi tệp ELAN.

**Phiên âm:** repo minh họa bằng DSGS; nhánh `pose_to_signwriting` dùng JoeyNMT và nhận `.pose` cùng `.eaf` để dự đoán Formal SignWriting (FSW).[2][12]

Chạy trong môi trường riêng với tùy chọn `pose_to_signwriting`, ghim cả phụ thuộc Git và bản trọng số.[14]
CLI mặc định chọn `bc2de71.ckpt`; tên tệp có trong danh mục Space `ohadlanger/signwriting_transcription` ở `e2ed9885` khi kiểm tra.[11][15] Chưa kiểm việc chạy, điều kiện sử dụng trọng số hay chất lượng cho ký hiệu Việt Nam.

- CLI đọc `SIGN`, chế độ `tight` mở rộng 25% **khoảng trống lân cận**, có dùng mốc bắt đầu đoạn kế tiếp, và ghi kết quả trở lại chính tệp ELAN đầu vào.[11] Chỉ chạy trên **bản sao**. So sánh giữ nguyên mốc với chờ thêm ngữ cảnh; tính phần chờ đó vào độ trễ.
- Đường CLI gọi `preprocess_single_file(..., normalization=False)` rồi `reduce_holistic`.[11][13] Dùng bản rút gọn làm đầu vào mô hình riêng, bảo toàn pose đầy đủ để kiểm lại mặt và tay.
- Lưu FSW dạng ASCII, thử phân tích và ghép lại bằng `fsw.parse.sign`/`fsw.compose.sign` của Sutton SignWriting.[9] Kiểm cả kết quả vẽ và người đọc. Chuỗi hợp cú pháp vẫn có thể sai hướng tay, động tác hoặc biểu cảm.
- SignBank+ xử lý dữ liệu song song SignWriting và văn bản cho dịch máy.[3] Không suy ra ý nghĩa tiếng Việt từ một mã hình tay hay từ tên ngôn ngữ. Cần liên kết riêng giữa đoạn ký đã duyệt, khu vực, cách ghi và nghĩa theo ngữ cảnh. Thiếu mẫu thì cho sửa hoặc báo chưa biết.

## 4. Cách kiểm trước khi gọi là thời gian thực

Nghiên cứu tiếng ký hiệu Na Uy năm 2026 ghi nhận trung bình khoảng hai dự đoán trên mỗi video một ký hiệu, điểm ghép với tham chiếu gần mức so với ký hiệu không liên quan; thay tốc độ hoặc cắt biên không giải quyết được vấn đề (mục 4.3–4.4, bảng 3).[7] Đây là cảnh báo khi chuyển ngôn ngữ, không phải số đo cho Việt Nam. Do vậy cần đường cơ sở dùng mốc thật và đối chứng tráo nhãn.

**Thử nhỏ đề xuất:** mời người Điếc dùng ký hiệu tại Thái Nguyên chọn 10–20 câu, gồm câu hỏi/câu kể, phủ định, tay chạm mặt, đổi tay, một tay, hai tay và ký hiệu lặp. Ghi vài lần ở hai nhịp, có đoạn nghỉ thật, cả video và webcam. Tách người ký lẫn phiên giữa tập chỉnh và tập kiểm. Nếu mới có một người, chỉ báo kết quả trên người đó. Hai người đánh dấu độc lập rồi đối chiếu; người đọc được SignWriting kiểm phiên âm, người sử dụng ký hiệu địa phương kiểm nghĩa qua video, ghi riêng bất đồng.

| Lớp đo | Cách đo và đối chứng đề xuất |
|---|---|
| Khung và độ trễ | Ghi thiết bị, trình duyệt, mô hình, kích thước, FPS nguồn. Tách khởi động lạnh khỏi chạy ổn định. Đo 3 lượt × 60 giây và một phiên 10 phút; FPS có kết quả = số khung pose duy nhất / giây thực. Đếm khung trình bày, callback, bỏ do bận, lỗi dò và kết quả hiển thị. |
| Xem trực tiếp | Báo p50/p95 theo phiên cho chờ hàng, suy luận và nhận → vẽ; chỉ gọi là thu → vẽ nếu có `captureTime` cùng đồng hồ. Để đo tới màn hình thật, dùng đồng hồ trong cảnh và camera ngoài. Mục tiêu thử ban đầu: ≥20 pose/giây với nguồn 30 fps, p95 nhận → vẽ ≤150 ms và hàng chờ không tăng. Đây là ngưỡng thử, chưa phải kết quả. |
| Phân đoạn | Ghép một-một với đoạn chuẩn cùng tầng. Báo precision/recall/F1 khi **cả hai biên** trong ±100 ms và ±200 ms, sai số từng biên, IoU thời gian, số tách thừa/gộp nhầm; so mốc tay, bộ tự chia và phiên bản cửa sổ. |
| Phiên âm | Tỷ lệ FSW đọc/vẽ được, sai hình tay, hướng, vị trí, chuyển động, nét mặt, độ bao phủ và số lần phải sửa. Dùng khoảng cách ký hiệu và chrF như chỉ số phụ có sẵn.[8] So mốc thật với mốc dự đoán, thêm đối chứng tráo nhãn; chấm riêng lượt từ chối vì thiếu dấu. |
| Độ trễ ký hiệu | Tính p50/p95 từ **cuối đoạn thật** đến bản nháp đầu tiên và đến bản ổn định cuối cùng. Báo số lần đổi nhãn, thời gian đợi ngữ cảnh, thời gian sửa tay và thời gian duyệt riêng. |
| Hiểu nghĩa | Người xem không thấy câu gợi ý, diễn đạt lại ý nhận được; chấm đúng chủ thể, phủ định và nghi vấn, đối chiếu video gốc, pose và bản ghi. Phân nhóm theo người ký, điều kiện sáng, tay che mặt. |

**Quyết định sau thử:** nếu video và pose lệch thời gian hoặc sai trái/phải, sửa thu nhận trước. Nếu mốc tay tốt hơn rõ rệt, giữ nút đánh dấu và đầu tư vào chia đoạn. Nếu đã có mốc tay mà bản ghi vẫn không hơn tráo nhãn hoặc làm sai phủ định/nghi vấn, giữ công cụ ghi và sửa có người duyệt. Chỉ mở thử chuyển nghĩa khi có dữ liệu và đánh giá miền Bắc cho bước đó.

## Sources

[1] https://raw.githubusercontent.com/sign-language-processing/segmentation/22ca3a6f63b6f031bfb1c0d717fcb259143ba7db/README.md — Sign Language Processing — segmentation
[2] https://raw.githubusercontent.com/sign-language-processing/signwriting-transcription/0d6c42a7bef9f90465ae6dc9c534192a0e5ad6ba/README.md — Sign Language Processing — signwriting-transcription
[3] https://raw.githubusercontent.com/sign-language-processing/signbank-plus/5b643f2186d5fdf133c1a79e50a95a201a7f57e0/README.md — Sign Language Processing — SignBank+
[4] https://ai.google.dev/edge/mediapipe/solutions/vision/holistic_landmarker — Google AI Edge — Holistic landmarks detection
[5] https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback — MDN — requestVideoFrameCallback
[6] https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia — MDN — getUserMedia
[7] https://aclanthology.org/2026.signlang-1.42.pdf — Othamar & Scherrer (LREC 2026) — Norwegian Sign Language, §4.3–5
[8] https://github.com/sign-language-processing/signwriting-evaluation — SignWriting Evaluation — metrics and limitations
[9] https://www.sutton-signwriting.io/core — Sutton SignWriting — core, FSW and SWU
[10] https://raw.githubusercontent.com/sign-language-processing/segmentation/22ca3a6f63b6f031bfb1c0d717fcb259143ba7db/sign_language_segmentation/bin.py — Segmentation — segment_pose, frame indices and frame rate
[11] https://raw.githubusercontent.com/sign-language-processing/signwriting-transcription/0d6c42a7bef9f90465ae6dc9c534192a0e5ad6ba/signwriting_transcription/pose_to_signwriting/bin.py — pose_to_signwriting — CLI and inference
[12] https://raw.githubusercontent.com/sign-language-processing/signwriting-transcription/0d6c42a7bef9f90465ae6dc9c534192a0e5ad6ba/signwriting_transcription/pose_to_signwriting/README.md — pose_to_signwriting — training and datasets
[13] https://raw.githubusercontent.com/sign-language-processing/signwriting-transcription/0d6c42a7bef9f90465ae6dc9c534192a0e5ad6ba/signwriting_transcription/pose_to_signwriting/data/preprocessing.py — pose_to_signwriting — preprocessing
[14] https://raw.githubusercontent.com/sign-language-processing/signwriting-transcription/0d6c42a7bef9f90465ae6dc9c534192a0e5ad6ba/pyproject.toml — signwriting-transcription — environment
[15] https://huggingface.co/api/spaces/ohadlanger/signwriting_transcription — Hugging Face — inventory of the transcription Space
[16] https://raw.githubusercontent.com/sign-language-processing/segmentation/22ca3a6f63b6f031bfb1c0d717fcb259143ba7db/sign_language_segmentation/metrics.py — Segmentation — BIO boundaries and filtering
