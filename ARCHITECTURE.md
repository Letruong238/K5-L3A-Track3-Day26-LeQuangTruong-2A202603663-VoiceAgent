# Voice Agent Architecture Record — Trợ lý Căn cước

## 1. System overview

**Domain:** hỏi đáp thủ tục cấp, cấp đổi, cấp lại thẻ căn cước.
**Người dùng:** người dân muốn hỏi nhanh bằng giọng nói trước khi đi làm thủ tục.
**Phạm vi:** độ tuổi, nơi làm, thời hạn, các bước, mất hoặc hỏng thẻ, lệ phí, giấy tờ cũ, tích hợp
giấy tờ, hành vi bị cấm, nhận thẻ tại nhà. **Ngoài phạm vi:** mọi chủ đề khác, bot từ chối.

```mermaid
flowchart LR
    U(["Người dân"]) -->|giọng nói| T1["WebRTC"]
    T1 --> VAD["Silero VAD 0.6s<br/>+ smart-turn"]
    VAD --> STT["Deepgram nova-3 · vi"]
    STT --> PRE["KnowledgePrefetcher<br/>code luôn tra trước"]
    PRE --> LLM["Claude Haiku 4.5"]
    PRE <-->|search_knowledge| KB[("knowledge/faq.md<br/>18 mục")]
    LLM <-.->|"tra thêm nếu cần"| KB
    LLM --> TTS["Cartesia sonic-3.6<br/>giọng Lien"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    PRE -.-> LOG[("logs/transcript-*.jsonl<br/>lời thoại + latency")]
    LLM -.-> LOG
```

Một lượt: VAD thấy im lặng 0.6 giây thì smart-turn xét người dùng đã nói hết ý chưa. STT đưa chữ ra,
code tra tài liệu bằng chính câu đó, Claude viết câu trả lời từ kết quả tra, TTS đọc lên.

**Khác với starter:**

| File | Thay đổi |
| --- | --- |
| `src/voice_agent/grounding.py` | Mới: code tự tra tài liệu trước mỗi câu trả lời |
| `src/voice_agent/latency.py` | Mới (bài nâng cao C): đo latency từng lượt, lệnh `voice-agent latency` |
| `src/voice_agent/bot.py` | Gắn hai phần trên; sửa lỗi transcript bỏ sót câu người dùng |
| `src/voice_agent/prompts.py` | Quy tắc 3, 4, 6 viết lại cho khớp cách tra mới |
| `scripts/` | `voice_bench.py` đo tuning lặp lại được, `grounding_check.py` kiểm tra grounding |

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram `nova-3` | `AGENT_LANGUAGE=vi` | Anthropic không có STT; Deepgram có tiếng Việt và nhận dạng streaming |
| LLM | Anthropic `claude-haiku-4-5` | `temperature=0.3`, `max_tokens=300` | Nhanh hơn Sonnet 4.6 khoảng 1.7 giây, vẫn đúng 6/6 (mục 4). Model Claude 5.5 từ chối `temperature=0.3` nên không dùng |
| TTS | Cartesia `sonic-3.6` (mặc định của Pipecat) | giọng Lien | Giọng nữ tiếng Việt rõ, nhẹ. Với Cartesia, `TTS_SPEED` và `TTS_INSTRUCTIONS` không có tác dụng |
| VAD / turn-taking | Silero + smart-turn | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, cho ngắt lời | Hết bị cắt lời khi ngập ngừng, latency gần như không đổi |
| Knowledge base | 18 mục, từ Luật Căn cước hợp nhất 2026 | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Top 3 giúp trả lời được khi mục đúng không đứng đầu; ngưỡng 0.2 chặn cả 4 câu ngoài phạm vi |

**Nguồn từng nhóm mục** (Văn bản hợp nhất 09/VBHN-VPQH ngày 05/02/2026):

| Nội dung | Căn cứ |
| --- | --- |
| Tuổi phải làm thẻ | Điều 19 |
| Tuổi phải đổi thẻ | Điều 21 |
| Các bước làm thẻ, thủ tục cho trẻ em, nhận thẻ tại nhà | Điều 23 |
| Mất hoặc hỏng thẻ, cấp lại trực tuyến | Điều 24, khoản 4 Điều 25 |
| Thời hạn 7 ngày làm việc | Điều 26 |
| Nơi làm thẻ | Điều 27 |
| Tích hợp giấy tờ | Điều 22 |
| Hành vi bị cấm | Điều 7 |
| Miễn lệ phí | Điều 38, Thông tư 117/2026/TT-BTC |
| Mức lệ phí | Thông tư 64/2025/TT-BTC, theo Tạp chí Luật sư Việt Nam |
| Căn cước công dân và chứng minh nhân dân cũ | Điều 46 |

Mức lệ phí giảm chỉ áp dụng đến hết 31/12/2026, sau ngày này phải cập nhật `knowledge/faq.md`.

## 3. Grounding và an toàn

- **Luôn tra trước:** `KnowledgePrefetcher` đứng ngay trước LLM. Khi lượt mới là câu người dùng nói,
  nó chạy `search_knowledge` và ghi kết quả vào ngữ cảnh như một lượt gọi tool. LLM không thể bỏ qua
  bước này. LLM vẫn có tool để tra thêm với từ khoá khác.
- **Vì sao cần:** khi để LLM tự quyết, cả Haiku và Sonnet đều bỏ qua tool ở một số câu, dẫn đến bịa
  hoặc nói nhầm là không có thông tin. Số đo ở [EVALUATION.md](docs/EVALUATION.md) mục 4.
