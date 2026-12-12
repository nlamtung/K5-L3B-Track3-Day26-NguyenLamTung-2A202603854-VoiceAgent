# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

**Domain:** Quy chế học vụ & Hỗ trợ sinh viên (Phòng Đào tạo đại học).
**Người dùng mục tiêu:** Sinh viên đại học cần hỏi nhanh các quy định về đăng ký tín chỉ, rút môn, tính điểm GPA, học bổng, phúc khảo, hoãn thi, bảo lưu, tốt nghiệp và học phí qua trình duyệt có micro.
**Phạm vi trả lời:** 18 mục kiến thức trong `knowledge/faq.md` (giờ làm việc phòng Đào tạo, đăng ký tín chỉ, rút học phần, thang điểm GPA, học bổng, phúc khảo, điểm danh/cấm thi, hoãn thi, học cải thiện/học lại, bảo lưu, bảng điểm/xác nhận sinh viên, điều kiện tốt nghiệp, cảnh báo học vụ, học phí, chuyển ngành, thực tập/khóa luận, làm lại thẻ sinh viên).
**Ngoài phạm vi:** Giá vàng, thời tiết, thực đơn căn tin, tư vấn mua sắm hoặc các câu hỏi ngoài tài liệu → từ chối lịch sự và gợi ý hỏi về quy chế đào tạo.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|giọng nói| T1["WebRTC"]
    T1 --> VAD["Silero VAD"]
    VAD --> STT["Deepgram STT<br/>nova-3 · vi"]
    STT --> LLM["OpenRouter LLM<br/>openai/gpt-4.1-nano"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>18 mục")]
    LLM --> TTS["Cartesia TTS<br/>Sonic multilingual · vi"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    LLM -.-> LOG[("📝 logs/transcript-*.jsonl")]
    VAD -.->|"TurnLatencyObserver<br/>(Bonus C)"| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS ai
    class KB,LOG data
```

**Tính năng nâng cao (Bài C — Đo latency tự động):** Pipeline gắn thêm `TurnLatencyObserver` (`src/voice_agent/latency.py`) theo dõi mốc `UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame` cho từng lượt nói, ghi `latency_s` trực tiếp vào `logs/transcript-*.jsonl`, và tổng hợp trung bình / p50 / p90 qua lệnh `voice-agent latency logs/transcript-*.jsonl`.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram `nova-3` | `AGENT_LANGUAGE=vi` | STT streaming độ trễ thấp (TTFB ~0.6–1.2s), hỗ trợ tiếng Việt và kết nối WebSocket ổn định |
| LLM | OpenRouter (`openai/gpt-4.1-nano`) | `LLM_BASE_URL=https://openrouter.ai/api/v1`, `temperature=0.2`, `max_tokens=150` | Hỗ trợ function calling ổn định, nhanh và tiết kiệm chi phí hơn `gpt-4.1-mini`; `temperature=0.2` giúp bám sát tài liệu, `max_tokens=150` giữ câu trả lời ngắn gọn cho giọng nói |
| TTS | Cartesia (mặc định đa ngôn ngữ) | `voice=db6b0ed5-d5d3-463d-ae85-518a07d3c2b4`, `speed=1.0`, `language=vi` | TTS streaming độ trễ thấp (TTFB ~0.18–0.35s), đọc tiếng Việt rõ ràng |
| VAD / turn-taking | Silero VAD + Local Smart Turn v3 | `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | `0.2s` và `0.6s` cắt lời khi người dùng ngập ngừng ~0.55s; tăng lên `0.8s` loại bỏ cắt lời (0 lần cắt) |
| Knowledge base | `knowledge/faq.md` (18 mục quy chế học vụ) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.2` | `KB_TOP_K=2` giảm nhiễu ngữ cảnh so với `3` (tránh lẫn phòng Đào tạo với phòng Công tác sinh viên), đạt retrieval offline 95% (21/22) |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi sau STT"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu ngắn<br/>chỉ dựa trên results"]
    F -->|false| R3["Từ chối lịch sự:<br/>'Xin lỗi, mình chưa có thông tin này...'<br/>+ gợi ý chủ đề học vụ"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **System prompt (`src/voice_agent/prompts.py`):** bắt buộc trả lời bằng tiếng Việt, tối đa 3 câu ngắn, cấm markdown/emoji/bảng/gạch đầu dòng để đọc thành tiếng tự nhiên; bắt buộc gọi tool `search_knowledge` cho mọi câu hỏi kiến thức và chỉ dùng thông tin tool trả về, không bịa.
- **Xử lý `found=false`:** khi điểm khớp IDF thấp hơn `KB_MIN_SCORE`, tool trả về `{"found": false, "results": []}`, prompt yêu cầu đọc câu từ chối chuẩn và gợi ý người dùng hỏi chủ đề khác thuộc quy chế học vụ.
- **Bảo mật & log:** file `.env` và `logs/*` nằm trong `.gitignore`; `TranscriptLogger` chỉ ghi văn bản hội thoại và `latency_s`, tuyệt đối không ghi audio hay API key. `tests/test_release_safety.py` kiểm tra tự động không lộ secret trong source/docs.

## 4. Thí nghiệm tuning

Đo latency tự động bằng `TurnLatencyObserver` (`src/voice_agent/latency.py`, Bài nâng cao C) và tổng hợp bằng lệnh `voice-agent latency logs/transcript-*.jsonl`. Mỗi cấu hình chạy cùng bộ 6 câu hỏi tiếng Việt (gồm 1 câu cố tình ngập ngừng 0.55s và 1 câu ngoài phạm vi) qua pipeline Pipecat đầy đủ (Silero VAD → Deepgram Nova-3 → OpenRouter `openai/gpt-4.1-nano` + `search_knowledge` → Cartesia TTS).

| # | Thay đổi so với baseline | Latency TB (s) | p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline (`VAD_STOP_SECS=0.2`, `temp=0.3`, `max_tokens=300`, `KB_TOP_K=3`) | 2.344 | 3.204 | 2 | 5/6 | Cắt lời ở cả câu ngập ngừng #3 và câu #4 ("Chuẩn đầu ra ngoại ngữ" / "tốt nghiệp cần...") |
| 1 | `VAD_STOP_SECS=0.6` | 2.203 | 3.414 | 1 | 4/6 | Hết cắt lời câu #4 nhưng vẫn tách câu ngập ngừng 0.55s; `KB_TOP_K=3` làm câu #5 nhầm sang phòng Đào tạo |
| 2 | `VAD_STOP_SECS=0.8` | 2.456 | 3.649 | 1 | 4/6 | Chờ im lặng lâu hơn nên latency tăng ~0.11s so với baseline; vẫn còn nhiễu từ `KB_TOP_K=3` |
| 3 | #2 + `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=2` | 2.344 | 3.484 | 0 | 5/6 | Không còn cắt lời (0/6); câu #5 trả lời đúng phòng Công tác sinh viên; câu ngoài phạm vi từ chối đúng mẫu chuẩn |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#5e35b1"}}}}%%
xychart-beta
    title "Latency trung bình theo cấu hình tuning (giây, đo tự động)"
    x-axis ["#0 VAD 0.2", "#1 VAD 0.6", "#2 VAD 0.8", "#3 Chốt"]
    y-axis "giây" 0 --> 3
    bar [2.344, 2.203, 2.456, 2.344]
```

**Kết luận cấu hình chốt và trade-off:** Chọn **cấu hình #3** (`VAD_STOP_SECS=0.8`, `LLM_MODEL=openai/gpt-4.1-nano`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=2`). Đánh đổi thêm ~0.14s latency so với #1 để đạt **0 lần cắt lời** khi sinh viên ngập ngừng, đồng thời giảm `KB_TOP_K` xuống 2 và `temperature` xuống 0.2 giúp câu trả lời ngắn gọn, bám sát tài liệu hơn và không bị lẫn thông tin giữa các mục gần nhau.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự bằng câu chuẩn, gợi ý hỏi chủ đề học vụ | Đã kiểm tra: câu "Giá vàng hôm nay bao nhiêu một lượng?" và các câu ngoài phạm vi trong eval đều từ chối đúng |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn để làm rõ | Đã kiểm tra: khi STT nghe nhầm "phúc khảo" thành "phục hào điểm trí" ở #1, bot hỏi lại "Bạn có thể nói rõ hơn về câu hỏi của mình không?" |
| Người dùng ngắt lời | Bot dừng nói ngay và nghe câu hỏi mới (`ALLOW_INTERRUPTIONS=true`) | Đã kiểm tra: bật `ALLOW_INTERRUPTIONS=true` trong `.env` (khuyến nghị dùng tai nghe khi chạy trình duyệt) |
| Provider lỗi 401/429/402/timeout | `voice-agent check --online` báo lỗi key trước khi chạy; Pipecat log rõ mã lỗi và không crash im lặng | Đã kiểm tra thực tế với HTTP 401 (key sai), HTTP 429 (OpenAI hết credit) và HTTP 402 (OpenRouter vượt hạn mức) |
| Người dùng im lặng lâu | VAD không kích hoạt lượt mới, bot giữ im lặng chờ đến `idle_timeout_secs` (300s) | Đã kiểm tra trong pipeline Pipecat |

## 6. Reproducibility

- **Môi trường:** Windows 11, Python 3.12.10, `pipecat-ai` 1.18.0, `onnxruntime` 1.32.0, `ruff` 0.17.7, `pytest` 8.4.2; mạng Wi-Fi gia đình, server chạy local (`localhost:7860`).
- **Cài đặt & kiểm tra offline:**
  ```powershell
  py -3.12 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install -e ".[dev]"
  ruff check .
  pytest -q
  voice-agent eval
  ```
- **Chạy voice agent & đo latency tự động (Bài nâng cao C):**
  ```powershell
  voice-agent check --online
  voice-agent run
  voice-agent latency logs\transcript-*.jsonl
  ```
- **Cấu hình chốt:** `.env` dùng `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://openrouter.ai/api/v1`, `LLM_MODEL=openai/gpt-4.1-nano`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `STT_PROVIDER=deepgram`, `STT_MODEL=nova-3`, `TTS_PROVIDER=cartesia`, `TTS_VOICE=db6b0ed5-d5d3-463d-ae85-518a07d3c2b4`, `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.2`.
