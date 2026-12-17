# 02 — Đặc tả Công việc Main Dev, Khó khăn & 5 Đánh đổi

---

## 1. Đặc tả Phạm vi Công việc của Bạn (Main Dev & QA)

| Khối việc | Đầu ra bắt buộc (`src/`, `backend/`, `docs/`) | Tiêu chuẩn xong (DoD) |
| :--- | :--- | :--- |
| **1. API Contract & Governance** *(Đã xong khung)* | `backend/schemas.py`, `mock_data.py`, `state.py`, `main.py` | 11 endpoints `/api/v1/*`, Swagger `/docs`, Consent C1/C2, Re-Masking, `HTTP 403/409/422`, Audit SHA-256. |
| **2. Lõi Tài chính (`17/12`)** | `src/core/` (`cashflow.py`, `policy.py`, `governance.py`) | `verify_practice_set.py` **50/50 & 684/684**, SciPy MILP `R-18`, Monte Carlo CFaR, `R-19/R-19b`. |
| **3. AI Flow & Legal RAG (`18/12`)** | `knowledge/legal_corpus.json`, `src/agent/` (8 tools, Advisory, Critic) | Chạy thật qua `LLMGateway` (Gemini→OpenAI→Deterministic), `< 3s`/lượt, **0% bịa số**. |
| **4. `D-13` Cold-Start ML & Adaptive Gates (`19/12`)** | `src/ml/` (Seasonal Profile Preset, Cashflow Health Scorecard, Isolation Forest/MAD, Adaptive Gate interfaces) | `< 50ms`/lần gọi, test bất biến P0 (`50/50`, `684/684`), kiểm tra độ nhạy `±20%`, 0 nhãn giả/0 AUC giả (§9.3C). |
| **5. QA, PR & 4 Tech Docs (`20–23/12`)** | Review PR `frontend/`, test 1.350 hồ sơ, `#6 Sequence`, `#7 API Spec`, `#8 Prompt`, `#10 README`, `#11 Video` | 0 lỗi `pytest`, đồng nhất commit hash, nộp `.zip` trước `23:59 23/12`. |

**Ngoài phạm vi (Không làm để giữ tiến độ):** Không code giao diện UI trong `frontend/` (đội làm qua PR), không tự phê duyệt/giải ngân tín dụng, không fine-tune LLM học thuộc luật.

---

## 2. 5 Khó khăn Thực tế Cần Đề phòng

1. **Quỹ thời gian 7 ngày (`16–23/12`) nhưng phải build mới cả Core + ML + AI Flow:** Nếu làm tuần tự đợi xong hết mới nối Frontend thì chắc chắn trễ.
2. **Đồng đội UX/UI không có file `working_capital.sqlite` (73 MB):** Dataset nằm trong `.gitignore` (`D-05`), nên Backend phải chạy được 4 ca demo mà không phụ thuộc file SQLite.
3. **Ảo giác số liệu & lệch luật (Hallucination):** LLM rất dễ làm tròn sai tiền (vd `4,035 tỷ` thành `4,1 tỷ`) hoặc trích sai ngày hiệu lực Thông tư 29/2026 (`15/08/2026`) và Luật TCTD 32/2024.
4. **Ràng buộc PDPL 91/2025 & Cục A05:** Gửi dữ liệu HKD qua API Gemini/OpenAI ở nước ngoài dễ bị giám khảo hỏi về rò rỉ PII (MST, SĐT, CCCD) và lưu log phía nhà cung cấp.
5. **Bẫy nghiệp vụ trong dữ liệu thật:** Nhóm 20 HKD `SME1301..1328` có `recovery_week = None` (vay dễ gây vỡ nợ, `R-19b`) và ca `SME1338` chỉ còn **2 ngày** tới hạn chi (`2026-12-05`).

---

## 3. Bảng 5 Đánh đổi Kỹ thuật & Nghiệp vụ (Trade-offs)

| # | Vấn đề đánh đổi | Phương án ĐÃ CHỌN | Phương án LOẠI BỎ | Lý do chọn & Cách bù đắp nhược điểm |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Tín dụng vs AI** | **Lai Python Core + 3 ML nhỏ (`D-10`)** | Pure ML thay công thức / Pure LLM | Giữ `50/50` & `684/684` tuyệt đối; ML chỉ bổ trợ tín hiệu mùa vụ/HKD/bất thường, không ghi đè quy tắc kế toán. |
| **2** | **Pháp lý & Pháp chế** | **Versioned Legal RAG (`legal_corpus.json`)** | Fine-tune LLM học thuộc luật NHNN | Tra đúng Điều/Khoản/Ngày hiệu lực, sửa luật trong 1 phút không tốn tiền train; kết hợp `Legal Critic` kiểm tra đầu ra. |
| **3** | **Số lượng LLM Agents** | **2 Vai trò chuyên trách (Advisory + Critic)** | 1 Prompt gộp hoặc 5–6 Agents | 2 vai trò đủ tách *biên dịch số* và *soi lỗi tuân thủ*, giữ độ trễ `< 3s` và không vỡ chi phí token. |
| **4** | **Nhà cung cấp LLM & PDPL** | **Gemini (`store=False`) → OpenAI fallback → Deterministic** | Chỉ gọi 1 hãng / API free có lưu prompt | Tránh sập khi demo; che PII trước khi gọi (`mask_pii_first`) + bật `store=False` + ghi rõ hồ sơ DPIA/TIA Cục A05 trong BRD. |
| **5** | **Tiến độ Team** | **API-Contract-First (`D-11`) + Starter `frontend/`** | Đợi xong Backend mới mở API | UX/UI code song song ngay từ `16/12` qua Swagger `/docs`; dữ liệu mock 4 ca demo khớp sẵn schema thật. |
