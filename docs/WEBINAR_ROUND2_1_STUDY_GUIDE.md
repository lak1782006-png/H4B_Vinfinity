# Tài liệu Học tập & Bám sát Vòng 2 — Hack4Biz Webinar #3 (Round 2 #1)

> **Mục đích tài liệu:** Tổng hợp toàn bộ nội dung cốt lõi từ Video Webinar và tài liệu Q&A chính thức của BTC Hack4Biz 2026, đồng thời đối chiếu trực tiếp thành Action Checklist bám sát cho dự án **CashCompass** (*Team VINfinity — Topic 1: AI Working Capital Financing Agent, VPBank*).
>
> **Lưu ý:** Tài liệu này được lưu độc lập tại `docs/WEBINAR_ROUND2_1_STUDY_GUIDE.md`; không làm thay đổi các file quản trị theo lệnh `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`.

---

## Metadata & Nguồn tài liệu

- **Sự kiện:** `HACK4BIZ COMPETITION 2026 · WEBINAR #3` — *Hành trang chinh phục Vòng 2: Từ bài toán kinh doanh đến một MVP kiểm chứng được* (19:00–21:30, Thứ Ba 08/12/2026 — Online).
- **Diễn giả chính:** **Nghiêm Minh Phương (Ryan Nghiêm)** — CTO, Wealify (>15 năm kinh nghiệm: Developer → Team Lead → Engineering Manager → CTO; chuyên phỏng vấn và xây dựng sản phẩm công nghệ/fintech).
- **Platform Partner Onboarding (cuối webinar):** **BuildToLaunch (B2L)** — Ms. Tran (Julley) Thai & Ms. Dung Hoang (`https://buildtolaunch.org/hack4biz`).
- **Tệp nguồn lưu cục bộ (local, thuộc thư mục `.gitignore`):**
  - Video ghi hình đầy đủ (`184.0 MB`, thời lượng `02:17:03.56`): [WEBINAR_ROUND_2_1_RECORDING.mp4](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_1/WEBINAR_ROUND_2_1_RECORDING.mp4) (Google Drive ID: `1MVE_xE23awhDbnCH6EDKaD_xfA3rFY_o`)
  - Tài liệu Q&A chính thức (`77.2 KB`, 3 trang): [Hack4Biz_Webinar_Round_2_1_QA.pdf](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_1/Hack4Biz_Webinar_Round_2_1_QA.pdf) (Google Drive ID: `1NcW_JwLdv66Qp52NNPBouJX1XFRTjvw1`)
- **Tài liệu định hướng dự án đối chiếu:** [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md)

---

## Phần 1 — Nội dung cốt lõi từ Video Webinar #3

### Agenda chương trình
1. **Phần 1 (15 phút):** Business Problem Analysis & Product Planning — *Chọn đúng vấn đề, đặt đúng mục tiêu, rồi mới nghĩ tới tính năng.*
2. **Phần 2 (15 phút):** Solution Design & MVP Development — *Thiết kế đánh vào nguyên nhân gốc, brainstorm cùng AI, làm theo nhịp Scrum.*
3. **Phần 3 (15 phút):** MVP Validation & Business Value — *Chứng minh MVP chạy đúng, an toàn và tạo ra giá trị đo được.*
4. **Phần 4 (15 phút):** Q&A với Guest Speaker.
5. **Bonus:** Mindset & Career Path — *Định hướng nghề nghiệp: hành trình 15 năm và mindset tạo khác biệt.*
6. **Onboarding cuối buổi:** Hướng dẫn sử dụng nền tảng **BuildToLaunch (B2L)** cho Vòng 2.

---

### 1.1. Business Problem Analysis & Product Planning

#### Đọc đề như một Product Owner (4 câu hỏi / 5W1H)
1. **Ai đang đau?** Phân biệt rõ người dùng chính, người dùng phụ, nhân viên vận hành và bên quản lý — mỗi nhóm cần gì?
2. **Đau ở đâu?** Vẽ hành trình hiện tại theo từng bước; đánh dấu bước nào tốn công, chậm, dễ sai.
3. **Đau bao nhiêu?** Lượng hóa bằng số liệu trong đề, ghi rõ nguồn và phép tính (VD: `8.400 cuộc gọi × 6 phút` để ra giờ tổng đài/tháng).
4. **Vì sao chọn cái này?** So sánh với 1–2 vấn đề khác và giải thích vì sao bỏ chúng (dựa trên tác động, độ khả thi, phụ thuộc).

> **Quy tắc vàng:** *"Chọn một vấn đề và giải quyết tận gốc, thay vì sửa mọi thứ một chút."*
> **Về bằng chứng:** Tự nêu rõ giới hạn của số liệu (VD: mẫu nhỏ, một chi nhánh, một tuần) và dùng ngôn ngữ thận trọng như *"có liên quan"* thay vì khẳng định tuyệt đối *"sẽ tiết kiệm được"*.

