# Báo cáo Rà soát Lỗ hổng & Điểm cần Bổ sung cho `02_BRD` (v2.3)

- **Tài liệu đối chiếu:** `02_BRD / VINfinity_BRD_Enhanced.docx` (v2.3 — Dự án CashCompass, Team VINfinity, Hack4Biz S1 Round 2 Topic 1)
- **Nguồn phát hiện:** Phiên chất vấn & phản biện đa Agent (Red-Team Audit đối chiếu với bộ dữ liệu 1.350 hồ sơ `working_capital.sqlite`, nghiệp vụ tín dụng ngân hàng thương mại và khung pháp lý Việt Nam hiệu lực tại tháng 12/2026)
- **Phạm vi:** Tổng hợp **5 lỗ hổng trọng yếu (B1–B5)** thuộc phạm vi thiết kế yêu cầu nghiệp vụ của riêng `02_BRD`

---

## Tổng quan 5 Lỗ hổng (B1–B5)

| Mã | Vị trí trong `02_BRD` v2.3 | Tên lỗ hổng / Điểm thiếu | Mức độ |
|---|---|---|---|
| **B1** | §2.4 (Khung pháp lý 12/2026), §V, §VIII (`BR-13`, `BR-17`, `BR-18`), §XI (`A-06`), §XII (`R3`, `R8`) | Thiếu 2 văn bản luật ngân hàng trụ cột (Luật TCTD 32/2024/QH15 & TT 31/2024/TT-NHNN), thiếu sắc thái Điều 102(3) với TT 29/2026, thiếu thủ tục TIA/DPIA Cục A05 (PDPL 91/2025) và tách bạch 2 tầng đồng ý CIC | **Cao** |
| **B2** | §7.2, §8 (`BR-16`, `BR-17`), §9 (`R-25`), §12.2 | Thiếu quy tắc thu hồi quyền hiển thị (`Monotonic Re-Masking / Revocation`) khi Reject lại hoặc rút Consent PDPL, và chưa nâng `fingerprint_matches` / SLA quá hạn thành cổng chặn cứng trước phê duyệt | **Cao** |
| **B3** | §7.2, §8 (`BR-15`, `BR-16`) | Đứt gãy giữa mô phỏng What-If (`BR-15`) và gói trình duyệt đóng băng (`BR-16`): chưa có yêu cầu cho phép đóng băng kịch bản What-If đã xác nhận với chủ DN vào vòng Maker–Checker | **Trung bình – Cao** |
| **B4** | §2.5, §3.1, §8 (`BR-09`, `BR-13`), §9 (`R-18`, `R-19`), §11 (`A-01`) | Điểm mù tín dụng với 20 HKD thâm hụt dai dẳng (`PERSISTENT_GAP` + dư nợ cũ `DQ11`) và thiếu quy tắc gộp chứng từ khi ghép 2 sản phẩm tín dụng (`Multi-Facility Residual Stacking`) | **Trung bình – Cao** |
| **B5** | §8 (`BR-14`, `BR-18`), §9 (`R-24`), §12.1 (`R1–R4`), §12.2 | 3 khe hở yêu cầu AI Guardrails & tường bảo mật Tiền Phê duyệt (quét injection đa lượt, cách ly số người dùng tự nhập, khóa tư vấn bằng lời + `trace` pre-approval, xác thực lại `narrative` phía server) | **Trung bình – Cao** |

---

## Chi tiết từng Lỗ hổng & Phương án Chỉnh sửa cho `02_BRD`

### B1. Khung pháp lý ngân hàng Việt Nam 12/2026 chưa đầy đủ & thiếu nghĩa vụ chuyển dữ liệu ra nước ngoài (Cục A05)

