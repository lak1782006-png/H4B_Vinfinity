# Hướng dẫn Cộng tác GitHub Private — Team VINfinity (Hack4Biz 2026 Round 2)

> **Nguyên tắc phân quyền:** Kho lưu trữ này đang ở chế độ **Private**. **Main Dev** quản lý toàn bộ Core Engine, ML/Optimizer, AI Agent, Backend FastAPI và tài liệu hệ thống; các thành viên/dev khác **chỉ chỉnh sửa trong thư mục `frontend/`** và bắt buộc đi qua Pull Request (PR) vào nhánh `main`.

---

## 1. Danh sách Thành viên & Phạm vi Quyền hạn

| Vai trò | Email được cấp quyền | Phạm vi chỉnh sửa | Lưu ý |
| :--- | :--- | :--- | :--- |
| **Main Dev** | `lak1782006@gmail.com` | Toàn bộ repo (`src/`, `backend/`, `scripts/`, `docs/`, `tests/`, `.github/`, `frontend/`) | GitHub handle: `@lak1782006-png`. Duyệt & merge PR vào `main`. |
| **Team Leader** | `xuanquang150706@gmail.com` | `frontend/` *(hoặc review/docs qua PR theo phân công)* | Phối hợp kiểm tra 11 deliverables & nộp bài Vòng 2. |
| **Thành viên** | `minhquangnguyen20106@gmail.com` | Chỉ trong `frontend/` | Mọi PR ngoài `frontend/` sẽ bị `Frontend Scope Guard` chặn tự động. |
| **Thành viên** | `ngocquanlyk20@gmail.com` *(cần xác nhận lại nếu trước đó gõ nhầm `gocquanlyk20@gmail.com`)* | Chỉ trong `frontend/` | Kiểm tra đúng email gắn tài khoản GitHub trước khi gửi lời mời Collaborator. |

---

## 2. Checklist Thiết lập trên GitHub UI (Dành cho Main Dev)

Thực hiện một lần sau khi đẩy code lên Private Repo:

1. **Mời thành viên (Settings → Collaborators → Add people):**
   - Mời đúng 3 tài khoản GitHub gắn với các email trên với quyền **Write** (không cấp Admin để tránh bypass rule trên `main`).
2. **Bảo vệ nhánh `main` (Settings → Rules → Rulesets → New branch ruleset):**
   - Target branch: `main` (Enforcement status: **Active**).
   - Bật **Restrict creations / deletions** và **Block force pushes**.
   - Bật **Require a pull request before merging** (Required approvals: `1`).
   - Bật **Require status checks to pass** → chọn check **`Frontend Scope Guard`** (chạy từ `.github/workflows/frontend-scope-guard.yml`, hoạt động miễn phí trên **GitHub Free Private repo**).
3. **Lưu ý ngày nộp bài Vòng 2 (`23/12/2026 23:59`):**
   - Trong lúc phát triển giữ **Private** để bảo mật ý tưởng/prompt.
   - Trước khi nộp Form Vòng 2, kiểm tra kỹ quy định của BTC xem có yêu cầu chuyển repo sang **Public** hoặc mời tài khoản GitHub của Giám khảo vào repo Private hay không (vì Vòng 2 chấm dựa trên Video Demo + Source Code GitHub + Commit Hash).

---

## 3. Quy trình Làm việc cho Frontend Dev (Copy-Paste)

**Tuyệt đối KHÔNG push thẳng lên nhánh `main` và KHÔNG sửa file ngoài `frontend/`.**

```bash
# 1. Clone repo (chỉ làm lần đầu)
git clone <URL_REPO_PRIVATE_CUA_NHOM>
cd H4B_Vinfinity

# 2. Luôn đồng bộ main mới nhất trước khi tạo nhánh
git checkout main
git pull origin main

# 3. Tạo nhánh riêng cho tính năng UI của bạn
git checkout -b feat/frontend-dashboard
```

Trong quá trình code:
- Chỉ tạo/sửa file bên trong `frontend/` (ví dụ `frontend/src/...`, `frontend/package.json`).
- **Kết nối Backend API mà không sửa code Backend:**
  - Chạy Backend local (Main Dev hướng dẫn lệnh `uv run uvicorn backend.main:app --reload`) hoặc trỏ `VITE_API_BASE_URL` trong file `frontend/.env.local` (đã gitignore).
  - Xem toàn bộ contract request/response tại `http://localhost:8000/docs` (Swagger UI). Nếu cần thêm field API, nhắn Main Dev cập nhật `backend/`.