#### Case study xuyên suốt Workshop: *"Tiền đã bị trừ, người nhận vẫn chưa nhận"*
- **Bối cảnh:** 23h, anh Minh (chủ shop online) chuyển 20 triệu cho nhà cung cấp; tài khoản đã bị trừ tiền nhưng 30 phút sau bên nhận vẫn chưa nhận được. Gọi tổng đài được hẹn `3–5 ngày` làm việc, cứ 2 hôm lại gọi tiếp để hỏi.
- **Số liệu giả định trong case:** `12.000` cuộc gọi/tháng về chuyển khoản chưa đến; `70%` trong số đó (~`8.400` cuộc gọi) chỉ để hỏi trạng thái; trung bình `6 phút`/cuộc gọi; khách chờ `3–5 ngày` và không biết giao dịch đang ở bước nào.
- **Bài học tìm nguyên nhân gốc (A/B/C/D):**
  - *A:* Tổng đài thiếu người | *B:* Hệ thống chuyển khoản đôi khi bị treo | *C:* Khách không thấy trạng thái và thời gian xử lý | *D:* Nhân viên trả lời chưa nhất quán.
  - **Giải đáp của diễn giả:** Xét kỹ thuật ngân hàng nhiều tầng nhiều phòng ban, **B** là nguyên nhân sâu xa nhưng **không thể sửa trong vài tuần/2 tháng** vì đụng hạ tầng, nhiều hệ thống và ban bệ cross-team. Trong phạm vi đề thi MVP (`2–8 tuần`), **C (Khách không thấy trạng thái và thời gian xử lý)** là nguyên nhân gốc *khả thi để giải quyết ngay trong 2 tuần*, vừa giải tỏa bức xúc cho khách hàng vừa giảm tải ~`70%` cuộc gọi hỏi trạng thái.

#### Product Goal — *"Viết kết quả mong muốn, không viết tính năng"*
- **Cách viết chưa tốt (viết tính năng):** *"Xây dựng chatbot AI trả lời khách về giao dịch chuyển khoản lỗi."* → Không nói ai được lợi, lợi gì, đo thế nào; nếu chatbot không phải cách tốt nhất thì cả mục tiêu phải viết lại.
- **Cách viết tốt (viết kết quả):** *"Khách có giao dịch chưa đến tự biết trạng thái và thời gian xử lý mà không cần gọi tổng đài; cuộc gọi hỏi trạng thái giảm từ `8.400` xuống `≤ 5.000`/tháng trong pilot."* → Có người dùng, có kết quả, có ngưỡng đo; giải pháp nằm ở backlog, không nằm trong mục tiêu.
- **Bắt buộc kèm theo:** Ít nhất `1 giả định quan trọng` và cách kiểm chứng sớm (VD: *"Phần lớn cuộc gọi chỉ để hỏi trạng thái" → Sprint 1 nghe lại và phân loại 100 cuộc gọi gần nhất*).

#### Từ bài toán đến Product Backlog — User Story & Tiêu chí INVEST
- **Template User Story:** `Là [vai trò], tôi muốn [làm gì] để [đạt giá trị gì].`
- **Acceptance Criteria (AC) theo chuẩn `Given / When / Then`:**
  - *Ví dụ:* `Given` giao dịch đã trừ tiền nhưng người nhận chưa nhận được sau 15 phút / `When` khách mở chi tiết giao dịch / `Then` thấy trạng thái, bước đang xử lý, thời gian dự kiến và nút tạo yêu cầu tra soát.
- **Kiểm tra nhanh theo INVEST:**
  - **I**ndependent (độc lập)
  - **N**egotiable (còn bàn được phạm vi)
  - **V**aluable (có giá trị cho người dùng)
  - **E**stimable (ước lượng được công sức)
  - **S**mall (vừa trong 1 Sprint — không kéo 2–3 Sprint; phải chừa `20–30%` buffer, VD cam kết `8/10` man-days)
  - **T**estable (QA kiểm thử được, không mơ hồ)

#### Phạm vi MVP — Ma trận Ưu tiên 2×2 (Giá trị × Công sức) & 4 Nguyên tắc
| Giá trị \ Công sức | Công sức thấp | Công sức cao |
|---|---|---|
| **Giá trị cao** | **Làm ngay** (Lõi của MVP) | **Cắt nhỏ, làm phần lõi** (Giữ luồng chính, bỏ phần phụ) |
| **Giá trị thấp** | **Làm nếu còn thời gian** (Không để chiếm chỗ lõi) | **Hoãn sau MVP** (Ghi rõ lý do hoãn) |

**4 nguyên tắc đóng khung MVP:**
1. Luồng end-to-end nhỏ nhất chứng minh được giá trị.
2. Chạy thật với dữ liệu giả lập, không chỉ là màn hình tĩnh.
3. Mỗi tính năng hoãn phải ghi rõ lý do (nguồn lực, phụ thuộc, phê duyệt).
4. *"Thà ít tính năng mà chạy ổn, còn hơn nhiều tính năng dở dang."*

---

### 1.2. Solution Design & MVP Development

#### Thiết kế giải pháp: Từ As-is đến To-be (4 bước)
1. **Vẽ As-is:** Từng bước hiện tại, ai làm, mất bao lâu, lỗi ở đâu.
2. **Tìm nguyên nhân gốc:** Hỏi *"vì sao"* đến khi chạm thứ có thể thay đổi trong phạm vi dự án.
3. **Thiết kế To-be:** Bỏ bước thừa, chuyển bước kiểm tra lên sớm hơn, tự động hóa chỗ lặp.
4. **Nói rõ khác biệt:** Lập bảng so sánh hiện tại vs sau thiết kế, chỉ rõ ai được lợi gì.

#### Brainstorm cùng AI — *"Dùng AI để phản biện, không phải để làm thay"*
- **Trong bước tìm giải pháp:**
  - *Đưa đủ bối cảnh:* đề bài, persona, số liệu, ràng buộc (tránh prompt thiếu context rồi đánh giá AI kém).
  - *Mở rộng:* xin 5–10 hướng giải quyết, kể cả hướng chỉ thay đổi quy trình mà chưa cần AI/code phức tạp.
  - *Phản biện:* nhờ AI đóng vai khách hàng khó tính, nhân viên vận hành, giám khảo; tự đặt 5–10 câu hỏi phản biện.
  - *Đội tự quyết:* chấm theo tác động, khả thi, chi phí và ghi lý do; tránh *"vẽ lại bánh xe"*, nên research xem thị trường/thế giới đã giải quyết bài toán tương tự như thế nào.