- **Vị trí trong `02_BRD` v2.3:** §2.4 (*Current Regulatory & Compliance Framework*, bảng Legal Instruments), liên kết tới §V (Stakeholder Table — Regulator), §VIII (`BR-13`, `BR-17`, `BR-18`), §XI (`A-06`), và §XII (`R3`).
- **Hiện trạng trong `02_BRD`:**
  - Bảng §2.4 hiện chỉ liệt kê 3 văn bản: Thông tư 39/2016 sửa đổi bởi Thông tư 29/2026/TT-NHNN (hiệu lực 15/08/2026); Luật Bảo vệ DLCN số 91/2025/QH15 + NĐ 356/2025/ND-CP + NĐ 330/2026/ND-CP; và Thông tư 15/2023/TT-NHNN (hợp nhất 104/VBHN-NHNN, sửa đổi hiệu lực 01/11/2026).
  - Dòng TT 29/2026 viết *"waiving mandatory capital-use plans for loans ≤ VND 400m"* nhưng chưa làm rõ nghĩa vụ chứng minh tối thiểu vẫn còn hiệu lực.
  - Dòng PDPL 91/2025 mới yêu cầu *zero-retention DPA* hoặc *in-bank VPC LLM* mà chưa nêu nghĩa vụ đánh giá tác động chuyển dữ liệu ra nước ngoài.
- **Lỗ hổng cụ thể:**
  1. **Thiếu Luật Các Tổ chức Tín dụng số 32/2024/QH15** (luật khung cao nhất của ngành ngân hàng đang có hiệu lực tại 12/2026):
     - **Điều 13 (Bảo mật thông tin):** TCTD phải bảo đảm bí mật thông tin liên quan đến tài khoản, tiền gửi, tài sản gửi, các giao dịch của khách hàng — là cơ sở luật định trực tiếp lý giải vì sao dùng API LLM miễn phí có lưu prompt là bất hợp pháp trong môi trường ngân hàng thật.
     - **Điều 101 (Xét duyệt cấp tín dụng):** Yêu cầu tổ chức xét duyệt cấp tín dụng theo nguyên tắc phân định trách nhiệm giữa khâu thẩm định và quyết định cấp tín dụng — là neo pháp lý trực tiếp cho việc CashCompass dừng ở tư vấn/chuẩn bị hồ sơ (Stages 2–5) và không tự quyết định cấp tín dụng.
     - **Điều 102(2)–(3) (Yêu cầu đối với khoản vay giá trị nhỏ):** Dù Thông tư 29/2026 nâng ngưỡng miễn *phương án sử dụng vốn khả thi* lên ≤ 400 triệu VND tại TCTD (≤ 200 triệu VND tại QTDND), khách hàng **vẫn bắt buộc cung cấp thông tin tối thiểu chứng minh mục đích sử dụng vốn hợp pháp và khả năng tài chính để trả nợ**.
  2. **Thiếu Thông tư 31/2024/TT-NHNN** quy định về phân loại tài sản có và nguyên tắc **lây lan nhóm nợ chéo CIC** giữa các TCTD — đây là căn cứ pháp lý trực tiếp cho điều kiện bắt buộc kiểm tra CIC sống trước khi cấp tín dụng (`A-06`).
  3. **Thiếu thủ tục Hồ sơ Đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài (DPIA/TIA nộp Cục A05 — Bộ Công an) theo Luật 91/2025/QH15 & NĐ 356/2025/ND-CP:** Với 50 Hộ kinh doanh (HKD), hồ sơ tài chính gắn trực tiếp với cá nhân chủ hộ (Dữ liệu cá nhân nhạy cảm). Ngay cả khi che tên/MST/STK, tổ hợp ngành nghề + tỉnh thành + doanh thu chính xác + ngày và giá trị hóa đơn vẫn đóng vai trò *quasi-identifiers* có thể tái định danh chủ hộ. Do đó, việc gửi dữ liệu sang API LLM đặt máy chủ ở nước ngoài (Gemini, Anthropic, OpenAI) cấu thành chuyển dữ liệu cá nhân ra nước ngoài và bắt buộc lập hồ sơ **DPIA/TIA nộp Cục A05 (Bộ Công an)**, trừ khi vận hành LLM trên VPC đặt tại Việt Nam hoặc on-premise trong ngân hàng.
  4. **Chưa tách bạch 2 tầng đồng ý CIC & sắc thái NĐ 70/2025:**
     - Tại dòng `104/VBHN-NHNN`, cần tách rõ **Tầng 1 (Gate C1 — Đồng ý điện tử trong ứng dụng)** và **Tầng 2 (Gate C2 — Văn bản/e-KYC ủy quyền tra cứu CIC `uy_quyen_cic` có chữ ký hợp pháp trước khi truy vấn CIC thật ở Stage 6)** vì đồng ý trong ứng dụng không thay thế được giấy ủy quyền tra cứu CIC theo luật định.
     - Tại §3.1 (NQ 198/2025 & NĐ 70/2025/ND-CP + TT 32/2025/TT-BTC), cần lưu ý HKD có doanh thu **< 1 tỷ VND** không thuộc diện bắt buộc xuất HĐĐT khởi tạo từ máy tính tiền, tạo khoảng loại trừ phân khúc đối với các sản phẩm số yêu cầu bắt buộc có HĐĐT.
