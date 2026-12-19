## Bản thử nghiệm ngày 19/12/2026

Mở CashCompass_Demo.html trực tiếp trong Chrome hoặc Edge. Bản HTML chạy bằng dữ liệu giả lập và không yêu cầu máy chủ. Trên điện thoại, dùng trình duyệt có hỗ trợ mở HTML và chạy JavaScript. Trình xem trước tệp có thể chặn mã tương tác.

### Lộ trình trải nghiệm

1. Từ Tổng quan, kéo thanh trượt của điện thoại để đọc số dư từng tuần. Chọn Demo để xem bốn tình huống hoặc Dùng thử để tự đổi giả định.
2. Mở Khách hàng trả chậm. Chọn Tự đi từng bước. Ở bước 3, so sánh một hóa đơn và mọi khoản thu cùng chậm 14 ngày. Nhu cầu gồm dự phòng lần lượt là 4,035 và 8,001 tỷ đồng khi chưa thêm vốn.
3. Thử Hóa đơn đến hạn thứ Bảy. Ở bước 3, đổi hạn thanh toán 05/12 sang 20/12. Nhu cầu giảm từ 368 xuống 352 triệu đồng. Đây là giả định cần nhà cung cấp đồng ý.
4. Kết thúc tình huống để mở giao diện SME độc lập hoặc hồ sơ chuyên viên mô phỏng. Hai nút này nằm ngoài màn hình điện thoại. Chế độ tự động chạy khoảng 72 giây mỗi tình huống và tạm dừng khi chạm vào ứng dụng.
5. Để kiểm tra phát hành trên SME1091, hoàn tất danh sách, nhập ghi chú mẫu và chọn Kiểm soát. Cấp quyền bằng vai trò chủ doanh nghiệp, đổi sang RM để xác nhận và gửi, sau đó đổi sang người kiểm soát để kiểm tra, duyệt và phát hành. Chỉ sau khi phát hành mới có thể xem nội dung trong mục Tư vấn. Rút quyền sẽ khóa nội dung. SME0009 và SME1338 bị chặn khi chưa xác minh đủ nguồn trả.
6. Trên cùng tab, có thể đổi phần sau dấu # thành /rm, /review/SME1091 hoặc /owner/SME1091?tab=try. Tải lại giữ lựa chọn mô phỏng trong URL của SME và đặt lại các bản ghi nghiệp vụ trong bộ nhớ.

### Phạm vi kiểm chứng

- Chạy ngoại tuyến trên Chrome, 17 bài kiểm thử Playwright đạt với URL trỏ vào tệp cục bộ. Phạm vi gồm trang giới thiệu, demo, giao diện doanh nghiệp, dự thảo, trợ lý, kiểm soát và mô phỏng công khai. Chế độ tự động dùng đồng hồ kiểm thử tăng tốc.
- scripts/test-demo.mjs đã chạy riêng cho danh mục RM, dự báo, mô phỏng, phát hành, rút quyền và 24 bước demo. Không phát sinh yêu cầu HTTP hay lỗi JavaScript trong bài kiểm tra này.
- Tệp HTML đi kèm được biên dịch bằng Babel với React 18 và phông chữ của bản ngoại tuyến trước, biểu tượng Lucide cục bộ. Có thể dựng lại từ nguồn bằng npm ci và npm run demo trong môi trường có npm registry. Chưa kiểm tra tsc, Vite, API thật, thiết bị vật lý hoặc quay video từ commit nộp thi. Các mô tả API phía dưới là tài liệu dự án, không phải kết quả kiểm thử mới.
- Không sử dụng dữ liệu khách hàng thật. Quyền vai trò được mô phỏng trong một tab, cần xác thực và kiểm tra quyền phía máy chủ trước khi triển khai thực tế. Kiểm soát nội dung tư vấn không phải phê duyệt khoản vay.

# Frontend Workspace — CashCompass (React + Vite + CSS)

> **Quy tắc GitHub (`CONTRIBUTING.md`):** Thành viên Frontend **chỉ tạo/sửa file trong thư mục `frontend/`** và gửi Pull Request (PR) vào nhánh `main` để kiểm tra tự động qua `Frontend Scope Guard`.

---

## Bản demo ngoại tuyến và danh mục RM

Trong thư mục frontend, chạy `npm ci` rồi `npm run demo`. Mở trực tiếp `dist/CashCompass_Demo.html` bằng trình duyệt. Có thể chép riêng tệp này sang máy khác. Chạy `npx playwright install chromium` nếu chưa có Chromium rồi dùng `node scripts/test-demo.mjs` để kiểm tra bản HTML đã dựng trong chế độ ngắt mạng.

