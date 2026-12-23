# CashCompass V3.1 · Green Motion R84

## Demo R84 (23/12/2026) — bản mới nhất

Bản HTML độc lập: [CashCompass_V3.1_Green_Motion_R84_Demo.html](public/CashCompass_V3.1_Green_Motion_R84_Demo.html).

- Mở trực tiếp bằng Chrome/Edge để chạy offline với dữ liệu giả định.
- Hoặc từ `frontend/`, chạy `npm ci` và `npm run dev`, sau đó mở `http://localhost:5173/CashCompass_V3.1_Green_Motion_R84_Demo.html`.
- SHA-256: `2202ef8d9d600bc9288a6f8bd3f5ef76499cd131c9de8c7bf80e63861c455261`.
- R84 giữ giao diện mới, logo chìm, nút Back glass, chuyển bước cố định khung, biểu đồ bám theo chuột và chuyển SME/RM/Checker không fade toàn trang.
- Đây là bản demo HTML độc lập; chưa port các thay đổi R84 ngược vào React/TypeScript. Build từ mã nguồn và bản live vẫn giữ nguyên. R57 được giữ lại để đối chiếu.

---

## Demo R57 (22/12/2026)

Bản HTML độc lập đã được kiểm tra: [CashCompass_V3.1_Green_Motion_R57_Demo.html](public/CashCompass_V3.1_Green_Motion_R57_Demo.html).

- Mở file này trực tiếp trong Chrome/Edge để chạy demo offline với dữ liệu giả định.
- Hoặc từ `frontend/`, chạy `npm ci` và `npm run dev`, sau đó mở `http://localhost:5173/CashCompass_V3.1_Green_Motion_R57_Demo.html`.
- SHA-256: `ef5818e96c159d71d570b85dea601bfa64127106f80a2649bb4641dfb63cd016`.
- R57 cập nhật white liquid glass, màu xanh thương hiệu, giao diện sáng/tối và chuyển động UI.
- Đây là bản demo HTML hoàn chỉnh, không phải bản chuyển ngược các thay đổi vào mã React/TypeScript. Các lệnh build và mã nguồn live hiện có vẫn giữ nguyên; `npm run demo` vẫn xuất bản demo từ mã nguồn hiện tại, không tái tạo R57.

---

## Tài liệu mã nguồn trước R57 (lịch sử)

### CashCompass · ứng viên hậu audit 547beabe

Bản làm việc **next-547beabe**, ngày 20/12/2026. Nguồn: `../compare-547beabe/integrated/`; không phải branch GitHub mới. Không push, không deploy. Mốc HTML không đổi: D183DC08F55F00491E723B0CC0828112494E96C6D3E6ECF7CBDAD61C7E9DB490.

## Chạy demo

- Mở trực tiếp `dist/CashCompass_Demo.html` hoặc file HTML bàn giao bằng Chrome/Edge. Không cần mạng; dữ liệu giả định, phiên chỉ trong tab. Reload làm mất trạng thái nghiệp vụ.
- Mã nguồn: Node.js 22+ (đã kiểm bằng Node 26), npm. `npm ci` (hoặc `npm ci --offline` nếu cache sẵn).
- `npm run dev` → localhost:5173.
- `npm run demo` → production build + file HTML.
- `npm run build:live` → dist-live riêng, không chứa mock; đặt VITE_API_BASE_URL là origin của dịch vụ OpenAPI hoặc dùng reverse proxy cùng origin. `npm run preview -- --outDir dist-live`.
- Live là màn hình sandbox tích hợp read/consent, fail-closed. Các thao tác chọn lại phương án, phát hành và gửi nhu cầu chưa nối service thật.
- `npm run typecheck`, `npm run test:data`, `npm run test:workflow`, `npm run test:baseline`, `npm run test:e2e`. Trên Windows Playwright mặc định Chrome cài đặt ở Program Files; đặt CC_CHROMIUM_PATH nếu vị trí khác. Bài baseline cần file mốc bên cạnh thư mục ứng viên theo cấu trúc workspace. Candidate cần build demo và live trước.
- `node scripts/rehearse.mjs` tạo log diễn tập, 84 cấu hình layout và ảnh. Đổi đường executable bằng CC_CHROMIUM_PATH; không báo đây là thời lượng thuyết trình.

## Các lớp kiểm soát

- SME không có trợ lý tư vấn nội bộ. RM Forecast/compare/sim cần quyền của đúng hồ sơ. Hai quyền chính (dữ liệu dòng tiền, CIC); C2 ẩn. Rút quyền xác nhận, khóa báo cáo, xóa draft.
- Rules Engine fixture xếp hạng; cấp quyền phát hành và gửi là hai thuộc tính riêng. Gói 134.259.000/4.035.000.000 VND chỉ tham khảo: thiếu 3.900.741.000 VND. Không cho gửi nhu cầu cả command guard.
- SME1091 phải xác nhận mã AR-SME1091-0061, ngày 11/02/2027 và ghi tham chiếu mô phỏng; chọn lại gói làm mất xác minh. SME0009 và SME1338 không thể tự mở bằng văn bản tự do. SME0007 tư vấn không vay.
- Maker–Checker, khóa phiên bản, khóa SLA và kiểm soát lệnh, báo cáo V{phiên bản trình duyệt}, nguồn/rủi ro/chi phí hoặc chưa xác nhận. Hủy gửi không lưu trạng thái.
- Dữ liệu mẫu giữ nguyên byte. Hợp đồng OpenAPI ở src/api/openapi.ts; yêu cầu hợp đồng bổ sung được ghi ở báo cáo. Không chứa dữ liệu ngân hàng thực.

## Kiểm chứng và lịch sử

Thư mục evidence có baseline manifest, 104 đối chiếu, log các vòng thử, ảnh trước/sau và kết quả diễn tập. Các thử nghiệm thất bại ban đầu được giữ lại để không che dấu lỗi; xem log mới nhất và báo cáo nghiệm thu. Các kiểm tra tự động không thay thế kiểm duyệt độc lập hoặc backend.
