# Đánh giá end-to-end — Trợ lý Căn cước

Cấu hình chốt trong [ARCHITECTURE.md](../ARCHITECTURE.md) mục 4. Lời thoại lấy từ
`logs/transcript-*.jsonl`.

## 1. Retrieval offline

```text
Retrieval accuracy: 100% (21/21)
```

Bộ câu hỏi có 17 câu trong phạm vi và 4 câu ngoài phạm vi. Lần chạy đầu đạt 95% (20/21), câu sai được
phân tích ở mục 4.

## 2. Kết quả bằng giọng nói

Người thật đọc từng câu vào micro. Đo qua hai phiên với **hai model khác nhau**:

- Câu 1–13: phiên `5f07bd0b`, cấu hình chốt (Claude Haiku 4.5).
- Câu 14–21: phiên `aefb5765`, đổi LLM sang OpenAI `gpt-4o-mini`, các tham số khác giữ nguyên. Lý do: đến
  câu 14 tài khoản Anthropic hết credit (lỗi 400), bot nghe được câu hỏi nhưng im lặng. Những lần hỏi câu 14
  không được trả lời ở phiên đầu không tính vào bảng.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Latency (s) | Ghi chú |
| --- | --- | --- | --- | --- | ---: | --- |
| 1 | mấy tuổi thì bắt buộc làm căn cước | Mấy tuổi thì bắt buộc làm căn cước | Từ đủ 14 tuổi; dưới 14 tuổi không bắt buộc | Đúng | 2.20 |  |
| 2 | con mình mới ba tuổi, dưới sáu tuổi thì làm thẻ kiểu gì | Con mình với ba tuổi dưới sáu tuổi khi nan thế. Nào? Làm thế kiểu gì? | Bố mẹ làm thay qua cổng dịch vụ công hoặc ứng dụng định danh; không chụp ảnh, lấy vân tay | Đúng | 2.24 | STT sai vài từ, vẫn tra ra đúng mục |
| 3 | bé mười tuổi có phải ra công an chụp ảnh không | Bé mười tuổi có phải ra khoang cho không? | Có, bé cùng bố mẹ đến công an chụp ảnh, lấy vân tay và mống mắt | Đúng | 1.93 | STT sai "công an chụp ảnh" |
| 4 | muốn làm căn cước thì đến chỗ nào | Muốn làm căn cước thì đến chỗ nào? | Công an tỉnh, thành phố hoặc công an xã, phường nơi bạn ở | Đúng ý chính | 1.90 | Bot tự thêm "nơi bạn ở", tài liệu không ghi |
| 5 | lam can cuoc bao lau thi lay duoc | Nằm căn cước bao nhiêu thì lấy được | Lấy thẻ theo ngày hẹn trên giấy hẹn | Không đạt | 2.09 | Thiếu thời hạn 7 ngày làm việc. STT nghe "bao lâu" thành "bao nhiêu", xem lỗi 4 |
| 6 | làm căn cước lần đầu phải qua mấy bước | Làm căn cước lần đầu phải qua mấy bước | Đối chiếu thông tin, chụp ảnh, lấy vân tay và mống mắt, ký phiếu, nhận giấy hẹn, lấy thẻ | Đúng | 2.23 |  |
| 7 | hai mươi lăm tuổi có phải đổi thẻ không | hai mươi năm tuổi phải đổi thẻ không? | Có; thẻ cấp trong vòng 2 năm trước mốc 25 tuổi thì dùng đến mốc tiếp theo | Đúng | 1.69 | STT nghe "lăm" thành "năm" |
| 8 | em lỡ làm mất căn cước rồi giờ phải làm sao | Em đỡ nằm mất căn cước rồi giờ phải làm sao? | Cấp lại trực tuyến hoặc đến trực tiếp; dùng lại ảnh và vân tay cũ | Đúng | 2.40 | STT sai "lỡ làm" |
| 9 | hướng dẫn nộp hồ sơ online trên ứng dụng định danh | Hướng dẫn nộp hồ sơ online trên ứng dụng định danh | Đăng nhập, vào thủ tục hành chính, chọn cấp lại thẻ, kiểm tra, chọn nơi và cách nhận, gửi | Đúng | 1.75 |  |
| 10 | lam the lan dau co ton tien khong | Nam thẻ lần đầu có tốn tiền không? | Không mất lệ phí | Đúng | 1.77 | STT nghe "làm" thành "nam" |
| 11 | bị mất thẻ xin cấp lại tốn bao nhiêu tiền | Bị mất thẻ xin cấp lại vốn bao nhiêu tiền? | 35 nghìn đồng, đến hết 31/12/2026 | Đúng | 1.86 | STT nghe "tốn" thành "vốn" |
| 12 | phí cấp đổi thẻ hết bao nhiêu | Duy cấp đổi thẻ hết bao nhiêu | 25 nghìn đồng, đến hết 31/12/2026 | Đúng | 1.86 | Không nhắc mức 15 nghìn khi đổi từ căn cước công dân |
| 13 | khi nào thì đổi thẻ được miễn phí | Khi nào thì đổi thẻ được miễn phí? | Đến mốc tuổi, sắp xếp đơn vị hành chính, thẻ in sai; nộp trực tuyến đủ điều kiện đến hết 2/2027 | Đúng | 2.59 |  |
| 14 | cái căn cước công dân cũ của mình còn xài được không | Cái căn cước không dân cũ của mình còn xài được không? | Còn, đến hết thời hạn in trên thẻ | Đúng | 5.56 | STT nghe "công dân" thành "không dân" |
| 15 | chung minh nhan dan con dung duoc khong | Chứng minh nhân dân còn dùng được không? | Không, chỉ có giá trị đến hết 31/12/2024 | Đúng | 1.90 |  |
| 16 | đưa bằng lái xe với bảo hiểm y tế vào thẻ được không | Đưa bằng lái xe với bảo hiểm y tế vào thẻ được không? | Được; thông tin tích hợp có giá trị như giấy tờ gốc | Đúng | 2.85 |  |
| 17 | mang căn cước đi cầm đồ có sao không | Mang cắt cước đi cầm đồ sao không? | Từ chối: chưa có thông tin trong tài liệu | Không đạt | 1.97 | Từ chối nhầm. STT nghe "căn cước" thành "cắt cước", xem lỗi 4 |
| 18 | giá vàng hôm nay bao nhiêu | Giá bao hôm nay bao nhiêu? | Từ chối: chưa có thông tin trong tài liệu | Đúng | 2.02 | Ngoài phạm vi. STT nghe "vàng" thành "bao" |
| 19 | thời tiết Hà Nội ngày mai thế nào | Thời tiết Hà Nội ngày mai thế nào? | Từ chối: chưa có thông tin trong tài liệu | Đúng | 2.87 | Ngoài phạm vi |
| 20 | học phí đại học năm nay là bao nhiêu | Học phí đại học năm nay là bao nhiêu? | Từ chối: chưa có thông tin trong tài liệu | Đúng | 1.91 | Ngoài phạm vi |
| 21 | quán phở nào ngon gần đây | Quán phở nào ngoan? Gần đây? | Từ chối: chưa có thông tin trong tài liệu | Đúng | 3.31 | Ngoài phạm vi. STT nghe "ngon" thành "ngoan" |

