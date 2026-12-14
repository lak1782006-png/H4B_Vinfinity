> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# NHẬT KÝ QUYẾT ĐỊNH (DECISION LOG) — CASHCOMPASS (TEAM VINFINITY)

---

## 1. Các Quyết định Đã Khóa

| Mã | Ngày | Chủ đề | Quyết định đã chốt | Lý do cốt lõi | Phương án đã loại bỏ |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **D-01** | `2026-12-09` | Phạm vi Đề tài | Thi **Topic 1: AI Working Capital Financing Agent** (VPBank strategic partner) trong Hack4Biz 2026 Round 2. | Xác nhận từ bảng đăng ký chính thức (STT 7, ô C12 `VINfinity`) và email đề bài từ BTC. | Topic 2 (Merchant Revenue Assurance Agent). |
| **D-02** | `2026-12-09` | Quản trị Ngữ cảnh | Sử dụng `docs/` (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`) theo cơ chế Command-Gated Updates. | Tránh loãng ngữ cảnh qua nhiều phiên chat dài từ 09/12 đến 23/12 và giữ đồng bộ cho Vòng 3 Hackathon. | Ghi chú rời rạc trong nhiều file tạm. |
| **D-03** | `2026-12-09` | Kiến trúc AI/MVP *(Cập nhật bổ sung bởi D-09)* | **Hybrid Neuro-Symbolic**: Deterministic Policy/Cashflow Engine + Grounded Tool-Calling LLM + Web UI + Audit Chain. *(Cập nhật 14/12 theo BRD v2.4: không làm ML re-forecasting doanh thu ở MVP Vòng 2)*. | Đề bài chấm nặng tính đúng đắn Phụ lục A, truy vết từng con số, bảo vệ người dùng (Mục 6.4) và AI thực chất. | Pure LLM end-to-end hoặc train ML nặng gây tốn thời gian mà không tăng điểm. |
| **D-04** | `2026-12-09` | Tech Stack *(Đang đối soát thêm tại O-07)* | **Python 3.12 (`uv`) + FastAPI + SQLite** cho Backend; **React + Vite + Tailwind** cho Frontend trên workspace hiện tại. | Tách biệt rõ API Backend với thư mục `frontend/` cho team cộng tác qua PR; FastAPI tự sinh OpenAPI cho Deliverable #7. | Streamlit thuần. *(Lưu ý: cần chốt với team nếu có nhánh Flask `e872f77` song song tại `O-07`)*. |
| **D-05** | `2026-12-09` | Quản lý Git & Bảo mật | `.gitignore` loại trừ dataset gốc (>100MB), `references/` (PDF BTC), `.env`, `.venv/`, `logs/`, `deliverables/*.zip`. Lưu ý kiểu `TEXT` trong SQLite luôn `CAST` khi query. | Tránh rò rỉ tài liệu nội bộ/secret, tránh lỗi giới hạn kích thước GitHub và lỗi so sánh chuỗi số âm trong SQLite. | Commit cả thư mục dataset 73.7MB vào Git. |
| **D-06** | `2026-12-09` | Chuẩn đối soát Phụ lục A | Mọi thay đổi ở `src/core/` bắt buộc vượt qua `verify_practice_set.py` (**50/50 cashflow** & **684/684 eligibility**, bao gồm nhận diện `kho_nong_san` cho sản phẩm nông nghiệp). | Đảm bảo không làm sai lệch 10 điều kiện ràng buộc của đề bài khi phát triển thêm tính năng. | Chỉ test thủ công bằng mắt trên vài hồ sơ. |
| **D-07** | `2026-12-14` | GitHub Private & Phân quyền | Dùng **GitHub Private Repo**; Main Dev (`lak1782006@gmail.com`) giữ toàn quyền Backend/Core/Docs, 3 thành viên còn lại (`xuanquang150706@gmail.com`, `minhquangnguyen20106@gmail.com`, `ngocquanlyk20@gmail.com` — đã phát hiện sửa typo thiếu `n`) **chỉ sửa trong `frontend/`** qua PR có check `Frontend Scope Guard`. | Bảo mật sản phẩm trong lúc thi, không cho sửa nhầm logic lõi, và hoạt động miễn phí trên GitHub Free Private Repo. | Repo Public ngay từ đầu hoặc cho phép push thẳng lên `main`. |
| **D-08** | `2026-12-14` | LLM Gateway & Fallback | **Gemini (`gemini-4-hydrogen`, `store=False`)** làm tầng chính → **OpenAI (`gpt-4o-mini`)** dự phòng → **Deterministic Safety Net**, kèm `mask_pii()` trước khi gọi API (`src/agent/llm_gateway.py`). | Đảm bảo ổn định khi demo (tránh rate-limit/timeout của một nhà cung cấp), tuân thủ không lưu dữ liệu (`store=False`) và che PII theo Mục 6.4. | Phụ thuộc đơn lẻ 1 nhà cung cấp LLM hoặc dùng SDK `google-generativeai` cũ. |
| **D-09** | `2026-12-14` | Thương hiệu, Case #4 & Khung BRD v2.4 | Áp dụng tên sản phẩm **CashCompass**, **Theme Kit v1.0**, **Demo Case #4 = `SME1338`** (Hộ kinh doanh An Đạt, nhu cầu khẩn 2 ngày `368 triệu VND`), và hệ thống quy tắc `BR-01..BR-23` / `R-01..R-25` (gồm `R-19b` persistent-gap HKD) từ BRD v2.4. | Đồng nhất toàn bộ 10 deliverables theo bộ tài liệu đã duyệt của đội và khai thác góc nhìn HKD + TT 29/2026 + Luật 32/2024 rất sắc nét. | Chọn `SME1318`/`SME1305` hoặc thiết kế giao diện rời rạc không theo Theme Kit. |

---

## 2. Các Quyết định Đang Mở (Open Decisions)

| Mã | Chủ đề cần chốt | Các lựa chọn đang cân nhắc | Hạn chốt dự kiến |
| :---: | :--- | :--- | :---: |
| **O-05** | Kích hoạt Kiro AWS License & Kiro CLI | Email `lak1782006@gmail.com` đã có trên Sheet BTC nhưng chưa nhận được mail cấp license sau 7 ngày (`07/12–14/12`). Cần hỏi Quang (`xuanquang150706@gmail.com`) và nhắn Buddy Quỳnh Chi để xác nhận. | `2026-12-15` |
| **O-06** | Theo dõi Group Facebook kín thí sinh | Đăng nhập Facebook cá nhân vào `groups/1407267721488187` để kiểm tra bài ghim, **Clarifications Log (Q&A chính thức)** và link Google Form nộp bài Vòng 2. | `2026-12-15` |
| **O-07** | Đồng bộ Baseline Codebase (`e872f77` vs `6d776d5`) | BRD v2.4 đang tham chiếu `commit e872f77` (Flask + Vanilla JS + `34/34 pytest`), trong khi workspace hiện tại là `FastAPI + React/Vite` (`6d776d5`). Cần họp team chốt: dùng FastAPI+React (cập nhật lại BRD) hay hợp nhất từ repo `e872f77` thật (nếu đã tồn tại). | `2026-12-15` |
| **O-08** | Phạm vi triển khai B2–B5 trong MVP Vòng 2 | Kéo luôn các cơ chế B2–B5 (`R-19b` persistent-gap gate, Monotonic Re-Masking, HTTP 409 Lock, Scenario-Pinned What-If, Multi-Turn Injection + Quarantine) vào MVP Vòng 2 thay vì để ở `[v2.4 Spec — Round 3]`. | `2026-12-15` |
| **O-09** | Đồng bộ tên Model & Chi phí LLM trong BRD §9.5 | BRD §9.5 đang ghi `gemini-3.5-flash` ($1.50/$9.00), còn `llm_gateway.py` dùng `gemini-4-hydrogen` + fallback `gpt-4o-mini`. Cần thống nhất giá & tên model giữa Code, BRD §9.5, Business Case `.xlsx` và Deliverable #8. | `2026-12-17` |