- **Trong cách vận hành các vòng:** Bóc tách đề (nộp gì, tiêu chí nào nặng điểm); Chia việc theo ngày cho PO, BA, Dev, QA; Chạy giám khảo giả lập (chấm theo tiêu chí và đặt 10 câu hỏi khó); Rà nhất quán xem `BRD, backlog, API spec, test case` có bị lệch nhau không.
- **Nguyên tắc bắt buộc:** *"AI gợi ý, đội quyết định và chịu trách nhiệm — kiểm chứng mọi số liệu AI đưa ra — không đưa dữ liệu thật vào công cụ AI."*

#### Kế hoạch 2 tuần theo Scrum — 2 Sprint, mỗi Sprint có 1 bản chạy được
- **Sprint 1 (Tuần 1):**
  - Phân tích đề, chốt Product Goal, backlog, phạm vi MVP.
  - Viết `BRD`, flow `As-is / To-be`, wireframe, sequence diagram, API spec và **Yêu cầu phi chức năng (NFR)** — *phần các đội rất hay thiếu!*
  - Dựng khung code chạy được luồng chính.
  - Gom câu hỏi về đề bài và làm rõ sớm với BTC/mentor.
- **Sprint 2 (Tuần 2):**
  - Hoàn thiện MVP, xử lý ca ngoại lệ, **test bảo mật và hiệu năng**.
  - Test chức năng và test với người dùng thật (5–10 người đóng vai).
  - Đồng bộ toàn bộ tài liệu với code thực tế.
  - Khóa code trước hạn, quay video demo, viết `README`.
- **Phân vai trong team:**
  - **PM:** giữ nhịp làm việc, quản lý rủi ro, bám hạn chót.
  - **PO:** quản lý backlog, sắp xếp ưu tiên, nghiệm thu story.
  - **BA:** BRD, flow, use case, user story + AC.
  - **Dev:** Code, API, demo — nhưng không chỉ code thuần mà cần hiểu business value, chủ động đóng góp về bảo mật và góp ý user story.
  - **QA:** Test case, kịch bản test với người dùng.

#### Công cụ dựng MVP nhanh được gợi ý
- **Thiết kế & tài liệu:** `Figma` (wireframe); `draw.io`, `Mermaid`, `PlantUML` (flow / sequence diagram).
- **API:** `OpenAPI / Swagger` (viết spec), `Postman` (test và chia sẻ collection).
- **AI coding:** `Spec Kit` (đặc tả trước, code sau), `Superpowers` (plan / TDD / code review).
- **Giao diện nhanh:** `Streamlit`, `Gradio` (demo nhanh); `Next.js` / `React` (nếu đội mạnh FE).
- **Quản lý:** `GitHub Projects` hoặc `Jira` cho backlog; `GitHub` cho code, issue, review.
- **Lưu ý bảo mật:** Không đưa dữ liệu thật của khách hàng vào công cụ bên ngoài; luôn dùng dữ liệu giả lập cho demo.

---

### 1.3. MVP Validation & Business Value

#### Kiểm thử phần mềm và Kiểm thử với người dùng
- **Kiểm thử phần mềm:**
  - Viết test case cho từng AC (`Given/When/Then`).
  - Test API đầy đủ các ca: đúng, sai, thiếu dữ liệu, quá hạn.
  - Chạy regression test mỗi khi sửa code.
  - Kiểm thử trên cả điện thoại và máy tính.
- **Kiểm thử với người dùng (User Testing):**
  - Dùng kịch bản thật với `5–10` người đóng vai khách hàng / nhân viên.
  - Đo lường bằng số: thời gian hoàn thành, số bước, số lần phải hỏi lại.
  - Thử các **ca khó / edge cases thực chiến** được diễn giả nhấn mạnh: nhập sai mã, mạng chập chờn, bỏ dở giữa chừng, duplicate click / double-spend (bấm nút 2 lần gây trừ tiền kép), mismatch ký tự đặc biệt ở tên tài khoản ngân hàng, tài khoản người nhận bị khóa, webhook/event đóng tra soát khi tiền đã về giữa chừng.
  - Ghi lại mọi phản hồi về chỗ khó hiểu hoặc bước thừa.
  - **Cách báo cáo thuyết phục:** *"8/10 người tự tìm được trạng thái giao dịch trong 1 phút, 0 lỗi nghiêm trọng"* thay vì nói chung chung *"sản phẩm hoạt động tốt"*.

#### Điểm cộng lớn từ giám khảo — 6 nhóm Yêu cầu phi chức năng (NFR)
> *"Không chỉ chạy được, mà chạy tốt và an toàn."*
> Cách thể hiện đúng trong bài nộp: Liệt kê NFR **có ngưỡng đo** trong BRD → Đưa vào backlog ngay từ Sprint 1 → Có test hoặc số liệu chứng minh.

1. **Bảo mật:** Bảo vệ dữ liệu cá nhân (PII); phân quyền chặt (CSKH chỉ xem đúng tập khách hàng/chi nhánh mình quản lý; chống IDOR kiểu đổi transaction ID trên URL để xem giao dịch người khác); kiểm tra đầu vào; **không commit key/secret lên GitHub**; **nếu có AI thì phải tính đến prompt injection**.
2. **Trải nghiệm (UX):** Ít bước thao tác, thông báo lỗi dễ hiểu, dùng tốt trên điện thoại, người lớn tuổi hoặc người ít rành công nghệ vẫn dùng được.
3. **Hiệu năng:** Thời gian phản hồi phải có ngưỡng rõ ràng (VD: `dưới 2 giây cho 95% yêu cầu`).
4. **Giới hạn (Quota & Rate Limit):** Số người dùng đồng thời, giới hạn tần suất gọi API (rate limit chống bot/DDoS), giới hạn dung lượng file tải lên.
5. **Độ tin cậy:** Hệ thống ngoài lỗi thì xử lý thế nào, có `retry` không, có chống xử lý trùng (`idempotency` — tránh rút/chuyển 500M bị nhân đôi thành 2×500M) không.
6. **Vận hành (Observability & Audit):** Có log và audit trail để biết lỗi xảy ra ở đâu mà không phải yêu cầu khách quay màn hình gửi lại; có cách theo dõi khi chạy pilot.

