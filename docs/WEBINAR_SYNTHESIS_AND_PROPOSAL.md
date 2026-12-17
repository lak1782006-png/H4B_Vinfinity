# Tổng hợp Chắt lọc 2 Buổi Webinar Vòng 2 & Phương án Đề xuất cho Dự án CashCompass (`H4B_Vinfinity`)

> **Mục đích tài liệu:** Chắt lọc toàn bộ bài học cốt lõi từ **Webinar Round 2 #1 (Webinar #3 — Wealify / Ryan Nghiêm)** và **Webinar Round 2 #2 (Webinar #4 — VPBank / Nguyễn Đức Anh)** thành khung đánh giá & kiểm toán khoảng trống (**Gap Audit**) cho dự án **CashCompass** (*Team VINfinity — Topic 1: AI Working Capital Financing Agent*), kèm **Phương án Đề xuất Thực thi (P0/P1/P2)** từ `16/12` đến hạn chót `23:59 ngày 23/12/2026`.
>
> **Tuân thủ Command-Gated Updates:** Tài liệu này chỉ đề xuất ở **Gói C** các cập nhật cho [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md), [PROGRESS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PROGRESS.md) và [DECISIONS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/DECISIONS.md); không tự ý ghi đè 3 file quản trị này khi chưa có lệnh xác nhận.

---

## Tài liệu Nguồn & Liên kết Nhanh

