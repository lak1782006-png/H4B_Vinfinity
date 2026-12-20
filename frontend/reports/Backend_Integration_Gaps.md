# Hợp đồng backend cần hoàn thiện (OpenAPI làm mốc)

Không kết nối dịch vụ thật trong phiên này; **không** tuyên bố sẵn sàng production. Live bundle không chứa fixture, có riêng màn sandbox; kiểm tra phản hồi lỗi và định danh trước khi hiển thị. Không fallback số liệu giả. Đường /api/v1 cũ chỉ còn trong code demo, không dùng trong live.

| Hạng mục | Đã có trong bản thử | Backend/điều kiện khi nối |
|---|---|---|
| Login | POST /api/session, token RAM, đối chiếu ID/vai/hồ sơ | Chốt shape user, role reviewer/credit_checker, session expiry/refresh, RBAC thực |
| Portfolio | GET /api/portfolio q, limit | Chốt response rows, phân trang, decision/scope, masking và quyền từng hồ sơ |
| Consent | GET/POST /api/cases/{id}/consent, cic và customer_data | Chốt response sme_id + boolean; audit/revoke atomic, invalidation, bằng chứng chủ xác nhận |
| Advice | GET /api/cases/{id}/advice | Echo sme_id, role, version và fingerprint; schema Forecast/Evaluation; nullability rõ; lọc đúng vai |
| Xếp hạng/RECHECK | Demo fixture; API scenario/narrative/chat/documents có method thô | Endpoint selected plan/override và version; structured evidence per invoice/date; quyền do engine, trace, lỗi đồng thời |
| Checker | Adapter /review, /reviews/{rid}/decision; UI write giữ khóa | Approval authoritative permission, maker != checker, SLA date/lead/calendar, idempotency/version; snapshot immutable, reject/return/resubmit |
| Report | GET /report, yêu cầu case id, review id, disclaimer, customer_message | Chốt schema đầy đủ, source/cost/term, public-only; dấu vết phiên bản; server kiểm tra quyền và trạng thái |
| Gửi nhu cầu | **Không có endpoint trong OpenAPI hiện tại** | Cờ requestLoan + release permission, shortage VND, action endpoint và loan status/intake/appraisal; deny by default |
| C2 | Ẩn | Chờ định nghĩa chính thức, không mặc định legal archive hay CIC |
| SME0009 | Ngày dữ liệu 25/12, khóa do legacy 18/12 | Rules Engine xác nhận mốc/số ngày chính thức; không override |
| Dữ liệu | Dataset/đề hiện có, 104 tuần khớp | Bản giải đáp BTC chưa có; kiểm tra sai khác, thực tế ngân hàng |
| Bảo mật | mô phỏng logic guard + response validator | Không nhầm bảo mật client với server; RBAC, transport, audit hash thực, PII; kiểm tra tài liệu và test bảo mật độc lập |

Các thao tác API thô chưa có UI end-to-end khi response chưa đủ định danh/ngữ nghĩa. Không chế endpoint giả cho SELECT, RECHECK, REQUEST_LOAN. Thử bằng route interception trên Chrome; status 403/404/500, HTML sai định dạng, object trống và identity sai. Chưa thử API thật, timeout thực, network service, 401/409/422 toàn bộ; dữ liệu hợp lệ positive end-to-end chờ schema thống nhất.