#### Khung Demo sản phẩm (Gợi ý cho 5 phút) — *"Kể một câu chuyện, không đọc tính năng"*
- `0:00–0:30` **Vấn đề:** Ai đang gặp khó khăn gì, nêu bằng một con số cụ thể.
- `0:30–3:00` **Luồng chạy thật:** Chạy một luồng chính từ đầu đến cuối, **bắt buộc kèm ít nhất 1 ca ngoại lệ**.
- `3:00–4:00` **Giá trị:** KPI kỳ vọng và kết quả test đã đo được.
- `4:00–5:00` **Kiến trúc & bước tiếp:** Sơ đồ ngắn, giới hạn hiện tại, hướng phát triển.
- **Mẹo thực thi:** Dữ liệu giả lập nhưng sát thực tế; có thể quay sẵn và cắt gọn hoặc tách bước chủ động để tránh sự cố mạng/API; canh đúng thời lượng (nhờ người ngoài đội xem thử trước).

#### Một KPI tốt phải có đủ 5 thành phần + Guardrail
1. **Chỉ số:** Đo kết quả kinh doanh/trải nghiệm, không đo hoạt động thuần túy.
2. **Baseline:** Số liệu gốc từ đề bài hoặc khảo sát thực tế.
3. **Target:** Mục tiêu có lý do/cơ sở, không chọn cho "đẹp số".
4. **Kỳ đo:** Khung thời gian cụ thể (VD: `4 tuần pilot`).
5. **Cách đo:** Log hệ thống, mẫu bấm giờ, hoặc so sánh nhóm đối chứng.

- *Ví dụ chuẩn trong slide:*
  - **KPI chính:** `Cuộc gọi hỏi trạng thái giao dịch mỗi tháng` — Baseline `8.400`, Target `≤ 5.000`, Kỳ đo `4 tuần pilot`, Cách đo `log tổng đài`.
  - **KPI Guardrail (chỉ số bảo vệ không được xấu đi):** `Thời gian xử lý một yêu cầu tra soát` — Baseline `[...] ngày`, Target `Không tăng`, Cách đo `log hệ thống tra soát`.

#### Bài học từ Vòng 1 — *"6 lỗi thường gặp và câu tự hỏi trước khi nộp"*
1. **Goal là tính năng:** *Product Goal của mình có phải là kết quả và có ngưỡng đo chưa?*
2. **Bằng chứng yếu:** *Số liệu có ghi rõ nguồn và tự nêu giới hạn chưa?*
3. **Mặc định sẵn sàng:** *Đã nêu các phụ thuộc, quy trình phê duyệt và điều kiện chạy pilot chưa?*
4. **Test dồn về cuối:** *Test case và NFR có xuất hiện từ Sprint 1 hay để sát ngày mới làm?*
5. **Các phần mâu thuẫn:** *Mục tiêu, backlog, tài liệu (BRD/API), code và KPI có đang kể cùng một câu chuyện không?*
6. **KPI thiếu baseline:** *KPI đã đủ baseline, target có cơ sở và kỳ đo chưa?*
- **Yêu cầu bàn giao kỹ thuật:** *"Người ngoài đội làm theo README là chạy được; repo GitHub để công khai cho giám khảo mở"* (hoặc đảm bảo clean checkout chạy đúng theo hướng dẫn nộp bài của BTC).

---

### 1.4. Bonus Mindset, Career Path & BuildToLaunch Onboarding

#### Định hướng nghề nghiệp & Mindset (Ryan Nghiêm)
- **Lộ trình:** `Developer → Team Lead → Engineering Manager → CTO` (biến bài toán kinh doanh thành chiến lược công nghệ).
- **Chọn môi trường:** Công ty Product giúp đào sâu tối ưu sản phẩm và bảo mật hơn so với làm gia công (outsource).
- **Trước 30 tuổi:** Quan trọng là chọn được người sếp/mentor giỏi để theo học hỏi thay vì so đo chênh lệch lương vài triệu; tận dụng tốt khung giờ `20:00–22:00` mỗi tối để rèn năng lực.
- **Triết lý *"Hãy cư xử như một senior nếu muốn trở thành senior"* (3 trụ cột):**
  1. Dùng tốt thời gian rảnh.
  2. Trách nhiệm cá nhân (đúng hẹn, tự kiểm tra chất lượng trước khi giao, không đổ lỗi).
  3. Hiện diện & dám nhận sai (có mặt khi đội cần, chủ động phản biện bảo mật/US thay vì im lặng code theo, dám nhận lỗi để cải tiến; tham khảo bài viết trên `vietnisfba.com`).

#### Nền tảng quản lý Vòng 2 — BuildToLaunch (B2L)
- **Cổng cuộc thi:** `buildtolaunch.org/hack4biz`.
- **Cấu trúc Org:** Bảng thông báo từ BTC, danh sách Milestones, nút **"Nhờ trợ giúp"** (gửi ticket tới mentor/BTC), và tính năng check-in code tại workshop.
- **Space riêng của từng đội:**
  - Task `List / Board / Timeline`.
  - `Weekly goal & Retro` theo tuần.
  - `Updates feed` cập nhật tiến độ.
  - `Dumper` để lưu trữ/chia sẻ tài liệu và artifacts.
  - Liên kết trực tiếp repository `GitHub`.