- **Tài liệu học tập đã trích xuất:**
  - [WEBINAR_ROUND2_1_STUDY_GUIDE.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/WEBINAR_ROUND2_1_STUDY_GUIDE.md) *(Webinar #3 — Product Strategy, Solution Design, 6 NFRs, KPI, User Testing, Demo 5 phút, B2L)*
  - [WEBINAR_ROUND2_2_STUDY_GUIDE.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/WEBINAR_ROUND2_2_STUDY_GUIDE.md) *(Webinar #4 — VPBank Banking AI, 4 Trụ cột AI Native Bank, 4 Red Lines, SoR Honesty, Phase 1/2, CASA ROI)*
- **Bản ghi & tài liệu gốc (cục bộ trong `references/`):**
  - [WEBINAR_ROUND_2_1_RECORDING.mp4](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_1/WEBINAR_ROUND_2_1_RECORDING.mp4)
  - [Hack4Biz_Webinar_Round_2_1_QA.pdf](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_1/Hack4Biz_Webinar_Round_2_1_QA.pdf)
  - [WEBINAR_ROUND_2_2_RECORDING.mp4](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_2/WEBINAR_ROUND_2_2_RECORDING.mp4)
  - [Huong_dan_active_login_Kiro_BUV.docx](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_2/Huong_dan_active_login_Kiro_BUV.docx)
- **Tài liệu dự án & AI Flow:**
  - [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md) · [PROGRESS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PROGRESS.md) · [DECISIONS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/DECISIONS.md)
  - [01_AI_FLOW_SPEC.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/ai_flow/01_AI_FLOW_SPEC.md) · [04_BUSINESS_FLOW_ALIGNMENT.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/ai_flow/04_BUSINESS_FLOW_ALIGNMENT.md)

---

## Phần 1 — Chắt lọc Tổng hợp 2 Buổi Webinar (#3 Wealify + #4 VPBank)

Hai buổi Webinar bổ sung cho nhau hoàn hảo: **Buổi #3 (Ryan Nghiêm — Wealify)** cung cấp **khung chấm điểm, chuẩn BA, 6 nhóm NFR, kiểm thử & cách kể chuyện sản phẩm**, còn **Buổi #4 (Nguyễn Đức Anh — VPBank)** cung cấp **luận điểm kinh doanh trực tiếp của ngân hàng ra đề, 6 đặc thù rủi ro Banking AI và 4 trụ cột kiến trúc AI Native Bank**.

### 1.1. Ma trận Hợp nhất vào 4 Trụ cột Chấm điểm Vòng 2

| Hạng mục Vòng 2 (Trọng số) | Chuẩn từ Webinar #3 (Wealify) | Chuẩn từ Webinar #4 (VPBank — Bên ra đề) | Khung Hợp nhất cho CashCompass |
|---|---|---|---|
| **Business Analysis (`30%`)** | 5W1H, As-is → To-be, Product Goal là **kết quả** (không phải tính năng), KPI đủ **5 thành phần + Guardrail**, nêu rõ **nguồn & giới hạn dữ liệu**, trích văn bản pháp lý chuẩn + review người dùng thực tế. | **Luận điểm gốc VPBank (`Slide 04/11`):** SME/HKD có doanh thu (nay đăng ký MST/thuế) nhưng thiếu vốn nhập hàng vì tiền mặt & thiếu sổ sách; RM thẩm định chậm vì gom dữ liệu nhiều hệ thống; **dòng tiền qua POS/Merchant/TK ngân hàng là evidence rõ ràng**.<br>**ROI chiến lược (Q6, Q8):** Cho SME dùng miễn phí để kéo **CASA + tăng room cho vay + bán chéo**; quy đổi tiết kiệm giờ RM trên `1M ca × 30–60p` & đồng bộ `~5.000` sales. | Định vị CashCompass là công cụ **tăng trưởng CASA & tín dụng lành mạnh** chứ không chỉ "chatbot AI": chứng minh dòng tiền POS/HĐĐT thay thế thiếu hụt BCTC ở HKD, rút ngắn thời gian rà soát hồ sơ sơ bộ cho RM, đi kèm bộ KPI 5 thành phần + Guardrail tuân thủ và tuyên bố rõ giới hạn bộ `1.350` hồ sơ giả lập. |
| **Solution Design (`25%`)** | Kiến trúc đánh trúng nguyên nhân gốc khả thi; API spec + Sequence khớp 100% với BRD; **6 nhóm NFR có ngưỡng đo** (Security/IDOR/Prompt Injection, UX, Performance, Quota/Rate Limit, Reliability/Idempotency, Operations/Audit). | **4 Trụ cột AI Native Bank & 4 Red Lines (`Slides 06–09/11`):**<br>1. Con người quyết định — AI thực hiện (6 yếu tố).<br>2. AI hỗ trợ, **Cán bộ tín dụng quyết định — AI soạn — Người ký**.<br>3. Bằng chứng tại **SoR**, *"Chỉ đọc nguồn được phép. Không gom mọi hồ sơ vào 1 câu hỏi."* và ***"Thiếu dữ liệu thì nói thiếu. Không tự vẽ ra số cho đẹp."***<br>4. **4 Red Lines:** Không tự hoàn tiền · Không tự duyệt vay · Không kết luận gian lận khi mới có 1 dấu hiệu · Không dùng dữ liệu người này trả lời người kia.<br>5. Tách **Legal/Policy Agent** vs **Advisory Agent**; **Phase 1 chỉ Read & Suggest**; **AI/ML truyền thống** cho số liệu nhạy cảm thay vì LLM (Q3); **Mask/Fake PII + mapping lại** trước LLM ngoài (Q2). | Kiến trúc 3 tầng phòng thủ (`src/ml/` local `<3 MB` → `src/core/` tất định → `src/agent/` Advisory + Legal Critic qua `LLMGateway` `store=False`) + `Layer C` (`C1/C2` Consent, Maker–Checker, Monotonic Re-Masking, SHA-256 Audit) là **khớp trực diện** triết lý VPBank — nhưng phải khóa chặt thêm **IDOR / Cross-Tenant Isolation**, **ẩn giá nội bộ (`break_even_rate_pct`) với `role=sme`**, **cơ chế khai báo thiếu dữ liệu SoR + log câu chưa trả lời**, và **middleware NFR (Request ID, Latency, Rate Limit, Idempotency)**. |
| **MVP Development (`25%`)** | Luồng E2E chạy thật với dữ liệu giả lập, xử lý ca ngoại lệ (bấm đúp/idempotency, sai quyền, lỗi ngoài), bảo mật thực chiến (PII, IDOR, injection, không lộ key). | Đóng khung **Phase 1 (Read & Suggest)** sạch lỗi; UX SME cực gọn (*đủ xử lý, thiếu báo rõ*), giấu tầng kiểm soát phức tạp ở hậu trường (Q10); có vòng **log câu hỏi AI chưa trả lời được** để tri thức hóa (**Knowledge Distillation**, Q9). | Giữ API Contract `backend/` chạy ổn định, nối dần `src/core/`, `src/ml/`, `knowledge/legal_corpus.json` vào các slot sẵn có; bổ sung ngay hàng rào Red Line #3/#4, SoR honesty, audit toàn phần AI chat, và kiểm thử hồi quy tự động. |
| **Docs & Presentation (`20%`)** | **Demo 5 phút kể một câu chuyện** (`0:00–0:30` vấn đề+số, `0:30–3:00` luồng thật + ≥1 ngoại lệ, `3:00–4:00` KPI & user test, `4:00–5:00` kiến trúc); **User Test `5–10` người** có số liệu đo bấm giờ; `README` clean checkout người ngoài chạy được; đồng bộ B2L. | Nhấn mạnh khác biệt thực tế (`Slide 05/11`: Front Office AI hiệu quả `<5%` nếu demo đẹp nhưng rỗng quy trình); chứng minh bằng cơ chế kiểm soát rủi ro thật của ngân hàng (`Maker!=Checker`, `SLA lock`, `do not borrow`, không tự vẽ số). | Kể câu chuyện demo qua 4 ca `SME0009`, `SME1091`, `SME0007`, `SME1338` kèm ca ngoại lệ `HTTP 409/403` + ca chặn `Prompt Injection / Cross-SME`; gắn kết quả User Test `5–10` người và phép tính ROI/CASA cho VPBank; dọn sạch BRD (`O-09`, xóa trang 3 trắng) & test `.zip` sạch. |

### 1.2. 8 Nguyên tắc Vàng Rút ra cho CashCompass

1. **Banking AI ≠ Chatbot đa năng:** Mọi con số tài chính phải đi qua lõi tất định / ML local trong vùng kiểm soát (`src/core/`, `src/ml/`), **tuyệt đối không để LLM tự tính hoặc tự bịa số**.
2. **Quyền lực pháp lý thuộc về Con người (Phase 1 = Read & Suggest):** `Cán bộ tín dụng quyết định — AI soạn — Người ký`. Hệ thống chỉ đọc & gợi ý, khóa cứng mọi hành vi tự duyệt vay hay hứa hẹn lãi suất.
3. **Trung thực với System of Record (`SoR`):** *"Thiếu dữ liệu thì nói thiếu. Không tự vẽ ra số cho đẹp."* Mọi lỗ hổng chứng từ (thiếu BCTC ở HKD, thiếu `C2`, thiếu hồ sơ) phải hiển thị minh bạch thay vì suy đoán.
4. **Cô lập tuyệt đối giữa các SME (Red Line #4 + IDOR):** Không được dùng `sme_id` trên URL để đọc trộm hồ sơ người khác, và không được mang tên/mã `SME` khác vào ngữ cảnh chat của một `SME`.
5. **Không quy kết gian lận đơn lẻ (Red Line #3):** Bất thường từ `Isolation Forest` (`rut_von_chu`, `R-19b`) chỉ là tín hiệu hỗ trợ RM xác minh bổ sung, không phải kết luận gian lận.
6. **Ghi log mọi trao đổi AI & Câu chưa trả lời (Audit + Knowledge Distillation):** Không chỉ log từ chối injection, mà **mọi phản hồi tư vấn AI** tới khách hàng/RM và **mọi câu AI thiếu dữ liệu/vượt thẩm quyền** đều phải vào chuỗi audit SHA-256 để Risk/InfoSec kiểm toán và team nghiệp vụ bổ sung Knowledge Base.
7. **NFR có ngưỡng đo & chống sự cố thực chiến:** Mọi endpoint cần có `X-Request-ID`, đo thời gian xử lý (`X-Process-Time-Ms`), giới hạn tần suất (`Rate Limit 429`), và chống bấm đúp/gửi trùng (`Idempotency-Key`) ở các thao tác làm thay đổi trạng thái phê duyệt/consent.
8. **Giá trị kinh doanh bằng ngôn ngữ của VPBank:** Chuyển đổi tiền mặt HKD sang dòng tiền POS/QR VPBank → tăng **CASA**, mở rộng tín dụng an toàn, bán chéo và tiết kiệm giờ rà soát của RM.

---

## Phần 2 — Gap Audit Dự án CashCompass Hiện tại (`2026-12-16`)

Đối chiếu trực tiếp trên các file đang có tại workspace (`backend/`, `src/`, `tests/`, `scripts/`, `docs/`):

### 2.1. Điểm mạnh đã đạt / Vượt chuẩn hai buổi Webinar
- **Kiến trúc 11 API Contract (`D-11`) rõ ràng:** [backend/main.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/main.py) và [backend/schemas.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/schemas.py) tách biệt rành mạch `Layer A` (`GapMetrics`, `DecisionPackage`, `CFaR`), `Layer B` (`MLSignals`, `LegalCitation`), và `Layer C` (`GovernanceState`, `GuardrailReport`, `AuditLogResponse`).
- **Hàng rào Pre-Approval & Maker–Checker (`Layer C B2–B5`):** [backend/state.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/state.py) đã triển khai Consent tách rời (`customer_data`, `cic_app_c1`, `cic_legal_c2`), `Maker != Checker` (`HTTP 403`), Pre-Decision Blocking Lock (`HTTP 409` khi lệch fingerprint hoặc vi phạm SLA `SME1338`), Right-to-Withdraw + Superseded Re-Masking, và chuỗi audit **SHA-256 hash-chained** có hàm `verify_chain()`.
- **Hybrid LLM Gateway với PII-First Masking:** [llm_gateway.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/src/agent/llm_gateway.py) mask PII (`SYN`, số tài khoản `880...`, email, SĐT) trước khi gọi `gemini-4-hydrogen` (`store=False`) → fallback `gpt-4o-mini` → `Deterministic Safety Net` (`12/12 pytest` pass khi kiểm tra).
- **Lõi quy tắc đã kiểm chứng dữ liệu đề bài:** `scripts/verify_practice_set.py` đạt `50/50 & 684/684` theo [PROGRESS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PROGRESS.md), khớp đúng định vị **dòng tiền ngân hàng làm evidence** và **chặn vay lỗ cấu trúc (`R-19`, `SME0007`)**.
- **Đã tích hợp Spec AI Flow ↔ Business Flow:** Các file [01_AI_FLOW_SPEC.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/ai_flow/01_AI_FLOW_SPEC.md) và [04_BUSINESS_FLOW_ALIGNMENT.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/ai_flow/04_BUSINESS_FLOW_ALIGNMENT.md) đã bắt đúng nhịp nguyên tắc không để ML/LLM vượt mặt lõi Python tất định.

### 2.2. Khoảng trống (Gaps) & Rủi ro Cần Khắc phục

| Mã Gap | Nhóm | Hiện trạng quan sát trong Code / Docs | Rủi ro so với 2 Webinar | Mức độ |
|---|---|---|---|---|
| **G-01** | **Security / Red Line #4 (IDOR & Cross-SME)** | `GET /analyze`, `GET /report`, `POST /chat`, `POST /consent` trong [backend/main.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/main.py) chưa kiểm tra danh tính `X-Actor-SME-ID` khi `role=sme`; `POST /chat` chưa quét trường hợp user hỏi hoặc nhắc tới mã `SME` khác (`SME0009` trong phiên `SME0007`). | Vi phạm trực tiếp **Red Line #4** (VPBank) và lỗi **IDOR** (NFR #1 Wealify). | **P0** *(Sửa ngay)* |
| **G-02** | **Pricing Firewall (`break_even_rate_pct`)** | Sau khi `SME0009` được Checker duyệt (`advice_visible=True`), `GET /analyze?role=sme` và `GET /report?role=sme` trả nguyên `spec["decision"]`, làm lộ `vpbank_alternative.break_even_rate_pct = 9.77` cho khách hàng SME *(trái nguyên tắc nội bộ RAROC ở mục 4 tài liệu [04_BUSINESS_FLOW_ALIGNMENT.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/ai_flow/04_BUSINESS_FLOW_ALIGNMENT.md))*. | Khách hàng SME thấy lãi suất hòa vốn nội bộ `9.77%` của VPBank (rủi ro thương lượng & khiếu nại — Slide 05/11 VPBank). | **P0** *(Sửa ngay)* |
| **G-03** | **SoR Honesty, Red Line #3 & Audit AI Chat** | (a) `AnalyzeResponse` chưa có trường tường minh `missing_data_notices` báo rõ chứng từ/BCTC/C2 còn thiếu.<br>(b) `AnomalySignal` chưa gắn disclaimer *không kết luận gian lận từ 1 dấu hiệu*.<br>(c) `POST /chat` chưa chặn/log các câu đòi bịa số khi thiếu BCTC hoặc đòi AI cam kết chắc chắn lãi suất, và chưa ghi audit log `AI_CHAT_ANSWERED` cho các lượt chat hợp lệ (`Slide 06` yếu tố #6). | Dễ bị hỏi vặn *"AI có tự vẽ số khi HKD thiếu sổ sách không?"* và *"Sao không thấy log toàn bộ câu trả lời AI tới KH?"* | **P0** *(Sửa ngay)* |
| **G-04** | **NFR Observability, Rate Limit & Idempotency** | Chưa có HTTP middleware gắn `X-Request-ID`, `X-Process-Time-Ms`; chưa có cơ chế `Rate Limit (HTTP 429)`; các endpoint mutating (`/consent`, `/review/submit`, `/review/decide`) chưa hỗ trợ `Idempotency-Key` chống bấm đúp (dễ tạo `revision` thừa hoặc kẹt `409`). | Thiếu 3/6 nhóm NFR của Webinar #3 (**Performance SLA**, **Quota/Rate Limit**, **Reliability/Idempotency**, **Observability**). | **P0** *(Sửa ngay)* |
| **G-05** | **Chuyển từ Contract Mock sang Core + Agents + ML thật** | Thư mục `src/core/` và `src/ml/` mới chỉ có `__init__.py`; chưa có `knowledge/legal_corpus.json`; `backend/main.py` còn chạy `contract_mode="contract_mock"` (`POST /chat` chưa gọi `LLMGateway` thật + 2 Agent riêng biệt). | Nếu giữ mock tới ngày nộp sẽ yếu điểm **MVP Development (25%)** khi giám khảo đọc code/test Agent + ML. | **P0** *(Roadmap Ngày 2–4: `17–19/12`)* |
| **G-06** | **BA / Business Case ROI-CASA & Sync Tài liệu (`O-09`)** | Chưa có tính toán **ROI ngân hàng** (giờ RM tiết kiệm × volume + **CASA / bán chéo POS-QR** từ HKD theo Q6/Q8/Q10 VPBank); `O-09` (tên model `gemini-3.5-flash` vs `gemini-4-hydrogen` + hash FastAPI) chưa đồng bộ vào BRD v2.4; còn trang 3 trắng trong `VINfinity_BRD_v2.4.docx`. | Mất điểm **BA (30%)** và dính lỗi **nhất quán tài liệu — code** trong 6 lỗi thường gặp Vòng 1 (Webinar #3). | **P1** *(17–21/12)* |
| **G-07** | **User Testing (`5–10` người), Demo 5 phút & Clean Checkout** | Chưa có biên bản User Test đo bấm giờ + test ca khó; chưa chốt kịch bản Video Demo 5 phút kể chuyện kèm ngoại lệ; chưa test chạy sạch từ clean checkout & nộp artifacts lên B2L. | Yếu bằng chứng **MVP Validation** (`20%` Docs & Presentation + phần giá trị Demo). | **P1–P2** *(20–23/12)* |

---

## Phần 3 — Phương án Đề xuất Thực thi (`16/12 – 23/12/2026`)

Chia thành **3 Gói hành động rõ ràng** để thực thi không gián đoạn tiến độ `D-11`:

### Gói A — Hành động Kỹ thuật & Code

#### 1. `Gói A-Immediate` — Gia cố ngay trên Backend API & Guardrails (`P0`, thực thi ngay)
Mục tiêu: Khóa dứt điểm 4 lỗ hổng **G-01 đến G-04** từ 2 buổi Webinar ngay trên lớp API Contract hiện tại mà **không phá vỡ** cấu trúc Frontend đang bám:
- **P0-A1 (Red Line #4 — IDOR & Cross-SME Tenant Isolation):**
  - Thêm header tùy chọn `X-Actor-SME-ID` trên `GET /analyze`, `GET /report`, `POST /chat`, `POST /consent`: khi `role=sme` (hoặc truy cập với danh nghĩa SME) mà `X-Actor-SME-ID != sme_id` → chặn cứng **`HTTP 403`** + ghi vết `IDOR_CROSS_TENANT_BLOCKED` vào chuỗi SHA-256.
  - Quét `scan_cross_sme_leakage()` trong `POST /chat`: phát hiện mã `SME\d{4}` khác với `sme_id` hiện tại trong câu hỏi hoặc lịch sử chat → từ chối với `cross_tenant_blocked=True` + ghi audit `AI_CHAT_REFUSED_CROSS_TENANT`.
- **P0-A2 (RAROC Internal Pricing Firewall — Bảo vệ `break_even_rate_pct`):**
  - Thêm `mask_sme_decision()` trong [backend/state.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/state.py): mọi response trả cho `role=sme` (kể cả sau khi Checker đã approve trên `/analyze` và `/report`) tự động đặt `break_even_rate_pct = None`, giữ nguyên `9.77%` cho nội bộ `role=rm` / `credit_checker`.
- **P0-A3 (SoR Honesty, Red Line #3 & Audit + Distillation Logging):**
  - Thêm `non_accusatory_disclaimer_vi` mặc định trong `AnomalySignal` (Red Line #3: bất thường chỉ hỗ trợ RM xác minh, không kết luận gian lận).
  - Thêm `missing_data_notices` vào `AnalyzeResponse` nêu rõ khoản thiếu trên SoR (thiếu hồ sơ `missing_docs_count`, HKD không có BCTC dùng evidence dòng tiền/HĐĐT, thiếu `cic_legal_c2`, vi phạm SLA `SME1338`).
  - Trong `POST /chat`: bổ sung `detect_missing_data_or_rate_guarantee_query()` chặn câu hỏi đòi bịa số BCTC/số dư ngân hàng khác hoặc cam kết chắc chắn lãi suất → trả lời nguyên tắc SoR trung thực (`missing_data_disclosed=True`, `unanswered_logged=True`) và ghi audit `AI_QUERY_UNANSWERED_LOGGED` (vòng **Knowledge Distillation**). Đồng thời ghi `AI_CHAT_ANSWERED` vào chuỗi SHA-256 cho mọi lượt trả lời hợp lệ.
- **P0-A4 (NFR Middleware — Observability, Rate Limit & Idempotency):**
  - Middleware gắn `X-Request-ID` và `X-Process-Time-Ms` trên mọi response; giới hạn tần suất qua `RATE_LIMIT_PER_MIN` (mặc định `120` req/phút, vượt trả **`HTTP 429`**).
  - Hỗ trợ header tùy chọn `Idempotency-Key` trên `POST /consent`, `POST /review/submit`, `POST /review/decide`: gửi trùng payload trả lại kết quả cũ (không tăng `revision`, không ghi trùng audit); dùng lại key với payload khác trả **`HTTP 409`**.
- **P0-A5 (Kiểm thử Hồi quy Tự động):** Thêm `4` test cases mới vào [test_api_contract.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/tests/test_api_contract.py) bao phủ toàn bộ 4 hạng mục trên.

#### 2. `Gói A-Roadmap` — Nối Lõi Thực, Multi-Agent & Local ML (`17–19/12`, bám `D-11`)
- **Ngày 2 (`17/12`) — `src/core/`:** Tách toàn bộ logic `verify_practice_set.py` (`50/50 & 684/684`), `R-01..R-25`, `R-19b`, `R-18` SciPy MILP, Monte Carlo CFaR, VPBank Alt & TT 39 checklist thành module Python thuần và nối vào `backend/main.py` (`contract_mode="hybrid_live"`).
- **Ngày 3 (`18/12`) — `knowledge/legal_corpus.json` & 2 Agents (`src/agent/`):** Xây kho tri thức pháp lý + quy chế VPBank có hiệu lực theo ngày; tách rõ **Legal & Policy Critic Agent** (kiểm tra luật, `verify_numbers()`, khóa pre-approval & Red Lines) và **Financial Advisory Agent** (8 read-only tools + Dual-Persona + What-If/Call-Note) gọi qua `LLMGateway`; bổ sung xuất log các ca `AI_QUERY_UNANSWERED_LOGGED` để làm nguồn distillation.
- **Ngày 4 (`19/12`) — 3 Local ML Models (`src/ml/*.joblib`):** Huấn luyện & lưu `< 3 MB`: (1) Seasonal Forecaster (`ml_seasonal_overlay_vnd`), (2) LightGBM Alt Credit Risk + SHAP (**cấm tuyệt đối** cột CIC/BCTC), (3) Isolation Forest (`is_anomaly` + `R-19b`), gắn vào `GET /analyze` với thời gian suy luận `< 50 ms`.
- **Chạy test quy mô VPBank (Q4 Webinar #4):** Bên cạnh batch `1.350` hồ sơ (`21/12`), bổ sung bộ synthetic evaluation matrix cho Agent (`≥ 100–300` câu hỏi/tình huống biến thể kèm injection, cross-tenant, missing data, numeric check) làm bằng chứng *AI Testing + Human Verification* rút gọn quy mô hackathon.

---

### Gói B — Gia cố Tài liệu, Deliverables (#1–#11), User Test & Demo (`17–23/12`)

1. **Gia cố Business Analysis (`30%` điểm) trong BRD v2.4 & Business Case Excel (`#6`):**
   - Bổ sung khối **VPBank Commercial & CASA Value Lens** (Q6, Q8, Q10 Webinar #4): định lượng nguồn thu **CASA + dòng tiền POS/Merchant QR + bán chéo** khi cung cấp CashCompass miễn phí cho SME/HKD, cùng phép tính thời gian RM rà soát As-is vs To-be có **baseline + target + kỳ đo + guardrail + giới hạn dữ liệu `1.350` hồ sơ giả lập**.
   - Bổ sung đủ **6 nhóm NFR có ngưỡng đo** (gắn thẳng số đo thực tế từ `Gói A-Immediate`: `X-Process-Time-Ms` `< 2s`, `Rate Limit`, `Idempotency`, `IDOR 403`, `B5 Prompt Injection`, `SHA-256 Audit`).
   - Rà & đồng bộ **`O-09`**: đổi tham chiếu `Flask e872f77` sang `FastAPI + React (D-11)`, chuẩn hóa tên model `gemini-4-hydrogen` (`store=False`) + `gpt-4o-mini`, cập nhật §10.1 sang *Local ML Intelligence Layer (`<3 MB`, 0 đồng)*, và **xóa trang 3 trắng** trong `VINfinity_BRD_v2.4.docx`.
   - Khai thác thêm trích dẫn công khai NHNN / luật gốc (Luật 32/2024, TT 39/2016 sửa đổi bởi TT 29/2026, TT 31/2024, Luật PDPL 91/2025, TT 50/2024, TT 09/2020, NĐ 85/2016) và có thể bổ sung 3–5 điểm nghẽn thực tế từ đánh giá công khai app ngân hàng SME để làm dày phần As-is.
2. **Tổ chức User Testing (`5–10` người — `19–20/12`):**
   - Thiết kế 4 kịch bản đóng vai SME & RM/Checker (chạy trên 4 ca chuẩn `SME0009`, `SME1091`, `SME0007`, `SME1338`), bấm giờ hoàn thành, đếm số bước/số lần hỏi lại, cố tình test bấm đúp nút duyệt (`Idempotency-Key`), vi phạm SLA `SME1338` (`HTTP 409`), và rút consent (`Monotonic Re-Masking`).
   - Tổng hợp thành số liệu rõ ràng đưa vào Slide `#7`/`#8` và Video Demo (VD: *"X/8 người hoàn thành rà soát 1 hồ sơ HKD trong dưới Y phút, 0 lỗi rò rỉ pre-approval"*).
3. **Kịch bản Video Demo 5 phút chuẩn "Kể câu chuyện" (`#11` — quay `22/12`):**
   - `0:00–0:30`: Nỗi đau HKD thiếu vốn nhập hàng + RM gom dữ liệu chậm nhiều hệ thống (`"Know the gap early. Fund it right, or don't borrow."`).
   - `0:30–3:00`: Chạy luồng thật qua 4 ca đại diện (`SME0009` + VPBank Alt & giấu `9.77%` phía SME; `SME1091` What-If + Call-Note PII masking; `SME0007` `DO_NOT_BORROW_STRUCTURAL`) kèm **≥ 2 ca ngoại lệ trực tiếp**: (1) `SME1338` bật khóa `HTTP 409 SLA Breach` & `Maker != Checker` `403`; (2) Chat test **Prompt Injection / Cross-SME Red Line #4 / Missing Data SoR** bị chặn và ghi vào **SHA-256 Audit Trail**.
   - `3:00–4:00`: Bằng chứng kiểm chứng (`50/50 & 684/684`, batch `1.350`, bộ test API/AI, kết quả User Test `5–10` người, tác động CASA & giờ RM).
   - `4:00–5:00`: Sơ đồ kiến trúc 3 tầng + Layer C, lộ trình Phase 1 (Read & Suggest) → Phase 2 (Write có duyệt & rollback khi nối Core T24/Way4 VPBank), phụ thuộc pilot.
4. **Đóng gói & Vận hành B2L (`buildtolaunch.org/hack4biz`):**
   - Cập nhật Task Board, Weekly Goal & Retro, Dumper và liên kết GitHub Private theo hướng dẫn Webinar #3; test **clean checkout** theo `README.md`, xóa `deliverables/02_BRD/archive/`, quét bí mật (`.env`/API key) và tạo file `.zip` nộp trước hạn `23:59 23/12/2026`.

---

### Gói C — Đề xuất Cập nhật vào File Quản trị theo Lệnh *(Chưa thực thi — Chờ User Xác nhận)*

Nếu bạn đồng ý cập nhật các tài liệu quản trị (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`), đề xuất bổ sung gọn các mục sau:
1. **Đề xuất thêm vào [DECISIONS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/DECISIONS.md):**
   - **`D-12` (Banking AI Red Lines & NFR Guardrails từ Webinar #3 & #4):** Chốt chuẩn Phase 1 Read-Suggest, IDOR `X-Actor-SME-ID`, ẩn `break_even_rate_pct` với `role=sme`, SoR missing-data disclosure + audit toàn bộ chat/unanswered queries (`Knowledge Distillation`), `X-Request-ID`, Rate Limit `HTTP 429`, và `Idempotency-Key` trên mutating APIs.
2. **Đề xuất bổ sung vào [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md):**
   - Cập nhật Ngày 1 (`16/12`): ghi nhận hoàn tất gia cố `Gói A-Immediate` (`IDOR + Red Line #3/#4 + Pricing Firewall + Observability/Idempotency/Rate-Limit`) trên `backend/`.
   - Cập nhật Ngày 3 (`18/12`): thêm mục xuất log `AI_QUERY_UNANSWERED_LOGGED` (Knowledge Distillation) + test matrix AI tự động nhiều ca biến thể.
   - Cập nhật Ngày 5–6 (`20–21/12`): bổ sung hạng mục **User Test `5–10` người** (bấm giờ + ca khó) và cập nhật bảng **CASA / ROI VPBank + 6 NFR có ngưỡng đo** vào Business Case `#6` & BRD `#2` (cùng khóa `O-09`).
3. **Đề xuất cập nhật vào [PROGRESS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PROGRESS.md):**
   - Ghi nhận đã hoàn thành nghiên cứu 2 bản ghi Webinar Vòng 2 (`WEBINAR_ROUND2_1_STUDY_GUIDE.md`, `WEBINAR_ROUND2_2_STUDY_GUIDE.md`, `WEBINAR_SYNTHESIS_AND_PROPOSAL.md`) và cập nhật kết quả test `backend/` mới nhất sau khi chạy `pytest`.