1. Trong khu vực chuyên viên, chọn **Danh mục RM** (`#/rm`). Ngày tham chiếu cố định là 03/12/2026. Các chỉ số đầu trang luôn tính trên bốn hồ sơ giả lập. Lọc theo hạn bảy ngày hoặc phạm vi sản phẩm, tìm mã hoặc tên tình huống có dấu và không dấu.
2. Chọn tên hồ sơ để xem dự báo. Dùng **So sánh** hoặc **Mô phỏng**. Với SME1338, thử gia hạn AP-SME1338-0037 thêm 15 ngày. Nếu giá trị hóa đơn vượt dự báo của tuần gốc, ứng dụng hiển thị số tiền có thể dời.
3. Chọn **Lập tư vấn**, ghi chú và trở về danh mục. Mở lại từ cột tư vấn để tiếp tục. Hồ sơ, chứng từ mẫu, quyền và các lần duyệt nằm trong bộ nhớ của tab hiện tại. Tải lại để bắt đầu phiên mới.

Tệp HTML chứa cả bốn hồ sơ giả lập từ `scripts/cases.json`, phông chữ và mã ứng dụng. Không đưa dữ liệu thật vào tệp. Bản này chỉ tính lại dòng tiền và nhu cầu vốn theo tuần, không xét lại điều kiện vay, xếp hạng sản phẩm hay thay đổi phương án gốc. Quyền truy cập và phát hành chỉ được mô phỏng. Bản chạy qua Vite vẫn gọi API cho dự báo và mô phỏng nâng cao. Khi API lỗi, giao diện báo lỗi và không tự chuyển sang số liệu ngoại tuyến.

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
npm ci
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

## Phase 1 • Trang chủ và dự báo

Trang /#/ dùng tổng số dư tuần của các hồ sơ demo đã lọc từ dữ liệu giả lập ngày 03/12/2026. Trang /#/forecast gọi health, cases và analyze. Các thẻ trên màn hình này luôn tính theo 26 tuần. Dùng phím mũi tên để xem từng tuần hoặc mở bảng số liệu. Đổi vai trò chỉ mô phỏng người dùng trong sandbox. Không triển khai bộ chọn vai trò như cơ chế xác thực.

Sau khi khởi động FastAPI ở cổng 8000, mở terminal tại frontend và chạy các lệnh sau. Kiểm thử trình duyệt dùng bốn hồ sơ demo của đề bài, không yêu cầu API AI bên ngoài.

```sh
npm ci
npm run typecheck
npm run build
npx playwright install chromium
npm run test:e2e
```

Kiểm thử tự chạy Vite trên cổng 5173 khi cổng trống. Có thể đặt CC_CHROMIUM_PATH để dùng trình duyệt Chromium đã cài. Giữ cổng 5173 khi chạy thủ công để phù hợp CORS của backend.

## Phase 2 • Tình huống và quy trình

Trang giới thiệu dùng số dư tổng hợp của bốn hồ sơ giả lập từ kết quả Phase 0. Không gọi API nhân viên cho đến khi người xem mở màn hình dự báo. Các đường dẫn #stories, #process và #trust dẫn đến từng phần. Mỗi thẻ mở #/forecast/{mã hồ sơ} trong sandbox. Phần minh họa bốn bước mô tả quy trình mục tiêu, không gửi hồ sơ hay duyệt tư vấn.

Lựa chọn VI/EN và sáng/tối được lưu trong trình duyệt. Các trường văn bản do API trả về giữ ngôn ngữ gốc. Kiểm thử landing.spec.ts kiểm tra liên kết của cả bốn hồ sơ, chuyển ngôn ngữ, điều hướng di động và tràn ngang từ 320 đến 1440 px.

## Phase 3 • Mô phỏng dòng tiền

Mở `#try` để thử SME1091 với một hóa đơn hoặc toàn bộ khoản thu, trễ 0, 7 hoặc 14 ngày. Sáu kết quả tổng hợp trong `publicData.ts` được tính trước bằng API trên dữ liệu giả lập. Trang công khai hoạt động khi tắt backend. Nếu quy tắc tính hoặc dữ liệu thay đổi, cần cập nhật cả sáu kết quả.

Mở `#/forecast/SME1091/sim` với vai trò RM và chạy FastAPI để tự điều chỉnh thời gian thu tiền, gia hạn một hóa đơn nhà cung cấp, thay đổi doanh thu hoặc bổ sung vốn. Danh sách hóa đơn mẫu trong `examples.ts` chỉ gồm một phần dữ liệu của bốn hồ sơ demo. Cần chọn đúng hóa đơn trước khi gia hạn để tránh dời cả các khoản chi khác.