- **AI Teammate — Beamy:** Chỉ đóng vai trò đề xuất (suggest task/summary); mọi thay đổi đều do thành viên đội **approve / edit / reject**.

---

## Phần 2 — Tổng hợp đầy đủ Q&A chính thức (PDF 3 trang)

Dưới đây là tổng hợp trọn vẹn 4 câu hỏi và giải đáp chính thức từ **Ryan Nghiêm (CTO, Wealify)** trong tài liệu [Hack4Biz_Webinar_Round_2_1_QA.pdf](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_1/Hack4Biz_Webinar_Round_2_1_QA.pdf):

### Câu 1: Đặt KPI cho đề bài dựa vào đâu? Nếu doanh nghiệp không cung cấp đủ dữ liệu hoặc không tiếp cận được dữ liệu để đặt baseline thì làm sao?
- **Thứ tự ưu tiên khi đặt KPI:**
  1. **Dữ liệu thực tế từ doanh nghiệp:** Luôn là cơ sở quan trọng nhất để thiết lập baseline.
  2. **Benchmark ngành:** Khi thiếu dữ liệu nội bộ, đối chiếu với chuẩn ngành (VD: tỷ lệ mở tài khoản online trung bình ~`40%`, nhóm top đạt ~`70%` → có cơ sở đặt target `55–60%`). Nguồn tham khảo: báo cáo thường niên của các đối thủ, báo cáo ngành, báo cáo của các hãng tư vấn.
- **Cách xử lý khi vẫn thiếu dữ liệu:**
  1. **Ước lượng dựa trên giả định hợp lý:** Ghi rõ giả định và phép tính phía sau con số.
  2. **Dùng chỉ số thay thế (Proxy Metrics):** Đo hành vi dẫn tới kết quả khi chưa đo được trực tiếp kết quả cuối cùng.
  3. **Luôn đặt Guardrail (chỉ số bảo vệ):** Đảm bảo trong lúc tối ưu chỉ số chính thì các chỉ số vận hành quan trọng khác (thời gian xử lý, tỷ lệ lỗi, trải nghiệm) không bị xấu đi.
  4. **Theo dõi & hiệu chỉnh:** Rà soát và tinh chỉnh lại KPI sau `1–2 quý` dựa trên dữ liệu vận hành thực tế.
- **Thông điệp cốt lõi:** *"KPI thuyết phục không phải vì con số lớn, mà vì có baseline, có giả định, có cách đo, và được điều chỉnh theo dữ liệu thật."*

### Câu 2: Em là sinh viên muốn làm Business Analyst (BA) trong tương lai thì nên chuẩn bị những gì?
- **Kiến thức & Kỹ năng:**
  - *Nghiệp vụ chuyên sâu theo 1 domain:* VD thanh toán, cho vay, thương mại điện tử.
  - *Kỹ năng BA cốt lõi:* Khai thác yêu cầu (Requirement Elicitation), vẽ quy trình `As-is / To-be`, viết `User Story + Acceptance Criteria`, soạn `BRD`.
  - *Hiểu biết kỹ thuật đủ để làm việc với Dev:* API hoạt động ra sao, Database lưu những gì, đọc hiểu `Sequence Diagram`, viết `SQL` cơ bản.
- **Kinh nghiệm & Portfolio:** Tích lũy từ thực tập/fresher BA hoặc các vị trí gần nghiệp vụ như vận hành, CSKH, sale. **Chính bài thi Hack4Biz hoàn chỉnh (BRD, flow, backlog, demo)** là portfolio thực chiến giá trị khi đi phỏng vấn.
- **Phương pháp học trong kỷ nguyên AI:** Tự xây dựng bộ skill BA riêng (rule, template, tri thức domain) và dùng AI để brainstorm, phản biện hoặc đóng vai khách hàng phỏng vấn yêu cầu.

### Câu 3: Với ngành Banking/Fintech, việc tiếp cận dữ liệu thực tế từ doanh nghiệp rất khó. Làm sao chứng minh vấn đề đáng giải và tạo ra giá trị thật?
- **3 nhóm nguồn công khai cần khai thác:**
  1. **Số liệu thị trường & ngành:** Báo cáo thường niên các ngân hàng, số liệu công bố của **NHNN (Ngân hàng Nhà nước)** và **NAPAS**, báo chí tài chính – ngân hàng chuyên ngành.
  2. **Đánh giá người dùng trên App Store & Google Play:** Diễn giả nhấn mạnh đây là *"kho nỗi đau thật của khách hàng, rất ít đội tận dụng"* — phản ánh trực tiếp các điểm nghẽn chuyển khoản, tra soát, giải ngân, UX app.
  3. **Văn bản pháp lý & tiêu chuẩn kỹ thuật ngành:** Nắm và trích dẫn đúng để giải thích vì sao quy trình hiện tại phức tạp, điểm nào được phép đơn giản hóa và giải pháp đề xuất có khả thi thật về mặt tuân thủ hay không:
     - **TT 50/2024** (an toàn bảo mật dịch vụ ngân hàng trực tuyến)
     - **TT 09/2020** (an toàn hệ thống thông tin trong hoạt động ngân hàng)
     - **NĐ 85/2016** (bảo đảm an toàn hệ thống thông tin theo cấp độ)
     - **PCI DSS**, **ISO 27001**