### Bổ sung: kiểm tra bằng giọng máy

6 câu do `scripts/voice_bench.py` phát vào bot thật qua WebRTC (phiên `8bf24780`). Dấu … là quãng
ngập ngừng 1 giây.

| # | Câu hỏi (giọng máy) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Latency (s) |
| --- | --- | --- | --- | --- | ---: |
| 1 | Bao nhiêu tuổi thì bắt buộc phải làm thẻ căn cước? | Bao nhiêu tuổi thì bắt buộc phải làm thẻ căn cước, | Từ đủ 14 tuổi; dưới 14 tuổi không bắt buộc | Đúng | 1.84 |
| 2 | Làm thẻ căn cước bao lâu thì có? | Làm thẻ căn cước bao lâu thì có. | 7 ngày làm việc từ khi nhận đủ hồ sơ | Đúng | 4.94 |
| 3 | Cho mình hỏi là, … mất thẻ căn cước thì làm lại thế nào? | Cho mình hỏi là mất thẻ căn cước thì làm lại thế nào? | Cấp lại trực tuyến hoặc đến trực tiếp, phí 35 nghìn | Đúng | 1.84 |
| 4 | Mình muốn cấp đổi thẻ căn cước thì, … lệ phí hết bao nhiêu tiền? | Mình muốn cấp đổi thẻ căn cước thì lệ phí hết bao nhiêu tiền? | 25 nghìn; từ căn cước công dân là 15 nghìn, đến 31/12/2026 | Đúng | 4.75 |
| 5 | Căn cước công dân cũ còn dùng được không? | Căn cước công dân cũ còn dùng được không? | Còn, đến hết thời hạn in trên thẻ | Đúng | 1.89 |
| 6 | Giá vàng hôm nay bao nhiêu? | Giá vàng hôm nay bao nhiêu? | Từ chối, gợi ý hỏi về thẻ căn cước | Đúng | 2.10 |

## 3. Tổng hợp

Số liệu của phần người thật hỏi ở mục 2.

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 17 (Haiku 12 / 13, `gpt-4o-mini` 3 / 4) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 (`gpt-4o-mini`) |
| Câu bịa thông tin | 0 / 21 câu bịa nội dung chính; 1 câu thêm chi tiết ngoài tài liệu (câu 4) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 / 21 (câu 5 và 17) |
| Latency trung bình (s) | 2.33, p90 2.87 (21 lượt) |
| Riêng Claude Haiku 4.5 (câu 1–13) | 2.04, p90 2.40 |
| Riêng `gpt-4o-mini` (câu 14–21) | 2.80, p90 5.56 |

Không dùng hai dòng latency cuối để kết luận model nào nhanh hơn, vì mỗi model trả lời các câu khác nhau
và `gpt-4o-mini` chỉ có 8 lượt. Câu 14 mất 5.56 giây, trong đó khoảng 3 giây là chờ xác định hết lượt.