Mỗi lần tính dùng dự báo gốc. Biểu đồ và bảng đối chiếu 26 tuần cho thấy tác động của các giả định. Bốn kịch bản gần nhất chỉ lưu trong bộ nhớ màn hình. Chức năng này chưa ghim kịch bản hay gửi duyệt.

Chạy `npm run test:e2e -- tests/simulation.spec.ts` khi backend đang chạy. Với SME1091, trễ 14 ngày cho riêng AR-SME1091-0061 giữ nhu cầu ở 4,035 tỷ đồng, còn trễ toàn bộ khoản thu tăng lên 8,001 tỷ đồng. Với SME1338, gia hạn AP-SME1338-0037 thêm 15 ngày chuyển hạn từ 05/12/2026 sang 20/12/2026.

## Phase 4 • Tự thử và demo có hướng dẫn

Chọn **Mở demo** trên trang chủ hoặc vào `#/demo`. Bốn thẻ dùng chuỗi số dư mẫu 26 tuần của trang giới thiệu, mỗi biểu đồ có thang riêng. Màn chọn và phần tự thử `#try` không cần FastAPI. Khi chọn một thẻ, ứng dụng mở sandbox RM dùng API. Chỉ dùng dữ liệu giả lập.

| Đường dẫn | Cách thử |
| --- | --- |
| `#/demo/SME0009` | Đối chiếu tuần 4 với tuần 21 và thời gian giải ngân. Nguồn trả riêng vẫn cần xác minh. |
| `#/demo/SME1091` | Chọn Mô phỏng, lần lượt chọn từng mẫu trễ 14 ngày rồi bấm Tính kịch bản. Đối chiếu hai kết quả trong lịch sử. |
| `#/demo/SME0007` | Đối chiếu số dư tuần 13 và 26 với lý do không vay từ API. |
| `#/demo/SME1338` | Kiểm tra chứng từ thiếu, chọn Mô phỏng, chọn Gia hạn 15 ngày rồi tính. Kiểm tra hạn mới và nhu cầu còn lại. |

**Thoát hướng dẫn** và **Kết thúc** giữ lại hồ sơ, chế độ và kết quả hiện tại. **Về dự báo gốc** xóa các lần tính tạm của màn hình và đặt lại biểu đồ. Đổi ca, đổi vai trò hoặc tải lại trang cũng xóa lịch sử tạm. Tour không thay đổi bản ghim, quyền đồng ý hay trạng thái phê duyệt trên máy chủ.

Chạy `npm run test:e2e -- tests/demo.spec.ts` với backend đang hoạt động. Kiểm thử dùng Chromium với kích thước cửa sổ mô phỏng.

## So sánh phương án cho RM

Mở `#/forecast/SME1091/compare` hoặc chọn **So sánh** trên màn dự báo. Giao diện đọc cùng phản hồi analyze với dự báo và giữ thứ tự sản phẩm từ API. Kết quả What-if tạm thời không được dùng để thay đổi phương án. Dấu gạch ngang chỉ chi phí chưa được trả về. Khoản còn thiếu của mỗi sản phẩm là phần nhu cầu vượt hạn mức, tối thiểu bằng 0.

Chạy `npm run test:e2e -- tests/options.spec.ts` cùng FastAPI và SQLite giả lập. Kiểm tra SME0009 có đối chứng VPBank, SME1091 tách chiết khấu thu sớm khỏi bao thanh toán, SME0007 có mức vay đề xuất bằng 0 và đối chiếu W26, SME1338 thiếu hai chứng từ và cần một bản dự thảo. Hai hồ sơ chỉ xét VPBank vẫn nhận sản phẩm ngoài phạm vi trong danh sách bị loại của API. Bộ lọc giao diện không thay thế việc giới hạn phản hồi tại máy chủ.

Màn này dành cho RM trong sandbox. Không dùng làm báo giá, phê duyệt khoản vay hoặc phát hành tư vấn. Trường mô tả từ backend giữ nguyên tiếng Việt.

## Mẫu tư vấn và hồ sơ độc lập

Mở **Mở demo → Hồ sơ mẫu** hoặc `#/advice/SME1091`. Có thể đi từ trang So sánh của RM sang hồ sơ mẫu tương ứng. Đây là bản minh họa frontend bằng dữ liệu giả định theo đề bài. Thay đổi trên màn này không tác động lên API, dữ liệu phân tích, phê duyệt hoặc quyền đồng ý. Màn hình không sao chép số liệu từ mô phỏng đang chạy.

Đánh dấu công việc, ghi chú, xem trước, chuyển giữa bốn ca và đặt lại từng ca. SME0007 dùng kế hoạch hành động thay hồ sơ vay. Bản nháp được giữ khi chuyển màn trong cùng tab và tự xóa khi tải lại. Chạy `npm run test:e2e -- tests/advice.spec.ts` để kiểm thử riêng mà không cần FastAPI.