- **Nguyên tắc trình bày & sử dụng AI:**
  - Mọi số liệu đều phải **ghi rõ nguồn** và **tự nêu giới hạn của dữ liệu**.
  - AI chỉ dùng để tóm tắt, gợi ý giả thuyết hoặc tổ chức cấu trúc — **tuyệt đối không dùng AI làm nguồn phát sinh số liệu; mọi con số và điều khoản pháp lý phải kiểm chứng lại trực tiếp trên văn bản gốc.**

### Câu 4: Em có background Business và muốn làm Product Owner (PO) thì nên định hướng như thế nào?
- **Tận dụng lợi thế & Bù phần thiếu:** Nền tảng Business giúp nhạy với giá trị kinh doanh, góc nhìn khách hàng và thứ tự ưu tiên; cần bù kiến thức công nghệ "đủ dùng" (cách vận hành app/web, API, DB — không bắt buộc phải tự code).
- **5 năng lực cốt lõi của PO hiện đại:**
  1. Tư duy vấn đề & viết **Product Goal đo được**.
  2. Hiểu và đọc được dữ liệu (`SQL / Excel / dashboard`).
  3. Hiểu tech đủ để thương lượng phạm vi và đánh đổi với team Dev.
  4. Viết backlog chất lượng (`User Story + AC + ưu tiên theo giá trị`).
  5. **Điều phối AI agent & tích hợp công cụ** (Jira, Figma, Sheets, DB, biết tự đóng gói skill tạo PRD).
- **Chiến lược khởi đầu:** Chứng minh năng lực qua một MVP chạy thật; đào sâu 1 ngách như fintech; có thể đi từ `BA / Product Analyst / Product Ops` lên `PO` trong `1–2 năm`.
- **Châm ngôn:** *"Quan trọng là theo ai, không phải vào công ty nào."*

---

## Phần 3 — Bản đồ Bám sát & Action Checklist cho Dự án CashCompass (`H4B_Vinfinity`)

Đối chiếu trực tiếp yêu cầu của Webinar #3 với kế hoạch hiện tại của đội **VINfinity** trong [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md) (*Topic 1 — AI Working Capital Financing Agent, VPBank; Deadline nộp Vòng 2: `23:59 ngày 23/12/2026`*).

### 3.1. Đối chiếu Tiêu chí chấm điểm & Phạm vi MVP (`17` yêu cầu `Must`)
| Nhóm chấm điểm Vòng 2 | Trọng số | Yêu cầu từ Webinar #3 | Ánh xạ vào CashCompass (`H4B_Vinfinity`) |
|---|---|---|---|
| **Business Analysis (BA)** | **30%** | 4 câu hỏi 5W1H, As-is → To-be, Product Goal là kết quả (không phải tính năng), KPI có Baseline + Target + Guardrail, nguồn & giới hạn dữ liệu, văn bản pháp lý + review thực tế | Lượng hóa pain point chuẩn bị hồ sơ/bù đắp thiếu hụt VLĐ SME & thời gian RM kiểm tra hạn mức; gắn với **17 yêu cầu `Must`** (`BR-01..03, 05..10, 12..14, 16..19`); bổ sung trích dẫn **TT 50/2024**, **TT 09/2020**, **NĐ 85/2016**, **ISO 27001** bên cạnh **Luật TCTD 32/2024 Điều 102(1)/(4)** & **TT 39/2016**; cân nhắc thu thập review app VPBank SME trên App Store/Google Play để làm bằng chứng thực địa. |
| **Solution Design** | **25%** | Kiến trúc đánh trúng nguyên nhân gốc khả thi, Sequence/API spec, **6 nhóm NFR có ngưỡng đo**, không mâu thuẫn giữa BRD–API–Code | Thiết kế 4 tầng (`src/core/`, `src/agent/`, `backend/`, `frontend/`); cần **chốt ngay `O-07`** (FastAPI vs Flask tại commit `e872f77`) và cập nhật đồng bộ Sequence Diagram, OpenAPI spec, BRD để tránh lệch giữa tài liệu và code. |
| **MVP Development** | **25%** | Luồng end-to-end chạy thật với dữ liệu giả lập, xử lý ca ngoại lệ, bảo mật (PII, IDOR, prompt injection), độ tin cậy (fallback, idempotency) | `src/core/` đã có 25 rules `R-01..R-25` (`verify_practice_set.py` 50/50 & 684/684, `pytest` 6/6); `src/agent/` có LLM Gateway + `Deterministic Safety Net` + 8 read-only tools + B5 Hardening. Cần kiểm chứng end-to-end trên UI (`frontend/` Theme Kit v1.0) và test đủ 4 ca demo + ca ngoại lệ. |
| **Docs & Presentation** | **20%** | Demo 5 phút kể một câu chuyện + 1 ca ngoại lệ, README chuẩn người ngoài chạy được, báo cáo user test bằng số liệu | Soạn kịch bản demo 5 phút xoay quanh slogan *"Know the gap early. Fund it right, or don't borrow."* trên 4 ca (`SME0009`, `SME1091`, `SME0007`, `SME1338`), tổ chức user test 5–10 lượt có bấm giờ và kiểm tra clean checkout theo `README`. |

---

### 3.2. Thiết kế Product Goal & KPI + Guardrail cho CashCompass (Chuẩn 5 thành phần)
Khi đưa vào BRD và Slide thuyết trình, tránh viết Goal kiểu tính năng (*"Xây chatbot AI tư vấn vốn lưu động"*), mà viết theo **kết quả + ngưỡng đo + giới hạn dữ liệu**:

- **Product Goal gợi ý:** *"Giúp doanh nghiệp SME và cán bộ quan hệ khách hàng (RM) phát hiện sớm thiếu hụt vốn lưu động và xác định đúng phương án/hồ sơ tài trợ hợp lệ ngay trước khi nộp chính thức, rút ngắn thời gian rà soát sơ bộ và đảm bảo 100% quyết định cho vay vẫn thuộc quyền phê duyệt pháp lý của cán bộ ngân hàng."*
- **Bộ KPI & Guardrail cần chốt số liệu trong BRD:**
  1. **KPI Chất lượng tư vấn & Độ chính xác tài chính (`Accuracy / Grounding`):**
     - *Chỉ số:* Tỷ lệ phản hồi đúng quy tắc tín dụng (`R-01..R-25`) và không bịa số (`verify_numbers()` pass).
     - *Baseline:* Tập kiểm chứng nội bộ từ dữ liệu đề bài (`practice_set` 50/50, tập mở rộng 684/684 trên nền bộ 1.350 hồ sơ giả lập).
     - *Target & Cách đo:* `100%` câu trả lời pass Deterministic Rules & `verify_numbers()` trong bộ test tự động (`pytest` + integration checks) trong suốt pilot.
  2. **KPI Hiệu quả vận hành (`User / RM Screening Time`):**
     - *Chỉ số:* Thời gian đánh giá nhu cầu VLĐ và kiểm tra tính đầy đủ hồ sơ sơ bộ cho 1 ca SME.
     - *Baseline & Target:* Ghi rõ nguồn (giả định quy trình thủ công As-is + phép tính), kiểm chứng bằng **User Test `5–10` người đóng vai** trong Sprint 2 (báo cáo số cụ thể: *"X/10 người hoàn thành kiểm tra 1 hồ sơ trong ≤ Y phút"*).
  3. **Guardrail Tuân thủ & An toàn (`Compliance & Security` — không được xấu đi):**
     - *Chỉ số 1:* Số lượng PII thô gửi ra LLM ngoài = `0` (nhờ `PII-First Masking`).
     - *Chỉ số 2:* Tỷ lệ quyết định tự động giải ngân/cưỡng chế phê duyệt trái Gate `C1/C2` (Luật TCTD 32/2024 Điều 102) = `0%` (`HTTP 403 / 409` chặn cứng).
     - *Chỉ số 3:* Tính toàn vẹn nhật ký truy vết (`SHA-256 hash-chained audit trail`) = `100%` không gãy chuỗi.
- **Tự nêu giới hạn dữ liệu (bắt buộc để ghi điểm BA):** Ghi rõ mọi kiểm chứng hiện tại chạy trên `1.350` hồ sơ giả lập chuẩn hóa từ đề bài Vòng 2, chưa kết nối Core Banking thực tế của VPBank; điều kiện chạy pilot là có bước rà soát pháp lý, phân quyền RM nội bộ và phê duyệt theo quy trình tín dụng ngân hàng.

---