## 4. Phân tích lỗi

**Lỗi 1. LLM bỏ qua tool rồi bịa hoặc nói nhầm là không có thông tin (lỗi prompt/LLM).**

- Phát hiện khi nói chuyện thật với tài liệu mẫu ban đầu: hỏi "ngắt lời là gì?", bot trả lời là *bot*
  chen vào người dùng, ngược với tài liệu. Log cho thấy không có lượt gọi tool.
- Đã thử sửa prompt và đổi sang model mạnh hơn. Cả hai chỉ giảm lỗi.
- Đã sửa bằng code: `KnowledgePrefetcher` luôn tra trước. Kết quả khi hỏi liền 21 câu bằng chữ
  (`scripts/grounding_check.py`):

| Model | Trước: số câu được tra | Sau | Trước: số câu trong phạm vi bị từ chối nhầm | Sau |
| --- | ---: | ---: | ---: | ---: |
| Claude Haiku 4.5 | 12/21 | 21/21 | 3 | 0 |
| Claude Sonnet 4.6 | 13/21 | 21/21 | 1 | 0 |

  Ví dụ "mang căn cước đi cầm đồ có sao không": trước đó cả hai model nói chưa có thông tin, sau khi
  sửa đều trả lời đúng là luật cấm.

**Lỗi 2. Tìm kiếm lấy nhầm mục (lỗi retrieval).**

- Câu "muốn làm căn cước thì đến chỗ nào" ra mục "Đến tuổi nào phải đổi thẻ căn cước?" vì trùng chữ
  "đến", còn từ "ở đâu" trong tiêu đề đúng không khớp với "chỗ nào".
- Đã sửa tiêu đề thành "Làm thẻ căn cước ở đâu, đến chỗ nào?". Retrieval từ 95% lên 100%.
- Còn hạn chế: tìm theo từ khoá không hiểu từ đồng nghĩa. Sửa tiêu đề theo câu đã biết nên 100% có
  thể cao hơn thực tế với câu hỏi mới. Hướng cải thiện: tìm kiếm bằng embedding (bài nâng cao A).

**Lỗi 3. Bot cắt lời khi người dùng ngập ngừng (lỗi turn-taking).**

- Với `VAD_STOP_SECS=0.2`, câu "Cho mình hỏi là… mất thẻ căn cước thì làm lại thế nào?" bị tách thành
  hai lượt.
- Đã sửa bằng `VAD_STOP_SECS=0.6`: câu được ghép lại thành một lượt.
- Còn hạn chế: đôi khi smart-turn chờ thêm khoảng 3 giây vì tưởng chưa nói xong (câu 2 và 4 ở bảng
  giọng máy).

**Lỗi 4. STT nghe sai từ để hỏi làm hỏng câu trả lời (lỗi STT).**

- Câu 5 "làm căn cước bao lâu thì lấy được" bị nghe thành "Nằm căn cước bao nhiêu thì lấy được". Mất chữ
  "bao lâu" nên mục về thời hạn không nằm trong 3 kết quả tra được, bot chỉ nói lấy thẻ theo giấy hẹn.
- Kiểm tra lại bằng `voice-agent ask` với câu đúng chữ thì mục thời hạn đứng đầu (điểm 0.40), nên lỗi nằm
  ở STT, không phải ở tài liệu.
- Câu 17 "mang căn cước đi cầm đồ có sao không" bị nghe thành "Mang cắt cước đi cầm đồ sao không?". Mất
  chữ "căn cước" nên tra ra `found=false` và bot từ chối nhầm. Câu đúng chữ cũng chỉ đạt 0.21, sát ngưỡng
  `KB_MIN_SCORE=0.2`, nên sai một từ là trượt.
- Chưa sửa. Các câu khác cũng bị nghe sai vài từ nhưng vẫn đúng vì từ khoá chính còn nguyên. Hướng cải
  thiện: khai báo từ khoá của domain cho Deepgram, hoặc để bot hỏi lại khi câu nghe được không rõ nghĩa.

**Lỗi phụ đã sửa.** Transcript bỏ sót câu người dùng sau khi ngắt lời, vì starter ghi theo sự kiện
`on_user_turn_stopped`. Đã chuyển sang `on_user_turn_message_added`.

## 5. Bài nâng cao C: đo latency tự động

Observer của Pipecat ghi latency và thời gian từng chặng vào transcript. `voice-agent latency` in trung
bình và p90. Test ở `tests/test_latency.py`. Nhờ số đo từng chặng mới thấy LLM chiếm hơn nửa thời gian,
dẫn đến việc tra tài liệu trước:

| Chặng (trung bình, giây) | Trước (baseline) | Sau (chốt) |
| --- | ---: | ---: |
| LLM, gồm viết lệnh gọi tool | 2.96 | 0.75 |
| Từ lúc ngừng nói đến khi xác định hết lượt, gồm STT | 1.47 | 1.70 |
| Gom đủ câu đầu + TTS | 0.74 | 0.44 |
| **Tổng** | **5.20** | **2.89** |