- **Đề xuất chỉnh sửa cụ thể vào `02_BRD`:**
  - Bổ sung 2 hàng mới vào Bảng §2.4: **Luật Các TCTD số 32/2024/QH15 (Điều 13, 101, 102)** và **Thông tư 31/2024/TT-NHNN (Phân loại nợ & lây lan nhóm nợ CIC)**.
  - Bổ sung vào dòng TT 29/2026: *"miễn phương án sử dụng vốn khả thi với khoản vay ≤ 400 triệu VND nhưng vẫn bắt buộc chứng minh mục đích sử dụng vốn hợp pháp và khả năng trả nợ theo Điều 102(3) Luật TCTD 32/2024"*.
  - Bổ sung vào dòng PDPL 91/2025 & §12.1 (`R3`): yêu cầu **DPIA/TIA nộp Cục A05 (Bộ Công an)** cho mọi endpoint LLM ngoài lãnh thổ Việt Nam, hoặc bắt buộc triển khai trên **VPC tại Việt Nam / on-premise**.
  - Bổ sung vào dòng CIC `104/VBHN-NHNN`: phân tách rõ Gate C1 (Consent trong ứng dụng) và Gate C2 (Ủy quyền CIC ký tay/e-KYC trước Stage 6).

---

### B2. Thiếu quy tắc thu hồi quyền hiển thị (`Monotonic Re-Masking / Revocation`) & cổng chặn cứng `fingerprint_matches` / SLA quá hạn trước khi phê duyệt

- **Vị trí trong `02_BRD` v2.3:** §7.2 (*Operational Controls Embedded in the To-Be Workflow*), §8 (`BR-16`, `BR-17`), §9.2 (`R-25`), §12.2 (*Mandatory User Protections*).
- **Hiện trạng trong `02_BRD`:**
  - §7.2 nêu: *"If data changes prior to sign-off, the reviewer sees `fingerprint_matches = false`"* và *"rejected cases stay permanently hidden from the customer"*.
  - `BR-17` yêu cầu thu thập consent CIC + dữ liệu cá nhân và chặn `HTTP 409` khi nộp duyệt nếu thiếu.
