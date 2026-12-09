> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# NHẬT KÝ QUYẾT ĐỊNH (DECISION LOG) — HACK4BIZ 2026 (TEAM VINFINITY)

---

## 1. Các Quyết định Đã Khóa

| Mã | Ngày | Chủ đề | Quyết định đã chốt | Lý do cốt lõi | Phương án đã loại bỏ |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **D-01** | `2026-12-09` | Phạm vi Đề tài | Thi **Topic 1: AI Working Capital Financing Agent** (VPBank strategic partner) trong Hack4Biz 2026 Round 2. | Xác nhận từ bảng đăng ký chính thức (STT 7, ô C12 `VINfinity`) và email đề bài từ BTC. | Topic 2 (Merchant Revenue Assurance Agent). |
| **D-02** | `2026-12-09` | Quản trị Ngữ cảnh | Sử dụng `docs/` (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`) theo cơ chế Command-Gated Updates. | Tránh loãng ngữ cảnh qua nhiều phiên chat dài từ 09/12 đến 23/12 và giữ đồng bộ cho Vòng 3 Hackathon. | Ghi chú rời rạc trong nhiều file tạm. |
| **D-03** | `2026-12-09` | Kiến trúc AI/MVP | **Hybrid Neuro-Symbolic 4 tầng**: Deterministic Policy/Cashflow Engine + ML/Monte-Carlo/Optimizer + Grounded Tool-Calling LLM + Web UI. | Đề bài chấm nặng tính đúng đắn Phụ lục A, truy vết từng con số (`trace_id`), bảo vệ người dùng (Mục 6.4) và AI thực chất (không chỉ rephrase tĩnh). | Pure LLM end-to-end (dễ ảo giác số liệu tài chính và sai điều kiện tín dụng). |
| **D-04** | `2026-12-09` | Tech Stack | **Python 3.12 (`uv`) + FastAPI + SQLite + LightGBM/SciPy** cho Backend/ML; **React + Vite + Tailwind** cho Frontend. | Tận dụng thế mạnh hệ sinh thái Python/ML có sẵn trên máy (RTX 3050 6GB), FastAPI tự xuất OpenAPI cho Deliverable #7, dễ mở rộng ở Hackathon 32h. | Streamlit thuần (hạn chế tùy biến UX/Human Approval flow) hoặc stack thuần JS (yếu về phân tích bảng & tối ưu hóa). |
| **D-05** | `2026-12-09` | Quản lý Git & Bảo mật | `.gitignore` loại trừ dataset gốc (>100MB), `references/` (PDF BTC), `.env`, `.venv/`, `logs/`. Lưu ý kiểu `TEXT` trong SQLite luôn `CAST` khi query. | GitHub giới hạn file >100MB, tránh rò rỉ tài liệu nội bộ/secret, tránh lỗi so sánh chuỗi âm trong SQLite (`MIN(so_du_cuoi_vnd)`). | Commit cả thư mục dataset 73.7MB vào Git. |
| **D-06** | `2026-12-09` | Chuẩn đối soát Phụ lục A | Mọi thay đổi ở `src/core/` bắt buộc vượt qua `verify_practice_set.py` (**50/50 cashflow** & **684/684 eligibility**, bao gồm nhận diện `kho_nong_san` cho sản phẩm nông nghiệp). | Đảm bảo không bao giờ làm hỏng 10 điều kiện ràng buộc của đề bài khi phát triển thêm tính năng. | Chỉ test thủ công bằng mắt trên vài hồ sơ. |

---

## 2. Các Quyết định Đang Mở (Open Decisions)

| Mã | Chủ đề cần chốt | Các lựa chọn đang cân nhắc | Hạn chốt dự kiến |
| :---: | :--- | :--- | :---: |
| **O-01** | Kết nối GitHub Repository | Tạo repo mới dưới tài khoản cá nhân (`lak1782006-png`) hoặc GitHub Organization của team VINfinity; chọn Public hay Private (nếu Private cần lưu ý cách BTC truy cập khi chấm Vòng 2). | `2026-12-10` |
| **O-02** | Chọn Hồ sơ Demo #4 (`Team-selected`) | Ưu tiên **Hộ kinh doanh (VPBank scope)** sử dụng dữ liệu thay thế (sao kê + HĐĐT) vì không có BCTC — đề xuất **`SME1318`** (Hộ kinh doanh Hòa Đông, Dược phẩm, thiếu 2 giấy tờ, cần 1,659 tỷ), **`SME1305`** (Xây dựng MEP, có công nợ quá hạn 37tr), hoặc **`SME1317`** (FMCG); hoặc chọn một hồ sơ SME có xung đột số liệu/hợp đồng. | `2026-12-10` |
| **O-03** | LLM Provider cho Tầng Agent | Gemini API (khuyên dùng qua `GEMINI_API_KEY` cho tốc độ/JSON structured output), OpenAI API, hoặc AWS Bedrock/Kiro nếu được cấp credit, kèm fallback nội bộ deterministic. | `2026-12-11` |
| **O-04** | Phân khúc trọng tâm trong BRD | Tập trung vào **SME Thương mại/Sản xuất + Hộ kinh doanh (kênh VPBank)** hay phục vụ rộng toàn bộ hồ sơ SME với 2 chế độ (SME có BCTC vs Hộ kinh doanh dùng dữ liệu thay thế). | `2026-12-11` |
| **O-05** | Kích hoạt Kiro AWS License & Kiro CLI | Email `lak1782006@gmail.com` đã có trên Google Sheet BTC nhưng chưa có email cấp license gửi về; cần xác nhận vị trí file cài Kiro CLI đã tải về trên máy và liên hệ BTC nếu sau `10/12` vẫn chưa nhận được mail. | `2026-12-10` |
| **O-06** | Theo dõi Group Facebook kín thí sinh | Cần đăng nhập Facebook cá nhân đã duyệt vào `groups/1407267721488187` để kiểm tra bài ghim, **Clarifications Log (Q&A chính thức)** và link Google Form nộp bài Vòng 2. | `2026-12-10` |
