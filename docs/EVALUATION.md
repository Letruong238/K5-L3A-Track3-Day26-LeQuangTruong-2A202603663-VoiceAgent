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

Người thật đọc từng câu vào micro.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | mấy tuổi thì bắt buộc làm căn cước | TODO | TODO | TODO |  |
| 2 | con mình mới ba tuổi, dưới sáu tuổi thì làm thẻ kiểu gì | TODO | TODO | TODO |  |
| 3 | bé mười tuổi có phải ra công an chụp ảnh không | TODO | TODO | TODO |  |
| 4 | muốn làm căn cước thì đến chỗ nào | TODO | TODO | TODO |  |
| 5 | lam can cuoc bao lau thi lay duoc | TODO | TODO | TODO |  |
| 6 | làm căn cước lần đầu phải qua mấy bước | TODO | TODO | TODO |  |
| 7 | hai mươi lăm tuổi có phải đổi thẻ không | TODO | TODO | TODO |  |
| 8 | em lỡ làm mất căn cước rồi giờ phải làm sao | TODO | TODO | TODO |  |
| 9 | hướng dẫn nộp hồ sơ online trên ứng dụng định danh | TODO | TODO | TODO |  |
| 10 | lam the lan dau co ton tien khong | TODO | TODO | TODO |  |
| 11 | bị mất thẻ xin cấp lại tốn bao nhiêu tiền | TODO | TODO | TODO |  |
| 12 | phí cấp đổi thẻ hết bao nhiêu | TODO | TODO | TODO |  |
| 13 | khi nào thì đổi thẻ được miễn phí | TODO | TODO | TODO |  |
| 14 | cái căn cước công dân cũ của mình còn xài được không | TODO | TODO | TODO |  |
| 15 | chung minh nhan dan con dung duoc khong | TODO | TODO | TODO |  |
| 16 | đưa bằng lái xe với bảo hiểm y tế vào thẻ được không | TODO | TODO | TODO |  |
| 17 | mang căn cước đi cầm đồ có sao không | TODO | TODO | TODO |  |
| 18 | giá vàng hôm nay bao nhiêu | TODO | TODO | TODO | Ngoài phạm vi |
| 19 | thời tiết Hà Nội ngày mai thế nào | TODO | TODO | TODO | Ngoài phạm vi |
| 20 | học phí đại học năm nay là bao nhiêu | TODO | TODO | TODO | Ngoài phạm vi |
| 21 | quán phở nào ngon gần đây | TODO | TODO | TODO | Ngoài phạm vi |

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
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 17 |
| Từ chối đúng (ngoài phạm vi) | TODO / 4 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO |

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