- **Lỗ hổng cụ thể:**
  1. **Lỗ hổng "Ghost Approval" khi hồ sơ trải qua nhiều vòng trình duyệt:** BRD mới quy định hồ sơ bị từ chối lần đầu sẽ bị ẩn, nhưng **chưa quy định kịch bản vòng 2**: nếu hồ sơ từng được duyệt ở vòng `r1` (`advice_visible = true`), sau đó RM nộp bản cập nhật `r2` (do dữ liệu thay đổi hoặc đổi kịch bản) và Reviewer chọn **Từ chối (`Reject`)** hoặc **Yêu cầu sửa (`Request Changes`)**, BRD chưa bắt buộc hệ thống phải **thu hồi/vô hiệu hóa ngay bản duyệt cũ `r1` và đặt lại `advice_visible = false`**. Nếu không có quy tắc này, khách hàng vẫn tiếp tục truy cập được bản tư vấn cũ đã lỗi thời hoặc đã bị Reviewer bác bỏ.
  2. **Thiếu cơ chế thực thi Quyền rút lại sự đồng ý (`Right to Withdraw Consent`) theo Luật 91/2025/QH15:** `BR-17` mới quy định bước *cấp consent trước khi nộp duyệt*, chưa quy định rõ:
     - **Consent tách rời (unbundled consent)** theo từng mục đích (dữ liệu cá nhân vs tra cứu CIC).
     - **Hiệu lực ngay lập tức khi rút lại đồng ý:** Nếu khách hàng rút lại đồng ý (`granted = false`) *sau khi hồ sơ đã được duyệt*, hệ thống phải **lập tức thu hồi quyền hiển thị (`advice_visible = false`)**, khóa báo cáo (`/report`) & bộ hồ sơ (`/documents`) và dừng xử lý AI trên dữ liệu liên quan.
  3. **Thiếu cổng chặn cứng khi dữ liệu trôi (`Stale Snapshot`) hoặc quá hạn thanh toán (`SLA Breach`):** §7.2 hiện mới dừng ở mức Reviewer *"nhìn thấy `fingerprint_matches = false`"*, chưa bắt buộc hệ thống **chặn thao tác phê duyệt (`Pre-Decision Blocking Lock`, HTTP 409)** nếu dữ liệu đầu vào đã thay đổi so với thời điểm nộp HOẶC nếu thời gian chờ duyệt khiến `now + disbursement_days > need_date` (gây nguy cơ giải ngân trễ hạn thanh toán khẩn như `SME1338` chỉ có 2 ngày).
- **Đề xuất chỉnh sửa cụ thể vào `02_BRD`:**
  - Cập nhật §7.2, `BR-16`, `BR-17`, `R-25` và bảng §12.2 với 3 yêu cầu bắt buộc:
    1. **Monotonic Approval Invalidation (Thu hồi hiển thị tức thời):** Mọi quyết định `Reject` mới, bản nộp lại `Superseded` mới, hoặc hành động khách hàng rút lại đồng ý (`Consent Withdrawn`) đều **lập tức thu hồi quyền xem bản duyệt trước đó (`advice_visible → false`)** và khóa toàn bộ màn hình báo cáo/hồ sơ của SME.
    2. **Pre-Decision Blocking Lock:** Chặn cứng thao tác `Approve` (HTTP 409) khi `fingerprint_matches = false` (dữ liệu gốc đã trôi) hoặc khi `now + disbursement_days > need_date` (cảnh báo SLA quá hạn thanh toán), buộc RM tính lại và xác nhận trước khi Reviewer ký duyệt.
    3. **Unbundled Consent & Right-to-Withdraw:** Cho phép cấp và thu hồi độc lập từng loại consent (`customer_data`, `cic`) theo đúng Luật 91/2025/QH15.

---

### B3. Thiếu yêu cầu đóng băng Kịch bản What-If đã xác nhận với khách hàng vào gói trình duyệt Maker–Checker

- **Vị trí trong `02_BRD` v2.3:** §7.2 (*Frozen Advisory Snapshot*), §8 (`BR-15` và `BR-16`), §9.4 (Case `SME1091`).
- **Hiện trạng trong `02_BRD`:**
  - `BR-15` quy định chức năng chạy mô phỏng What-If (trễ thu tiền, sụt giảm nguồn thu, gia hạn nhà cung cấp, thu sớm, góp vốn chủ).
  - `BR-16` & §7.2 quy định đóng băng snapshot gửi Reviewer phê duyệt.
- **Lỗ hổng cụ thể:**
  - BRD chưa quy định mối liên kết nghiệp vụ giữa `BR-15` và `BR-16`: khi RM trao đổi với chủ DN và xác nhận một kịch bản sát thực tế hơn dữ liệu gốc (ví dụ: `SME1091` xác nhận chuỗi siêu thị trễ thanh toán +2 tuần khiến nhu cầu tăng từ `4,04 tỷ` lên `8,001 tỷ VND` và chuyển quyết định từ `FINANCE` sang `PARTIAL_PLUS_OWNER`, hoặc nhà cung cấp đồng ý gia hạn +30 ngày), BRD **chưa có yêu cầu cho phép RM chọn và đóng băng kịch bản What-If đã xác nhận (`Scenario-Pinned Snapshot`)** để trình Reviewer phê duyệt.
  - Hệ quả nếu bỏ trống yêu cầu này: các phần thiết kế sau (`04`, `05`, `07`, `09`) sẽ chỉ đóng băng kịch bản gốc (`adjustments = None`), khiến toàn bộ công sức chạy What-If với khách hàng bị tách rời khỏi báo cáo phê duyệt chính thức.
