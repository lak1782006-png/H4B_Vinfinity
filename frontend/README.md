# Frontend Workspace — CashCompass (React + Vite + Tailwind)

> **Quy tắc GitHub (`CONTRIBUTING.md`):** Thành viên Frontend **chỉ tạo/sửa file trong thư mục `frontend/`** và gửi Pull Request (PR) vào nhánh `main` để kiểm tra tự động qua `Frontend Scope Guard`.

---

## 1. Khởi chạy Backend API Contract tại Local (Không cần tải dataset 73 MB)

Backend FastAPI đã tích hợp sẵn dữ liệu chuẩn của **4 tình huống demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`)** cùng đầy đủ schema cho cả 3 lớp (`Layer A` Lõi tài chính, `Layer B` 3 model ML & Legal RAG, `Layer C` Consent/Maker-Checker B2–B5), chạy ngay cả khi máy bạn không có file `working_capital.sqlite`:

```bash
# Tại thư mục gốc repo (H4B_Vinfinity)
uv sync
uv run uvicorn backend.main:app --reload --port 8000
```

- **Swagger UI (Xem & test toàn bộ request/response JSON):** `http://localhost:8000/docs`
- **OpenAPI JSON Schema:** `http://localhost:8000/openapi.json`
- **CORS đã bật sẵn cho:** `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:3000`.

### Khởi chạy Frontend Starter (React + Vite + TypeScript)
```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```
- Giao diện starter mở tại `http://localhost:5173`.
- Bộ màu Theme Kit v1.0 nằm ở `frontend/src/styles/theme.css`.
- Toàn bộ hàm gọi 11 API Backend đã typed sẵn ở `frontend/src/api/cashcompassApi.ts`.

---

## 2. Danh sách API Contract (`/api/v1`)

| Method | Endpoint | Mục đích chính trên UI |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Kiểm tra trạng thái Backend & danh sách 4 ca demo |
| `GET` | `/api/v1/cases` | Danh sách hồ sơ demo + `need_with_buffer_26w_vnd` + `review_status` |
| `GET` | `/api/v1/cases/{sme_id}/analyze?role=rm\|sme\|credit_checker` | Dữ liệu 26 tuần (`ml_seasonal_overlay_vnd`, `cfar_p50/90/95`), `ml_signals` (SHAP/Anomaly), `decision`, `governance` *(khóa `decision=null` nếu `role=sme` chưa duyệt)* |
| `POST` | `/api/v1/cases/{sme_id}/consent` | Cấp/Rút lại từng quyền tách rời (`customer_data`, `cic_app_c1`, `cic_legal_c2`) + Monotonic Re-Masking |
| `POST` | `/api/v1/cases/{sme_id}/what-if` | Mô phỏng What-If trả về `scenario_id` + đường dòng tiền điều chỉnh (`SME1091 +2w` → `8,001 tỷ`) |
| `POST` | `/api/v1/cases/{sme_id}/call-note` | Che PII & trích xuất tham số What-If từ ghi chú cuộc gọi của RM |
| `POST` | `/api/v1/cases/{sme_id}/chat` | Chat Dual-Persona (`hkd_owner` / `credit_reviewer`) kèm trích dẫn pháp lý & báo cáo Guardrails |
| `POST` | `/api/v1/cases/{sme_id}/review/submit` | RM Maker trình duyệt (có thể ghim `scenario_id` từ What-If) |
| `POST` | `/api/v1/cases/{sme_id}/review/decide` | Credit Checker duyệt (`APPROVE` / `REJECT` / `REQUEST_CHANGES`), chặn 403 trùng Maker & 409 SLA/Fingerprint |
| `GET` | `/api/v1/cases/{sme_id}/audit` | Nhật ký truy vết SHA-256 hash-chained (`chain_valid`) |
| `GET` | `/api/v1/cases/{sme_id}/report?role=rm\|sme` | Báo cáo in (bị chặn `403` với `role=sme` khi chưa duyệt hoặc đã rút consent) |

---

## 3. Tiêu chuẩn Giao diện (Theme Kit v1.0)
- **Bảng màu (`70 / 20 / 8 / 2`):** Deep Forest `#063729`, VPBank Emerald `#009B4D`, Crimson `#C8102E`, Champagne Gold `#C99A2E`.
- **Luồng 4 bước + Song ngữ VI/EN + Dark/Light Mode:**
  1. Step 1: CIC & Customer Data Consent Gate (`customer_data`, `cic_app_c1`, `cic_legal_c2`)
  2. Step 2: Analyze & 26-Week Cashflow Forecast (kèm ML Seasonal Overlay & CFaR P50/P90/P95)
  3. Step 3: Compare Alternatives + Mandatory VPBank Alternative Card + ML SHAP Risk Signal
  4. Step 4: Recommendation, Repayment Source, Merged Document Checklist, What-If Chat & Visible Maker–Checker Gate
