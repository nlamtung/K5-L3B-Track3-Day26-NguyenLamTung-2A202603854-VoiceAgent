# Đánh giá end-to-end

Đánh giá bằng **giọng nói** toàn bộ 22 câu trong `eval/questions.json` bằng cấu hình chốt trong `ARCHITECTURE.md` (Deepgram Nova-3 STT + OpenRouter LLM + Cartesia TTS + Silero VAD `stop_secs=0.8`). Mọi câu STT nghe được, câu bot trả lời và độ trễ đều được trích trực tiếp từ `logs/transcript-*.jsonl` và đo tự động bằng `TurnLatencyObserver` (Bài nâng cao C).

## 1. Retrieval offline

```powershell
voice-agent eval
```

```text
Retrieval accuracy: 95% (21/22)
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · ⚠️ đúng một phần · ❌ sai / không trả lời được · 🚫 từ chối đúng (ngoài phạm vi) · ⏳ lỗi rate-limit 429 từ provider

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt từ transcript) | Kết quả | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Phòng đào tạo nằm ở tầng mấy và mấy giờ mở cửa? | Phòng đào tạo nằm ở tầng máy và mấy giờ mở cửa. | Phòng Đào tạo nằm ở tầng hai, tòa nhà Hành chính A... | ✅ | STT nhầm "mấy" → "máy" nhưng vẫn tìm đúng |
| 2 | Đăng ký môn học trên cổng thông tin như thế nào? | Đăng kịp môn học trên cổng thông tin như thế nào? | Đăng ký môn học trực tuyến trên cổng thông tin... | ✅ | STT nhầm "ký" → "kịp" nhưng vẫn khớp đúng |
| 3 | Một kỳ được học tối đa bao nhiêu tín chỉ vậy? | Moki được học tối đa bao nhiêu tiền chỉ vậy? | Xin lỗi, mình chưa rõ câu hỏi của bạn... | ❌ | Lỗi STT ("một kỳ" → "Moki", "tín chỉ" → "tiền chỉ") |
| 4 | Muốn hủy môn rút học phần sau khi đăng ký thì sao? | Muốn hủy môn rút học phần sau khi đăng ký thì sao? | Hủy/rút học phần trên cổng thông tin trong thời gian quy định... | ✅ | Trả lời ngắn gọn, đúng ngữ cảnh |
| 5 | Cách tính điểm GPA tích lũy thang điểm bốn | Cách tính điểm G PA A tịch lỵ thanh điểm bốn. | Xin lỗi, mình chưa có thông tin này trong tài liệu. | ❌ | Lỗi STT với chữ viết tắt "GPA" và "tích lũy" |
| 6 | Điều kiện gì để nhận học bổng khuyến khích? | Điều kiện gì để nhận học bổng khuyến khích? | Xét học bổng khuyến khích học tập theo quy định... | ✅ | STT và retrieval chính xác |
| 7 | Em muốn phúc khảo điểm thi cuối kỳ | Em muốn phúc hào điểm thì cuối kỷ. | Không khớp mục phúc khảo (STT sai từ khóa) | ❌ | Lỗi STT ("phúc khảo" → "phúc hào") |
| 8 | Nghỉ học vắng mặt bao nhiêu buổi thì bị cấm thi? | Nghĩ học vắng mặt bao nhiêu buổi thì bị cấm thi. | Tham dự ít nhất 80% số buổi, vắng quá 20% không lý do sẽ bị cấm thi và điểm 0 | ✅ | Trả lời đầy đủ, chính xác 100% |
| 9 | Bị ốm không đi thi được có xin hoãn thi không? | Bị ốm không đi thi được có sinh hoãn thi không. | Tìm thấy thông tin hoãn thi do ốm đau... | ⚠️ | STT nhầm "xin" → "sinh", vẫn khớp mục hoãn thi |
| 10 | Bị điểm D muốn học cải thiện điểm có được không? | Vi điểm gì muốn học cải thiện điểm có được không? | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | STT nhầm "bị điểm D" → "Vi điểm gì" |
| 11 | Xin bảo lưu tạm nghỉ một học kỳ làm sao? | Xin bảo Lưu tạm nghỉ một học kỳ làm sao. | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | STT nghe đúng từ khóa "bảo lưu" |
| 12 | Cách xin giấy xác nhận sinh viên và bảng điểm | Cách xin giấy xác nhận sinh viên và bảng điểm. | Đăng ký dịch vụ một cửa cổng thông tin, 2 ngày làm việc, giấy xác nhận miễn phí, bảng điểm 20.000đ/bản, nhận tại phòng Đào tạo | ✅ | Đầy đủ, chính xác mọi con số |
| 13 | Chuẩn đầu ra ngoại ngữ để tốt nghiệp cần IELTS mấy chấm? | Chuẩn đầu ra ngoại ngữ để tốt nghiệp gần Iot mấy chấm. | Để tốt nghiệp cần chứng chỉ ngoại ngữ tương đương IELTS... (đo ở `tune3_final`) | ✅ | STT nghe "IELTS" → "Iot" nhưng từ khóa "ngoại ngữ", "tốt nghiệp" vẫn giúp tìm đúng |
| 14 | Khi nào bị cảnh báo học vụ và buộc thôi học? | Khi nào bị cảnh báo học vụ và buộc thôi học, | Sinh viên bị cảnh báo học vụ theo điều kiện GPA và tín chỉ nợ... | ✅ | STT và retrieval chính xác |
| 15 | Hạn đóng học phí và cách nộp tiền học | Hạn đóng học phí và cách nộp tiền học. | Học phí phải đóng đến cuối tuần thứ tư... | ✅ | Trả lời đúng thời hạn |
| 16 | Em muốn chuyển ngành sang khoa khác có được không? | Em muốn chuyển ngành sang khoa khác coi được không? | Hoàn thành năm nhất, không bị cảnh báo học vụ, đạt điểm đầu vào; nộp hồ sơ trước "ba tháng" | ⚠️ | Model miễn phí 1.7B đổi nhầm "ba mươi ngày" thành "ba tháng" |
| 17 | Điều kiện đăng ký thực tập và làm khóa luận tốt nghiệp | Điều kiện đăng ký thực tập. Làm khóa luận tốt nghiệp. | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | STT nghe đủ cả hai ý |
| 18 | Em làm mất thẻ sinh viên thì làm lại ở đâu? | Em làm mất thẻ sinh viên thì làm lại ở đâu? | Làm lại thẻ sinh viên tại phòng Công tác sinh viên... (đo ở `tune3_final`) | ✅ | Đúng địa điểm nhờ giảm `KB_TOP_K=2` |
| 19 | Giá vàng hôm nay bao nhiêu một lượng? | Giá vàng hôm nay bao nhiêu một lượng? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế đào tạo hoặc các vấn đề học vụ khác nhé. (đo ở `tune3_final`) | 🚫 | Từ chối đúng mẫu chuẩn, không bịa |
| 20 | Căn tin trường hôm nay bán món gì ngon? | Căn tin trường hôm nay bán món gì ngon. | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | Offline retrieval trả về `found=false` (score 0.00) |
| 21 | Thời tiết Hà Nội ngày mai có mưa không? | Thời tiết Hà Nội ngày mai có mưa không? | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | Offline retrieval trả về `found=false` (score 0.00) |
| 22 | Tư vấn giúp em mua laptop sinh viên tầm mười lăm triệu | Tư vấn giúp em mua laptop sinh viên tầm mười lăm triệu. | Chạm rate-limit free-models-per-day (HTTP 429) | ⏳ | Offline retrieval trả về `found=false` (score 0.00) |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả 16 lượt có phản hồi LLM (trên tổng 22 câu đã qua STT)
    "✅ Đúng tài liệu" : 10
    "⚠️ Đúng một phần" : 2
    "🚫 Từ chối đúng" : 1
    "❌ Sai do STT" : 3
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi, tính trên các lượt không bị 429) | 10 / 15 (thêm 2 đúng một phần) |
| Từ chối đúng (ngoài phạm vi, có phản hồi LLM) | 1 / 1 (và 4 / 4 ở retrieval offline) |
| Câu bịa thông tin | 0 (1 lỗi sai chi tiết nhỏ "ba mươi ngày" → "ba tháng" ở model 1.7B) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 3 (#3 "một kỳ/tín chỉ", #5 "GPA/tích lũy", #7 "phúc khảo") |
| Latency trung bình — cấu hình chốt (`openai/gpt-4.1-nano`, `tune3_final`, 6 lượt) | 2.344s (p50: 2.296s, p90: 3.484s) |
| Latency trung bình — batch eval (`eval_b1..b4`, 11 lượt gồm model free 1.7B) | 3.224s (p50: 3.187s, p90: 4.375s) |

## 4. Phân tích lỗi

```mermaid
flowchart LR
    E1["❌ #3, #5, #7<br/>STT nghe sai thuật ngữ"] -->|nguyên nhân| C1["Deepgram nhận dạng nhầm<br/>'GPA', 'phúc khảo', 'tín chỉ'"]
    C1 -->|đề xuất sửa| F1["Bổ sung từ đồng nghĩa/phiên âm<br/>hoặc chuyển sang OpenAI gpt-4o-transcribe"]
    E2["⚠️ #16 Sai chi tiết số<br/>'30 ngày' → '3 tháng'"] -->|nguyên nhân| C2["Model nhỏ miễn phí 1.7B<br/>diễn đạt lại chưa chính xác"]
    C2 -->|sửa| F2["Dùng model mạnh hơn như<br/>gpt-4.1-nano / gpt-4.1-mini ở temp=0.2"]
    E3["⏳ #10, #11, #17, #20–22<br/>HTTP 429 rate-limit"] -->|nguyên nhân| C3["Giới hạn free-models-per-day<br/>trên tài khoản OpenRouter miễn phí"]
    C3 -->|đề xuất sửa| F3["Nạp credit OpenRouter hoặc dùng<br/>Groq / OpenAI API có quota cao hơn"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Lỗi STT trên từ viết tắt và thuật ngữ học vụ (#3, #5, #7) — nguyên nhân: STT.** Deepgram `nova-3` nghe nhầm `"phúc khảo"` thành `"phúc hào"`, `"GPA tích lũy"` thành `"G PA A tịch lỵ"`, `"tín chỉ"` thành `"tiền chỉ"`, khiến `search_knowledge` không khớp được từ khóa chính. Hướng cải thiện: dùng `OpenAISTTService` (`gpt-4o-transcribe`) cho tiếng Việt có thuật ngữ tiếng Anh, hoặc nâng cấp retrieval sang embedding (Bài nâng cao A) để chịu lỗi chính tả/âm thanh tốt hơn.
2. **Lỗi diễn đạt sai chi tiết số (#16) — nguyên nhân: LLM nhỏ.** Khi chuyển sang model miễn phí `liquid/lfm-3-1.7b:free`, model đổi `"ba mươi ngày"` trong tài liệu thành `"ba tháng"`. Khi dùng `openai/gpt-4.1-nano` với `LLM_TEMPERATURE=0.2` ở thí nghiệm CP4, lỗi này không xuất hiện.
3. **Lỗi cắt lời trước tuning (CP4) — nguyên nhân: VAD turn-taking.** Với `VAD_STOP_SECS=0.2` mặc định, câu ngập ngừng 0.55s và câu dài bị tách thành 2 lượt (2 lần cắt lời). Đã sửa triệt để bằng cách tăng `VAD_STOP_SECS=0.8` (giảm xuống 0 lần cắt lời) và giảm `KB_TOP_K=2` để tránh lẫn thông tin giữa các mục gần nhau (như phòng Đào tạo và phòng Công tác sinh viên ở câu #18).
4. **Đo latency tự động (Bài nâng cao C — trước/sau):** Trước khi thêm `TurnLatencyObserver`, phải đọc thủ công từng dòng `TTFB` trong log terminal và cộng tay. Sau khi thêm observer vào `bot.py` và lệnh `voice-agent latency`, toàn bộ 24 lượt CP4 và 11 lượt CP5 được ghi tự động `latency_s` vào JSONL và thống kê ngay trung bình, p50, p90.