- **Đề xuất chỉnh sửa cụ thể vào `02_BRD`:**
  - Bổ sung vào `BR-15`, `BR-16` và §7.2: cho phép RM lựa chọn trình duyệt **Kịch bản Gốc (`Base`) HOẶC Kịch bản What-If đã xác nhận với khách hàng (`Scenario-Pinned Review Snapshot`)**; toàn bộ tham số điều chỉnh (`adjustments`) và ghi chú xác nhận phải được băm chung vào `SHA-256 input_fingerprint` và hiển thị rõ ràng cho Reviewer lẫn trên Báo cáo khách hàng sau duyệt.

---

### B4. Điểm mù tín dụng với 20 HKD `PERSISTENT_GAP` (`SME1301..1328`) & Thiếu quy tắc gộp chứng từ khi ghép 2 sản phẩm tín dụng

- **Vị trí trong `02_BRD` v2.3:** §2.5, §3.1, §8 (`BR-09`, `BR-13`), §9.2 (`R-18`, `R-19`), §9.3, §11 (`A-01`), §12.1 (`R6`).
- **Hiện trạng trong `02_BRD`:**
  - `R-19` chỉ chặn cho vay (`DO_NOT_BORROW_STRUCTURAL`) khi đồng thời thỏa `Gross margin < OpEx ratio − 0.5pp` VÀ `Need > 1 tháng OpEx` (bắt 25 case lỗ cấu trúc như `SME0007`).
  - `R-18` & `BR-09` quy định ngưỡng bao phủ `≥ 70%` (`FINANCE` / `USE_EXISTING_LIMIT`) và `45%–70%` (`PARTIAL_PLUS_OWNER`), còn `BR-13` yêu cầu sinh checklist hồ sơ theo sản phẩm đề xuất.
  - `R6` (§12.1) mới nhắc thoáng cụm *"persistent-gap flag"* và `A-01` nhắc giả định tái tục nợ cũ (`DQ11`), chưa nâng thành quy tắc nghiệp vụ ràng buộc.
- **Lỗ hổng cụ thể:**
  1. **Điểm mù 20 HKD thâm hụt dai dẳng (`PERSISTENT_GAP`, `recovery_week = None`):** Đối chiếu trực tiếp trên toàn bộ 1.350 hồ sơ trong `working_capital.sqlite` cho thấy có đúng **20 hồ sơ được đề xuất `FINANCE → P-VPB-HKD` (100% đều là HKD: `SME1301..SME1328`)** vượt qua được `R-19` do `GM > OpEx`, nhưng **số dư dòng tiền không bao giờ hồi phục về trên mức đệm trong suốt 26 tuần (`recovery_week = None`)** và mang dư nợ hiện hữu lớn (ví dụ `SME1301` vay `1,474 tỷ VND` trên nền dư nợ cũ `5,56 tỷ VND` = **`3,3×` doanh thu năm**, làm số dư cuối tuần 26 sau vay âm sâu hơn `-274 triệu` so với `-178 triệu` nếu không vay). Cụ thể trong 20 HKD này gồm **`17` case không có nguồn thu tự thanh toán trong 26 tuần (`horizon_end`)** và **`3` case nông nghiệp (`SME1322`, `SME1327`, `SME1328`) có nguồn trả nợ mùa vụ (`harvest`, `08/04/2027`)**. Việc `02_BRD` chưa quy định một **cổng kiểm soát tín dụng bắt buộc** cho nhóm này là điểm yếu lớn trước giám khảo thẩm định tín dụng.
  2. **Thiếu quy tắc gộp danh mục hồ sơ khi ghép 2 sản phẩm tín dụng (`Multi-Facility Residual Stacking`):** Khi sản phẩm chính đáp ứng `70%–99,9%` nhu cầu, cơ chế đề xuất có thể ghép thêm sản phẩm thứ 2 cho phần thiếu còn lại (ví dụ kịch bản `SME1091 +1w`: ghép `P-VPB-FACT` `4,415 tỷ` + `P-VPB-LIMIT` `134 triệu` + vốn chủ `1,469 tỷ`). Tuy nhiên `R-18` & `BR-09` chưa ghi rõ cơ chế ghép sản phẩm thứ 2 (cùng kiểm soát tổng dư nợ hợp nhất), và **`BR-13` chưa bắt buộc sinh danh mục chứng từ hợp nhất (merged checklist) cho TẤT CẢ sản phẩm được ghép** thay vì chỉ sản phẩm chính.
  3. **Cần tách bạch rõ bối cảnh BCTC của HKD giữa `[Market]` và `[Data]`:** §3.1 & §V nhấn mạnh HKD không có BCTC kiểm toán (đúng với thị trường thực tế `[Market]`), trong khi tại dữ liệu sandbox (`[Data]`) có **40/50 (80%) HKD (gồm cả `SME1338`) mang trạng thái `bctc = 'co_san'`** và **50/50 đạt kiểm tra `DQ06` (`70%–115%`)**. Cần ghi chú rõ ranh giới `[Market]` vs `[Data]` để không bị bắt bẻ khi giám khảo kiểm tra trực tiếp SQLite.