## Trợ lý mẫu trong màn tư vấn

Mở `#/advice/SME1091`, chọn **Trợ lý AI** rồi chọn “Khách báo trả chậm hai tuần”. Chọn một hóa đơn hoặc toàn bộ khoản thu trễ 7 hay 14 ngày. Biểu đồ 26 tuần dùng lại các kết quả mẫu của trang tự thử. Xem kịch bản không thay đổi bản gốc.

Trên bốn hồ sơ, dùng gợi ý để xem căn cứ, nguồn trả, phương án khác hoặc soạn đoạn tóm tắt. **Thêm vào bản nháp** nối câu trả lời vào ghi chú hiện có. Không tự gửi duyệt. Đóng hộp thoại bằng Esc hoặc nút đóng để quay lại thao tác thủ công.

Bản frontend nhận diện một số cụm từ Việt và Anh, trả văn bản soạn sẵn từ samples.ts, không gọi mô hình AI. Các tình huống từ chối chỉ minh họa giao diện. Khi tích hợp, máy chủ vẫn phải kiểm tra quyền, phạm vi, dữ kiện và đầu ra. Chạy `npm run test:e2e -- tests/assistant.spec.ts` không cần FastAPI.

## Maker–Checker ngoại tuyến

Mở `#/advice/SME1091`. Dùng **Trợ lý AI → Soạn bản nháp → Thêm vào bản nháp**, đóng trợ lý rồi đánh dấu các chứng từ mẫu. Chọn **Kiểm soát → Chủ doanh nghiệp → Đồng ý sử dụng dữ liệu**. Quay lại **RM · 01**, xác nhận đúng nội dung và gửi V1. Chọn **Kiểm soát · 02** để kiểm tra văn bản đã khóa.

- Nhập lý do để trả sửa hoặc từ chối. Khi trả sửa, RM cần đổi nội dung và gửi V2. Mở lịch sử để đối chiếu V1 với V2. Khi từ chối, hồ sơ bị khóa.
- Xác nhận kiểm tra độc lập để duyệt nội dung. Duyệt không gửi tư vấn cho khách và không phê duyệt khoản vay.
- Rút quyền sẽ xóa bản nháp đang làm, đặt lại danh sách và ẩn nội dung các phiên bản cũ. Cấp lại không khôi phục quyền duyệt phiên bản trước.
- SME0007 minh họa tư vấn không vay. SME0009 và SME1338 vẫn bị chặn do chưa xác minh nguồn trả.

Vai trò được chuyển thủ công trong một trình duyệt. Xác thực danh tính, phân quyền thật, đối chiếu CIC, lưu nhật ký trên máy chủ và phát hành thật chưa tích hợp. Lịch sử chỉ ở bộ nhớ và mất khi tải lại. Kiểm thử riêng bằng `npm run test:e2e -- tests/review.spec.ts`.

## Cổng chủ doanh nghiệp

Chọn **Mở demo → Chủ doanh nghiệp** hoặc mở `#/owner/SME1091`. Từ một hồ sơ mẫu, dùng **Cổng chủ doanh nghiệp** và **Về bản demo RM** để chuyển vai trò trong cùng phiên. Bản này chỉ mô phỏng giao diện, không dùng URL để phân quyền thật. Chỉ sử dụng dữ liệu giả định.

- **Dòng tiền** hiển thị số dư theo tuần, tuần đầu âm, tuần chạm đáy và phần dự phòng. Mở bảng để xem đủ 26 tuần.
- **Thử kịch bản** cộng vốn một lần từ tuần đầu, không thay đổi hồ sơ gốc. Riêng SME1091 cho thử thêm hai phạm vi chậm thu từ các kết quả mẫu của Phase 3.
- **Hồ sơ và quyền** cho phép cấp hoặc rút đồng ý. Đánh dấu nộp mẫu chỉ ghi trạng thái trong phiên, không tải tệp. RM đối chiếu riêng, các mục chưa kiểm tra không tự động được duyệt.
- **Tư vấn** chỉ hiển thị văn bản của phiên bản hiện hành đã được Checker duyệt rồi bấm **Phát hành** khi quyền còn hiệu lực. Mở **In hoặc lưu PDF** để dùng hộp thoại in của trình duyệt. Rút quyền sẽ khóa báo cáo. Cấp lại không mở phiên bản cũ. Không thể thu hồi bản đã xuất.

Chạy `npm run test:e2e -- tests/owner.spec.ts` không cần FastAPI. Các vai trò và dữ liệu dùng chung bản frontend mẫu, chưa có đăng nhập riêng, API phân quyền hay lưu trữ lâu dài. Tải lại hoặc đóng tab sẽ xóa phiên.