Khi hoàn thành phần việc:
```bash
# Kiểm tra chắc chắn chỉ có file trong frontend/ bị thay đổi
git status

git add frontend/
git commit -m "feat(frontend): implement cashflow chart and RM approval gate"
git push -u origin feat/frontend-dashboard
```
Sau đó mở GitHub → **Compare & pull request** vào `main`, điền đầy đủ checklist trong PR Template và chờ check **`Frontend Scope Guard`** xanh để Main Dev review & merge.

---

## 4. Hướng dẫn Tự Deploy lên Vercel (Cho Thành viên Team)

Repo đã được cấu hình sẵn [`frontend/vercel.json`](frontend/vercel.json) và GitHub Actions [`.github/workflows/frontend-ci-deploy.yml`](.github/workflows/frontend-ci-deploy.yml) để bất kỳ thành viên nào cũng tự kiểm thử và deploy được mà **không cần chỉnh Backend** (mặc định nối thẳng `https://cashcompass-api.onrender.com`, Render đã mở CORS cho mọi domain `*.vercel.app`).

### Cách 1 — Tự deploy bản Preview/Web riêng trên tài khoản Vercel Free (30 giây)
1. **Qua Web (khuyên dùng):**
   - Vào https://vercel.com/new → Import repo `H4B_Vinfinity`.
   - Chọn **Root Directory = `frontend`** (bắt buộc).
   - Không cần thêm biến môi trường nếu muốn nối Backend Render thật (để đổi Backend local thì xem `frontend/.env.example`).
   - Bấm **Deploy** — Vercel tự nhận `frontend/vercel.json` và trả link `https://<ten-project>.vercel.app/`.
2. **Qua CLI từ máy cá nhân:**
   ```bash
   cd frontend
   npm ci
   npm run deploy:preview   # Tạo link Preview kiểm thử
   npm run deploy:prod      # Deploy bản Production lên tài khoản Vercel của bạn
   ```

### Cách 2 — Cập nhật file giao diện HTML mới (`R88+`) vào hệ thống
Khi team thiết kế xuất bản `CashCompass_RXX_Demo.html` mới:
```bash
cd frontend
npm run ui:update -- "đường/dẫn/CashCompass_R88_Demo.html"
```
Script sẽ tự động:
1. Chép đè vào `frontend/demo/CashCompass_Latest_Demo.html`.
2. Chạy `npm run build` (ghép Live API + sửa UX + TypeScript/Vite).
3. Kiểm tra cú pháp `<script type="module">` và `#cashcompass-live-bridge` trước khi bạn commit & mở PR vào `main`.

### Cách 3 — Tự động đẩy lên Link Chính (`https://h4-b-vinfinity.vercel.app/`) cho mọi thành viên
> **Lưu ý gói Vercel Hobby:** Vercel Free mặc định có thể bỏ qua deploy tự động khi commit trên `main` không phải do chủ tài khoản Vercel đứng tên. Cách xử lý chuẩn là dùng **Deploy Hook** qua GitHub Actions:

1. **Main Dev thiết lập 1 lần duy nhất (~30 giây):**
   - Vào Vercel Project của link chính → **Settings → Git → Deploy Hooks**.
   - Tạo hook tên `github-actions-main`, branch `main` → copy URL.
   - Vào GitHub Repo → **Settings → Secrets and variables → Actions → New repository secret**:
     - Name: `VERCEL_DEPLOY_HOOK_URL`
     - Secret: dán URL Deploy Hook vừa copy.
2. **Sau khi thiết lập:**
   - Bất kỳ PR nào trong `frontend/` của thành viên merge vào `main` đều sẽ tự chạy build kiểm chứng + gọi Deploy Hook để cập nhật `https://h4-b-vinfinity.vercel.app/`.
   - Hoặc vào tab **Actions → Frontend CI & Vercel Deploy → Run workflow** để bấm deploy lại thủ công bất cứ lúc nào.

---

## 5. Quy tắc Bảo mật Chung
- **Không bao giờ** commit `.env`, `.env.local`, API key (`GEMINI_API_KEY`, `OPENAI_API_KEY`), file dataset gốc (`H4B S1_Round 2_Topic 1_dataset/`), hoặc dữ liệu chứa PII thật.
- Mọi dữ liệu khách hàng hiển thị lên UI/Video Demo phải tuân thủ cơ chế che PII và bước xác nhận Consent + RM Human Approval (Mục 6.4 đề bài).