- **Đề xuất chỉnh sửa cụ thể vào `02_BRD`:**
  - Bổ sung **Quy tắc kiểm soát `PERSISTENT_GAP` & Tái tục nợ cũ (`DQ11`)** vào `BR-09` / `R-19` (hoặc thêm `R-19b`): với mọi hồ sơ vay có `recovery_week = None` (20 HKD: 17 `horizon_end` + 3 `harvest`) hoặc tỷ lệ dư nợ cũ/doanh thu cao, bắt buộc gắn cờ kiểm duyệt nâng cao (`CONDITIONAL_TERM_OUT_CHECK`), yêu cầu RM xác minh lịch trả gốc/khả năng tái tục hạn mức cũ (`A-01`) và nguồn trả nợ sau tuần 26 (hoặc đề xuất cơ cấu kỳ hạn dài hơn) trước khi trình duyệt.
  - Bổ sung vào `R-18` & `BR-13`: mô tả rõ quy tắc **ghép sản phẩm thứ 2 (`residual stacking`)** khi bao phủ `70%–99,9%`, kiểm tra tổng dư nợ hợp nhất, và **bắt buộc hợp nhất checklist chứng từ + điều kiện cấp tín dụng của cả 2 sản phẩm** trên Screen 6.
  - Ghi chú tách bạch `[Market]` vs `[Data]` đối với trường `bctc` của 50 HKD tại §2.5 / §3.1.

---

### B5. 3 khe hở yêu cầu AI Guardrails & Tường bảo mật Tiền Phê duyệt (`Pre-Approval`)

- **Vị trí trong `02_BRD` v2.3:** §8 (`BR-14`, `BR-18`), §9.2 (`R-24`), §12.1 (`R1–R4`), §12.2 (*Mandatory User Protections*).
- **Hiện trạng trong `02_BRD`:**
  - `BR-14`, `R-24`, `R1–R3` yêu cầu: 8 công cụ chỉ đọc gắn 1 case, `verify_numbers()`, chặn ngôn ngữ duyệt vay, chặn injection trước LLM, che PII (`mask_text/mask_obj`), tối đa 1 lần retry rồi fallback tất định.
  - `BR-16` & §12.2 yêu cầu SME không được thấy tư vấn trước khi Reviewer phê duyệt (`advice = null`).