- **`found=false`:** kết quả rỗng, prompt yêu cầu nói chưa có thông tin rồi gợi ý chủ đề khác.
- **System prompt:** chỉ dùng thông tin trong kết quả tool, không suy đoán, tối đa 3 câu ngắn, không
  markdown. Chào hỏi và cảm ơn thì trả lời tự nhiên.
- **Log:** transcript chỉ có chữ và số đo, không ghi âm thanh, không ghi API key. `logs/` và `.env`
  không được commit.
- **Giới hạn:** bot không thay thế tư vấn pháp lý; tài liệu chỉ đúng tại ngày tra cứu 12/12/2026.

## 4. Thí nghiệm tuning

**Cách đo.** `scripts/voice_bench.py` đóng vai trình duyệt, phát cùng 6 câu hỏi vào bot thật qua WebRTC.
Câu hỏi do **giọng máy** (Cartesia, giọng Minh) đọc, không phải người thật, để mọi cấu hình nghe đúng
một đoạn âm thanh. Hai câu có quãng ngập ngừng 1 giây để thử bị cắt lời. Latency tính từ lúc ngừng
nói đến lúc bot phát tiếng đầu tiên, gồm cả thời gian VAD chờ. Đúng / tổng do đọc lại câu trả lời và
đối chiếu tài liệu.

Baseline là giá trị mặc định của starter, chỉ đổi provider: Deepgram, Claude Sonnet 4.6, Cartesia.

| # | Thay đổi so với baseline | Latency TB (s) | p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline (`VAD_STOP_SECS=0.2`, Sonnet 4.6) | 5.20 | 7.89 | 1 | 6/6 | LLM chiếm 2.66 giây vì phải gọi hai lượt |
| 1 | `VAD_STOP_SECS=0.6` | 5.27 | 7.54 | 0 | 6/6 | Chờ thêm 0.4 giây nhưng bù lại ở bước xác định hết lượt |
| 2 | `LLM_MODEL=claude-haiku-4-5` | 3.54 | 5.42 | 1 | 6/6 | LLM giảm còn 1.32 giây |
| 3 | `LLM_MAX_TOKENS=150` | 5.62 | 7.21 | 1 | 6/6 | Không nhanh hơn, một câu bị cụt đuôi |
| 4 | **Chốt:** #1 + #2 + code tra trước | **2.89** | **4.94** | **0** | 6/6 | LLM còn 0.75 giây vì chỉ gọi một lượt |

Cấu hình 0, 2, 3 có 5 số đo vì câu bị cắt lời không đo được latency. So trên cùng 5 câu đó, cấu hình 4
là 3.10 giây và baseline là 5.20 giây.

**Kết luận.** Chốt #4. `VAD_STOP_SECS=0.6` tránh tách một câu hỏi thành hai lượt. Haiku và việc tra
trước cắt phần tốn thời gian nhất là LLM. `LLM_MAX_TOKENS=150` bị loại vì chỉ giới hạn độ dài, không
làm token đầu ra sớm hơn. Trade-off: code tra bằng nguyên văn câu nói, nên câu hỏi nối tiếp thiếu chủ
đề (ví dụ "thế còn phí thì sao") phụ thuộc vào việc LLM tự tra thêm.

**Giới hạn của phép đo.** Mỗi cấu hình chỉ chạy một lần 6 câu, nên chênh lệch nhỏ như #0 và #1 không
có ý nghĩa. Ở cấu hình chốt, 4/6 câu mất khoảng 1.8–2.1 giây, 2 câu mất gần 5 giây do smart-turn
tưởng người dùng chưa nói xong.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có. 4/4 câu ngoài phạm vi bị từ chối khi hỏi bằng chữ; câu giá vàng bị từ chối cả khi hỏi bằng giọng |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có. STT nghe "giảm độ trễ" thành "xả bọn trễ", bot hỏi lại (phiên `743cf890`, tài liệu mẫu ban đầu) |
| Người dùng ngắt lời | Bot dừng nói, nghe và trả lời câu mới | Có. Phiên `743cf890` ghi `interrupted: true` rồi trả lời câu chen vào |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo trước khi chạy | Một phần. Key sai báo "key bị từ chối (HTTP 401)". Chưa thử 429 và timeout |
| Người dùng im lặng lâu | Bot chờ, không tự nói; Pipecat tự đóng phiên khi rảnh lâu | Có. Log phiên `e147fe56` ghi `CancelFrame (reason: idle timeout)` |

## 6. Reproducibility

- Python 3.13.15, `pipecat-ai` 1.18.0, `anthropic` 1.17.0, `deepgram-sdk` 7.23.0.
- Windows 11, Intel Core i5-12500H, RAM 16 GB. Bot chạy local, STT, LLM và TTS gọi qua Internet. Không đo
  tốc độ mạng.
- Cấu hình chốt nằm trong `.env.example`; chỉ cần điền 3 API key.

```powershell
voice-agent run                                    # nói chuyện với bot
voice-agent latency "logs/transcript-*.jsonl"      # trung bình và p90
python scripts/voice_bench.py "chot"               # đo lại bằng 6 câu ghi sẵn (tốn tiền API)
python scripts/grounding_check.py                  # hỏi liền 21 câu bằng chữ (tốn tiền API)
```

Để đo lại cấu hình 0–3 cần bỏ `KnowledgePrefetcher` khỏi `bot.py`, vì các lần đo đó chạy trước khi có nó.