### 3.3. Ánh xạ 6 nhóm NFR của Giám khảo vào Kiến trúc 4 tầng CashCompass
| Nhóm NFR (Webinar #3) | Yêu cầu cụ thể | Kiểm tra thực tế trong CashCompass |
|---|---|---|
| **1. Bảo mật (Security)** | Che PII, phân quyền (chống IDOR), validate input, không lộ key lên GitHub, **chống prompt injection** | Kiểm tra `PII-First Masking` trước khi gọi `gemini-4-hydrogen`/`gpt-4o-mini`; kiểm tra lớp **B5 Hardening** chống prompt injection & tool abuse; kiểm tra `.gitignore` / git history không chứa API key; rà phân quyền SME vs RM (chống đổi ID hồ sơ trên API để xem hồ sơ khác). |
| **2. Trải nghiệm (UX)** | Ít bước, thông báo lỗi dễ hiểu, chạy tốt cả desktop & mobile | Rà `frontend/` (Theme Kit v1.0): hiển thị rõ trạng thái Gate `C1/C2`, giải thích thân thiện khi gặp `HTTP 403/409`, kiểm tra responsive trên màn hình nhỏ trong Sprint 2. |
| **3. Hiệu năng (Performance)** | Có ngưỡng đo rõ ràng (VD `< 2s` hoặc p95 latency) | Đặt ngưỡng SLA cụ thể trong BRD cho endpoint tính toán `src/core/` (deterministic) và luồng LLM streaming (`src/agent/`), đo p95 trong bộ test hiệu năng. |
| **4. Giới hạn (Limits & Quota)** | Giới hạn đồng thời, **rate limit** API, giới hạn kích thước input/upload | Kiểm tra `backend/` đã cấu hình rate limiting, validation độ dài prompt/payload và kích thước dữ liệu đầu vào chưa. |
| **5. Độ tin cậy (Reliability)** | Retry khi hệ thống ngoài lỗi, **fallback**, **idempotency** tránh xử lý trùng | CashCompass đã có **Deterministic Safety Net** làm fallback khi LLM lỗi/timeout; cần kiểm tra thêm cơ chế idempotency cho các thao tác tạo/chuyển trạng thái hồ sơ (tránh double-click tạo trùng request hoặc kẹt lock `HTTP 409`). |
| **6. Vận hành (Operations & Audit)** | Log, audit trail, truy vết được lỗi và giải trình trước ngân hàng | Tận dụng **SHA-256 hash-chained audit trail** làm điểm nhấn ăn điểm Solution Design; bổ sung request ID / structured error logging để debug không cần quay màn hình. |

---

### 3.4. Kịch bản Demo 5 phút chuẩn *"Kể câu chuyện"* trên 4 ca CashCompass
Không trình bày theo kiểu liệt kê từng màn hình/tính năng. Cấu trúc bám sát khung 5 phút từ Webinar #3:

1. **`0:00–0:30` | Mở đầu bằng Nỗi đau & Con số:**
   - Giới thiệu câu chuyện chủ doanh nghiệp SME cần vốn lưu động gấp nhưng không biết mình thiếu ở đâu, vay gói nào hay nộp hồ sơ có bị rớt do thiếu điều kiện/nợ xấu hay không — dẫn tới mất thời gian cho cả SME và RM. Nhấn mạnh thông điệp: *"Know the gap early. Fund it right, or don't borrow."*
2. **`0:30–3:00` | Luồng chạy thật End-to-End + Ca ngoại lệ (trên 4 ca chuẩn):**
   - **Luồng chính:** Chạy ca chuẩn (nhóm `SME0009` / `SME1091` / `SME0007` / `SME1338` — chọn 1 ca đại diện đi từ phân tích dòng tiền `src/core/` → AI Agent giải thích bằng ngôn ngữ dễ hiểu qua 8 read-only tools → RM kiểm tra qua Gate `C1/C2` để ra quyết định cuối cùng, **không để AI tự phê duyệt**).
   - **Ca ngoại lệ bắt buộc (1 trong 2 tình huống đắt giá nhất của CashCompass):**
     - *Ngoại lệ nghiệp vụ/pháp lý:* Hồ sơ chạm ngưỡng rủi ro / khóa quy trình (`HTTP 409` / `HTTP 403` theo Luật TCTD 32/2024 Điều 102) hoặc ca *"don't borrow"* (tư vấn không nên vay khi không phù hợp) → Hệ thống từ chối/cảnh báo minh bạch kèm lý do và lưu vào **SHA-256 audit log**.
     - *Hoặc ngoại lệ kỹ thuật/bảo mật:* Mô phỏng prompt injection / yêu cầu LLM nói sai số hoặc mất kết nối LLM → **B5 Hardening / Deterministic Safety Net** chặn và tự động trả kết quả tính toán chính xác, không sập luồng.
3. **`3:00–4:00` | Giá trị & Con số kiểm chứng:**
   - Trình bày kết quả test kỹ thuật (`verify_practice_set.py`, `pytest`, 25 rules `R-01..R-25`), kết quả User Test (`5–10` người thử nghiệm) và bộ KPI + Guardrail đã nêu giới hạn dữ liệu.
4. **`4:00–5:00` | Kiến trúc & Bước tiếp theo:**
   - Sơ đồ kiến trúc 4 tầng ngắn gọn (nhấn mạnh `PII-First Masking`, `SHA-256 Audit`, tách biệt Deterministic Core vs LLM Explainer), các phụ thuộc cần có khi pilot với VPBank (kết nối Core/LOS, phân quyền SSO, thẩm định pháp chế), và hướng phát triển sau MVP.

---

### 3.5. Action Checklist Bám sát Trước Hạn `23:59 ngày 23/12/2026`

- [ ] **Chốt kỹ thuật & Đồng bộ tài liệu (`O-07` & Consistency Check):**
  - Quyết định dứt điểm backend (`FastAPI` vs `Flask` ở commit `e872f77`) và cập nhật thống nhất trên toàn bộ `BRD`, `Sequence Diagram`, `OpenAPI/Swagger`, `Postman collection` và `README`.
  - Đảm bảo không còn mâu thuẫn giữa Product Goal, Backlog (`17` yêu cầu `Must`), API spec, Test case và Code.
- [ ] **Gia cố Phần BA (`30%` điểm số):**
  - Viết lại **Product Goal** theo kết quả đo được (không viết như danh sách tính năng).
  - Bổ sung bảng **KPI (5 thành phần) + Guardrail** và mục **Giới hạn dữ liệu & Điều kiện pilot**.
  - Rà soát dẫn chứng pháp lý/domain ngân hàng (**Luật TCTD 32/2024 Điều 102(1)/(4)**, **TT 39/2016**, **TT 50/2024**, **TT 09/2020**, **NĐ 85/2016**, **ISO 27001**) và kiểm chứng lại 100% số liệu/điều khoản với văn bản gốc.
  - Khai thác thêm review thực tế của người dùng SME/ngân hàng (VD App Store / Google Play) nếu cần tăng sức thuyết phục cho phần pain point.
- [ ] **Hoàn thiện 6 nhóm NFR & Kiểm thử sớm (không dồn về cuối):**
  - Liệt kê NFR **có ngưỡng đo** ngay trong BRD.
  - Chạy kiểm thử bảo mật (PII masking, chống IDOR, chống prompt injection, quét secret trước khi đóng gói/push), kiểm thử rate limit/idempotency, và chạy regression test (`pytest` + `verify_practice_set.py`).
  - Thực hiện **User Testing với 5–10 người** đóng vai SME/RM, đo thời gian, số bước, thử ca khó (nhập sai, bấm đúp, `HTTP 409`) và ghi số liệu thật vào báo cáo.
- [ ] **Đóng gói Bàn giao & Vận hành trên BuildToLaunch (`buildtolaunch.org/hack4biz`):**
  - Giữ kỷ luật không đưa dữ liệu nội bộ/nhạy cảm của BTC hay PII thật vào công cụ AI bên ngoài.
  - Cập nhật Task board, `Weekly goal & Retro`, `Updates` và lưu artifacts vào `Dumper` trên Space của team tại B2L.
  - Kiểm thử chạy sạch từ đầu theo đúng `README` trên máy mới / clean folder để đảm bảo *"người ngoài đội làm theo README là chạy được"*.
  - Quay/tập dượt Demo 5 phút (kèm 1 ca ngoại lệ) và nhờ người ngoài đội xem thử trước khi khóa bài ngày `23/12/2026`.