- **Lỗ hổng cụ thể:**
  1. **Chưa yêu cầu quét Injection đa lượt (`Multi-Turn History`) & thứ tự bắt buộc Che PII trước khi kiểm tra Injection:**
     - `R2` chỉ yêu cầu chặn prompt injection trên đầu vào mà chưa quy định bắt buộc **quét toàn bộ lịch sử hội thoại (`multi-turn history`)** gửi lên LLM (tránh kỹ thuật tấn công chèn chỉ thị độc hại ở lượt chat trước rồi kích hoạt ở lượt sau).
     - Chưa quy định thứ tự bắt buộc **Che PII TRƯỚC → Kiểm tra Injection SAU** để đảm bảo bản ghi log từ chối (`ai_chat_refused`) không bao giờ lưu trữ dữ liệu PII chưa che.
     - Tại `BR-18` / `R3`, cần nêu rõ yêu cầu **mở rộng bộ nhận diện PII cho môi trường ngân hàng thật** (MST doanh nghiệp 10/13 chữ số, số tài khoản ngân hàng thương mại VN, CCCD/CMND chủ HKD) thay vì chỉ mẫu dữ liệu tổng hợp.
  2. **Chưa tách bạch "Số giả định người dùng tự nhập" khỏi "Tập số Engine đã xác thực" (`R-24` / `R1`):**
     - Để hỗ trợ chat What-If (ví dụ người dùng gõ *"nếu doanh thu giảm 20%"*), nếu bộ kiểm chứng số (`verify_numbers`) cho phép số từ tin nhắn người dùng đi vào cùng tập số hợp lệ, người dùng hoặc kẻ tấn công có thể nhập con số bịa đặt (vd *"vay 9,99 tỷ lãi suất 3%"*) và LLM có thể lặp lại con số đó như đề xuất tư vấn mà vẫn vượt qua bộ kiểm chứng. BRD cần yêu cầu rõ **cách ly số liệu do người dùng tự nhập (chỉ dùng làm tham số truyền vào công cụ What-If, tuyệt đối không đưa vào tập số xác thực cho kết luận tư vấn)**.
  3. **Chưa khóa cứng 2 điểm rò rỉ ở ranh giới Tiền Phê duyệt (`Pre-Approval`) & Toàn vẹn `narrative`:**
     - **Rò rỉ tư vấn Pre-Approval:** Cần quy định rõ khi SME chưa được duyệt (`advice_visible = false`), hệ thống không chỉ đặt `advice = null` mà còn phải: (a) ẩn luôn mọi dấu vết tính lợi ích tín dụng (`trace.benefit`) và lược bỏ các trường định hướng vay (nhóm CIC, nợ quá hạn, hạn mức còn dư, TSĐB, mã `pain_points` tín dụng) khỏi công cụ AI dành cho SME chưa duyệt; (b) áp dụng **bộ lọc chặn LLM gợi ý sản phẩm/khuyên vay bằng lời ở CẢ chế độ Live LLM lẫn Offline**.
     - **Toàn vẹn nội dung `narrative` khi nộp duyệt:** Cần bổ sung yêu cầu **xác thực lại phía server (`Server-Side Narrative Verification`)** đối với nội dung AI narrative đính kèm lúc RM nộp duyệt (kiểm tra lại `verify_numbers()`, `approval_violations()`, khớp `prompt_hash` và `input_fingerprint`) — tuyệt đối không tin và đóng băng nguyên văn JSON gửi từ trình duyệt client.
- **Đề xuất chỉnh sửa cụ thể vào `02_BRD`:**
  - Cập nhật `BR-14`, `BR-18`, `R-24` và bảng `R1–R4` (§12.1) để quy định rõ 4 yêu cầu:
    1. Thứ tự bắt buộc **PII Masking (chuẩn MST 10/13 số, STK, CCCD VN) → Multi-Turn History Injection Scan**.
    2. **Cách ly số người dùng nhập (User Hypothetical Quarantine)** khỏi tập số đã kiểm chứng của Deterministic Engine.
    3. **Khóa cứng Pre-Approval SME:** Ẩn cả `trace.benefit`, thu gọn dữ liệu trả về của công cụ tổng quan pre-approval, và áp dụng bộ lọc chặn tư vấn sản phẩm bằng lời trên cả Live LLM và Offline mode.
    4. **Server-Side Narrative Verification:** Xác thực lại toàn vẹn narrative và chữ ký prompt/fingerprint tại server trước khi đóng băng snapshot trình duyệt.
