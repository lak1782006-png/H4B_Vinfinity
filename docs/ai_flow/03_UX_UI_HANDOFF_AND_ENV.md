# 03 — Môi trường & Khung Làm việc với bên UX/UI (`frontend/`)

---

## 1. Những gì ĐÃ Dựng Sẵn để Mở Khóa Team UX/UI Ngay Trưa Nay

| Thành phần | Vị trí | Tác dụng thực tế |
| :--- | :--- | :--- |
| **Backend API Contract (11 endpoints)** | [backend/main.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/main.py) | Chạy sẵn 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`) **không cần file SQLite**, có Swagger `/docs` & CORS cho port `5173`/`3000`. |
| **Khung React + Vite + TypeScript** | [frontend/package.json](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/frontend/package.json) | Đã cấu hình sẵn React 18, Vite 6, TypeScript, script `dev` / `build` / `typecheck`. |
| **Bộ màu Theme Kit v1.0 (Light/Dark)** | [theme.css](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/frontend/src/styles/theme.css) | Khai báo đủ CSS variables chuẩn (`#063729` Deep Forest, `#009B4D` Emerald, `#C8102E` Crimson, `#C99A2E` Gold) + `[data-theme="dark"]`. |
| **Client TypeScript gọi đủ 11 API** | [cashcompassApi.ts](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/frontend/src/api/cashcompassApi.ts) | Định nghĩa sẵn toàn bộ kiểu dữ liệu khớp 100% `backend/schemas.py` — UX/UI chỉ cần import hàm ra gọi. |
| **Trang khung nối Backend sống** | [App.tsx](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/frontend/src/App.tsx) | Kết nối `/api/v1/health` và `/api/v1/cases`, có sẵn bộ chuyển Role (`rm`/`sme`/`credit_checker`) và Dark/Light mode. |
| **Cơ chế bảo vệ GitHub** | [CONTRIBUTING.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/CONTRIBUTING.md) | `Frontend Scope Guard` chỉ cho PR của team sửa trong `frontend/`, không chạm nhầm `backend/` hay `src/`. |

---

## 2. Cách Chạy Song Song 2 Terminal (Dành cho Dev UX/UI)

**Terminal 1 — Chạy Backend API (tại gốc repo):**
```powershell
uv sync
uv run uvicorn backend.main:app --reload --port 8000
```
→ Xem toàn bộ schema & test API tại: `http://localhost:8000/docs`

**Terminal 2 — Chạy Frontend React/Vite:**
```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```
→ Mở giao diện tại: `http://localhost:5173`

---

## 3. Bản đồ Màn hình UX/UI ↔ Endpoint Backend

| Bước trên UI | Thành phần giao diện cần hiển thị | Endpoint gọi (`cashcompassApi.ts`) |
| :--- | :--- | :--- |
| **Chọn hồ sơ & Vai trò** | Danh sách 4 ca demo + chuyển góc nhìn `rm` / `sme` / `credit_checker` | `listCases()` |
| **Step 1 — Consent Gate** | 3 nút bật/tắt tách rời (`customer_data`, `cic_app_c1`, `cic_legal_c2`) + nút **Rút lại đồng ý** (tức thì khóa tư vấn) | `updateConsent()` |
| **Step 2 — Dòng tiền 26 tuần** | Biểu đồ `so_du_cuoi_vnd`, đường đệm `safety_buffer_vnd`, lớp phủ **`ml_seasonal_overlay_vnd`**, dải **`cfar_p50/p90/p95`** | `analyzeCase()` |
| **Step 3 — Phương án & ML** | Gói chính, **thẻ VPBank Alternative** (lãi hòa vốn chỉ hiện ở `role=rm`), điểm **`alt_credit_risk` + SHAP**, cảnh báo **`anomaly_detector`** & cờ **`r19b_flag`** | `analyzeCase()` |
| **Step 4 — What-If, Chat & 4 Mắt** | Thanh trượt What-If + ô dán Call-Note RM; khung Chat Dual-Persona kèm trích dẫn luật & badge Guardrails; nút **RM Maker Submit** (`scenario_id`), **Checker Approve/Reject** (hiển thị lỗi `403`/`409` rõ ràng), Audit SHA-256 & Nút In Báo cáo | `simulateWhatIf()`, `parseCallNote()`, `chatWithAgent()`, `submitReview()`, `decideReview()`, `getAuditLog()`, `getReport()` |

---

## 4. Quy tắc Gửi Code cho Team UX/UI
1. Luôn tách nhánh mới từ `main` (`git checkout -b feat/frontend-step1`), **chỉ sửa trong `frontend/`**.
2. Nếu cần thêm field JSON mới ở Backend, nhắn bạn cập nhật `backend/schemas.py` (không tự sửa `backend/` trong PR).
3. Chạy `npm run typecheck` và `npm run build` trong `frontend/` trước khi mở Pull Request vào `main`.
