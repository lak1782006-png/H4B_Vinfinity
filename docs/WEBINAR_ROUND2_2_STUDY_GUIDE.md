# Tài liệu Học tập & Đối chiếu Vòng 2 — Hack4Biz Webinar #4 (Round 2 #2: VPBank)

> **Mục đích tài liệu:** Tổng hợp toàn bộ nội dung cốt lõi, 11 slides trình bày và 10 lượt hỏi–đáp thực chiến từ buổi **Webinar Round 2 #2 — "Into the Banking World with AI" (VPBank)**, đồng thời đối chiếu trực tiếp vào dự án **CashCompass** (*Team VINfinity — Topic 1: AI Working Capital Financing Agent*).
>
> **Lưu ý:** Tài liệu được lưu độc lập tại `docs/WEBINAR_ROUND2_2_STUDY_GUIDE.md`; không chỉnh sửa các file quản trị theo lệnh (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`).

---

## Metadata & Nguồn tài liệu

- **Sự kiện:** `HACK4BIZ SEASON 1 · WEBINAR #4` *(tương ứng `Webinar Round 2 #2` trong email BTC)* — *"HACK4BIZ X VPBANK - INTO THE BANKING WORLD WITH AI"* (`18:30 – 20:00`, Thứ Hai `14/12/2026` — Online).
- **Diễn giả chính:** **Mr. Nguyễn Đức Anh** — Trưởng nhóm & Chuyên gia Giải pháp tại **VPBank** (`Team Lead & Solution Expert`); Nhà sáng lập **DatumBridge** (nền tảng AI kết nối các mô hình AI, dữ liệu doanh nghiệp và ứng dụng kinh doanh trong một hệ sinh thái thống nhất); `17+` năm kinh nghiệm trong Kỹ thuật phần mềm, Kiến trúc hệ thống doanh nghiệp và Phát triển giải pháp ứng dụng AI (Ngân hàng, Logistics, SaaS); từng là Tech Lead của một đội làm AI lớn tại VPBank.
- **MC / Điều phối BTC:** Hoài Anh.
- **Tài liệu nguồn cục bộ (trong `.gitignore`):**
  - Video ghi hình đầy đủ (`141.4 MB`, thời lượng `01:18:35.96`, 1920×1080): [WEBINAR_ROUND_2_2_RECORDING.mp4](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_2/WEBINAR_ROUND_2_2_RECORDING.mp4) (Google Drive ID: `1JSzaFbyB2NQHRDHX7h2B3-i3X7SXzqPe`)
  - Tài liệu hướng dẫn kích hoạt Kiro đính kèm cùng email BTC (`1.3 MB`): [Huong_dan_active_login_Kiro_BUV.docx](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/references/webinar_round2_2/Huong_dan_active_login_Kiro_BUV.docx) (Google Drive ID: `13tVKhdyd2Cp4ROx9C-g0PRyYtfC8HxdL`)
- **Tài liệu liên quan:** [WEBINAR_ROUND2_1_STUDY_GUIDE.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/WEBINAR_ROUND2_1_STUDY_GUIDE.md) · [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md)

---

## Phần 1 — Nội dung cốt lõi từ Video Webinar #4 (`Into the Banking World with AI`)

### Agenda chương trình
1. **Phần 1:** VPBank và tầm nhìn về ứng dụng AI (`Slide 02–04`).
2. **Phần 2:** Điều gì quyết định việc ứng dụng AI thành công trong sản phẩm Banking? (`Slide 05–09`).
3. **Phần 3:** Q&A cùng Guest Speaker (`Slide 10–11`).

---

### 1.1. VPBank: Tầm nhìn Chiến lược & Lý do chọn 2 Đề tài Hackathon

#### Tầm nhìn Chiến lược (`Slide 02/11`, nguồn: `vpbank.com.vn`)
- **Vị thế:** Tập đoàn tài chính với hơn `40 triệu` khách hàng. Sứ mệnh cốt lõi: *"Vì một Việt Nam thịnh vượng."*
- **Tầm nhìn:** Top 3 ngân hàng lớn nhất Việt Nam *(diễn giả nhấn mạnh hoàn toàn có thể hướng tới Top 1 về quy mô và vốn)*; quy mô thuộc Top 100 ngân hàng châu Á; gắn với sự thịnh vượng của quốc gia và cộng đồng.
- **Sứ mệnh:** Tiên phong đổi mới; nâng cao chất lượng dịch vụ tài chính cung cấp tới khách hàng và đối tác; tạo dựng giá trị bền vững.
- **Chiến lược:** Xây dựng ngân hàng đa năng, dẫn đầu về triển khai, sáng tạo và kiến tạo giá trị thông qua các giải pháp tài chính toàn diện với sức mạnh tổng hợp của hệ sinh thái và ứng dụng công nghệ tiên tiến.

#### Vì sao VPBank chọn 2 Đề bài (và đây là bài toán VPBank đang ấp ủ triển khai thật)
| Đề bài | Nội dung cốt lõi trên Slide & Diễn giả phân tích | Trọng tâm cho MVP |
|---|---|---|
| **Đề bài 1 — `Merchant Revenue Assurance`** (`Slide 03/11`) | *Tiền bán hàng có về đúng, đủ, đúng hạn không.*<br>1. Tiền về tài khoản nhanh để xoay vòng vốn.<br>2. Một lệnh lệch (do nghẽn mạng/liên ngân hàng) ảnh hưởng trực tiếp trải nghiệm khách hàng.<br>3. Đối soát bằng tay tốn thời gian và dễ sai sót.<br>4. Nhiệm vụ rõ ràng: tìm lệnh lệch, giải thích, đưa người xử lý. | Đối soát tự động, phát hiện lệch, giải thích rõ nguyên nhân, chuyển người xử lý. |
| **Đề bài 2 — `Working Capital Financing` *(Đề tài của VINfinity)*** (`Slide 04/11`) | *Người bán cần vốn nhập hàng, vốn lưu động nhưng khó tiếp cận nguồn vốn.*<br>1. **Doanh nghiệp có doanh thu, lợi nhuận nhưng thiếu vốn để nhập hàng/đơn đẩy để tăng trưởng:** đặc biệt nhóm tiểu thương/hộ kinh doanh (nay đã đăng ký MST, đóng thuế) giao dịch tiền mặt nhiều, thiếu sổ sách nên khó vay mở rộng.<br>2. **Hồ sơ giải ngân chậm vì cán bộ ngân hàng phải gom số liệu, thao tác thủ công qua nhiều system:** dữ liệu SME rời rạc, thiếu hồ sơ chứng từ chứng minh năng lực trả nợ.<br>3. **Dòng tiền qua hệ thống ngân hàng là cơ sở rõ ràng và chắc chắn:** khi SME/HKD mở tài khoản, dùng POS/merchant VPBank, dòng tiền chạy qua ngân hàng chính là *evidence* minh bạch để xét cấp hạn mức. | Đọc đúng dòng tiền làm evidence, gom dữ liệu giảm thao tác thủ công cho cán bộ ngân hàng, chỉ ra thiếu gì và đề xuất phương án vốn phù hợp. |

---

### 1.2. "Ứng dụng AI trong ngân hàng khác như nào" (`Slide 05/11`)

Diễn giả khẳng định Banking là một trong những ngành **khó nhất** để đưa AI vào thực tế (trước AI, chỉ riêng số hóa quy trình từ bán hàng → thẩm định → kiểm soát → rủi ro → vận hành IT đã là bài toán lớn). Slide liệt kê **6 khác biệt cốt lõi**:

1. **Sai một con số trong tài chính là rủi ro lớn cho ngân hàng và doanh nghiệp:** Sai lệch số liệu tài chính hoặc giao dịch kéo theo rủi ro về vốn, dòng tiền và rủi ro danh tiếng (reputational risk).
2. **Khách hàng có thể dựa vào câu trả lời của AI để khiếu nại ngân hàng:** Nếu AI tư vấn sai lãi suất, biểu phí hoặc quyền lợi sản phẩm (`benefit`), khách hàng có thể lấy chính câu trả lời đó để khiếu nại pháp lý.
3. **Dữ liệu liên quan khách hàng thuộc diện dữ liệu nhạy cảm, không được công khai:** Thông tin như số điện thoại, tên, số dư tài khoản, mã CIF chịu sự quản lý chặt của NHNN và pháp luật bảo vệ dữ liệu cá nhân.
4. **Quyết định cho vay phải có cán bộ ngân hàng chịu trách nhiệm pháp lý:** Không giống mua sắm TMĐT (AI gợi ý giá rồi khách bấm chốt đơn), quyết định tài chính/cho vay bắt buộc phải có cán bộ ngân hàng phía sau thẩm định hồ sơ, đánh giá năng lực và phê duyệt chịu trách nhiệm.
5. **Quy trình phức tạp và cồng kềnh:** Một nghiệp vụ tín dụng đi qua nhiều hệ thống lõi và nhiều phòng ban (Front Office bán hàng, Thẩm định, Kiểm soát, Rủi ro, Vận hành IT).
6. **Demo tốt không đồng nghĩa ứng dụng thực tế hiệu quả:** Rất nhiều POC/Demo từ vendor lẫn nội bộ rất "perfect" nhưng thất bại khi chạy thật. Theo khảo sát một nhóm nhỏ của diễn giả, tỷ lệ ứng dụng AI thực sự hiệu quả ở khối **Front Office** (liên quan trực tiếp kinh doanh) hiện chỉ **dưới `5%`**. Tại Việt Nam, ngân hàng ưu tiên AI tạo **tăng trưởng, doanh thu và lượng khách hàng** trước, rồi mới tới tối ưu vận hành.

---

### 1.3. Khung Kiến trúc "AI Native Bank" (`Slide 06–09/11`)

Diễn giả lưu ý `AI Native Bank` (*ngân hàng tự hành*) thường bị dùng như một *buzzword* tiếp thị, nhưng để triển khai thật phải thỏa mãn chặt chẽ 4 trụ cột sau:

#### 1. Con người ra quyết định — AI thực hiện (`Slide 06/11`)
- Mô phỏng tư duy *Weaver* ("đọc cách tổ chức làm việc rồi mới giao việc cho nhân viên số"): một hệ thống AI ngân hàng phải nắm đủ **6 yếu tố**:
  1. **Quy trình:** Hiểu toàn bộ luồng nghiệp vụ thay vì làm rời rạc một mảnh nhỏ (VD chỉ OCR giấy tờ không tạo đột phá tổng thể).
  2. **Quy tắc:** Tuân thủ đúng quy định/quy chế nội bộ (không để chatbot chỉ train "ở ngọn" rồi tự sáng tạo).
  3. **Dữ liệu:** Thực tế dữ liệu ngân hàng và DN Việt Nam bị **phân mảnh** do số hóa nhanh nhưng thiếu đồng bộ, còn nhiều khâu thủ công bằng giấy tờ.
  4. **Vai trò:** AI đóng vai trợ lý có nhiệm vụ, nghĩa vụ và trách nhiệm rõ ràng theo đúng vị trí (VD trợ lý cho chuyên gia đọc/phân loại 40–50 email/ngày).
  5. **Chỉ số:** Phải có KPI đo hiệu quả cho AI giống nhân sự thật (tiết kiệm bao nhiêu giờ, nhân lực, chi phí hoặc tạo thêm bao nhiêu doanh thu).
  6. **Thông tin tới Khách hàng (Audit):** Lưu vết toàn bộ nội dung AI trao đổi với khách hàng để kiểm tra tính đúng đắn.

#### 2. AI hỗ trợ con người, không thay thế con người (`Slide 07/11`)
- **Vai trò rõ ràng:** Xác định rạch ròi *Ai làm — Ai nhận bàn giao — Ai duyệt*. Nhân viên số báo cáo cho người quản lý như một thành viên trong nhóm.
- **Human-in-the-loop:** *VD: giảm giá vượt mức thì phải chờ người duyệt; AI tuyệt đối không tự nới quy tắc.*
- **Sự phối hợp trong quy trình:** Cán bộ đối soát đóng ca lệch; **Cán bộ tín dụng quyết định cho vay — AI soạn — Người ký.**
- **Thông điệp:** *"AI hỗ trợ con người, không thay thế con người; AI chỉ thay thế khi con người không chịu ứng dụng nó để tăng năng suất."*

#### 3. Bằng chứng nằm ở `SoR` — System of Record (`Slide 08/11`)
- **AI kết nối hệ thống IT:** Nhân viên số đọc CRM, kho dữ liệu, chứng từ (qua MCP, SQL hoặc tầng trung gian). **Nguyên tắc cứng:** *"Chỉ đọc nguồn được phép. Không gom mọi hồ sơ vào một câu hỏi."*
- **SoR ghi gì:** Lệnh giao dịch và kỳ thanh toán của **đúng người bán** (trên Core Banking T24, Way4 quản lý thẻ, CRM, ngân hàng số).
- **AI tương tác như nào với SoR:**
  - Truy vấn đúng dòng tiền của đúng người bán, đúng kỳ.
  - **"Thiếu dữ liệu thì nói thiếu. Không tự vẽ ra số cho đẹp."**
  - Đối chiếu giữa doanh thu ghi nhận và tiền thực về.
- **Cảnh báo bảo mật kết nối SoR:** Khi kết nối vào Core/T24 và dùng LLM ngoài (`Anthropic/Bedrock`, `Google Gemini/Vertex AI`), nếu không có lớp che chắn dữ liệu thì toàn bộ số dư/thông tin KH có thể bị lộ hoặc lưu ra hệ thống ngoài, vi phạm tuân thủ và tạo lỗ hổng cho hacker.

#### 4. Có quy tắc, có dấu vết, có người dùng (`Slide 09/11`)
4 quy tắc đỏ (*Red Lines*) trên slide:
- `01` **Không tự hoàn tiền.**
- `02` **Không tự duyệt khoản vay.**
- `03` **Không kết luận gian lận khi mới có một dấu hiệu.**
- `04` **Không dùng dữ liệu người này để trả lời người kia** *(cô lập dữ liệu chéo / cross-tenant isolation)*.
- Toàn bộ hành động của AI phải được **ghi log lại trên hệ thống IT** để khối **Rủi ro (Risk)** và **An ninh thông tin (InfoSec)** có cơ sở audit/kiểm toán định kỳ.

---

## Phần 2 — Tổng hợp đầy đủ Q&A trong buổi Webinar #4 (10 Câu hỏi)

### Câu 1: Đội em không có ai làm domain Banking thì nên research nghiệp vụ ngân hàng như thế nào?
- Sử dụng AI (`Gemini`, `Claude`) để tìm hiểu, nhưng quan trọng là phải **biết cách đặt câu hỏi đúng ngữ cảnh**.
- Với các thông tin đặc thù không thuộc diện nhạy cảm/bảo mật, đội thi hoàn toàn có thể gửi câu hỏi cho **BTC / Ban Giám khảo** hỗ trợ.
- Về quy trình cốt lõi, các ngân hàng thương mại có cấu trúc vận hành khá tương đồng nhau (chỉ khác về quy mô hệ thống).

### Câu 2: Xây AI Agent dùng API từ bên ngoài (như OpenAI) có cần xét vấn đề bảo mật không?
- **Bắt buộc phải xét.** Trước đây khoảng 3 năm VPBank từng cân nhắc tự host (self-host) hoàn toàn model nội bộ nhưng vấp phải 2 rào cản: **(1) Chi phí hạ tầng GPU quá lớn** và **(2) Model local nhỏ không đủ thông minh** cho các tác vụ phức tạp.
- **Giải pháp thực tế 2 lớp:**
  - *Về kỹ thuật:* Bắt buộc có lớp **detect và Mask / Fake toàn bộ dữ liệu PII** (tên, SĐT, mã CIF, số TK, số dư…) trước khi gửi prompt ra LLM bên ngoài, rồi **mapping ngược lại** khi nhận kết quả trả về.
  - *Về pháp lý:* Tổ chức lớn (như VPBank) ký kết **NDA / thỏa thuận bảo mật** với các nhà cung cấp cloud/platform lớn (`AWS Bedrock`, `Google Vertex AI`).

### Câu 3: Vấn đề lớn nhất của VPBank khi triển khai AI cho `Merchant Revenue Assurance` là gì? Có phải lộ dữ liệu giao dịch?
- Với bài toán đối soát doanh thu, **con số tiền đơn lẻ ít nhạy cảm hơn việc con số đó gắn với doanh nghiệp/HKD cụ thể nào**.
- Để đối soát khớp lệnh, kiểm tra sai lệch giao dịch nhạy cảm ở quy mô lớn, VPBank **không dùng LLM**, mà dùng **các mô hình AI/ML truyền thống** xử lý trong vùng an toàn.

### Câu 4: Làm thế nào để đảm bảo câu trả lời của AI về nghiệp vụ là chính xác?
- Huấn luyện dựa trên **2 nguồn chuẩn:** (1) `Knowledge Base` chính thống (giáo trình đào tạo nhân viên mới onboard vào VPBank) và (2) kinh nghiệm thực chiến của các cán bộ kỳ cựu.
- Kiểm thử nghiêm ngặt trước khi launch: Chạy **AI Testing số lượng lớn (`10.000 – 20.000` test cases)** kết hợp **Human Verification bởi chính đơn vị nghiệp vụ**. Sau khi lên production (chắc chắn vẫn còn ca lỗi ban đầu), liên tục tối ưu theo vòng đời (*lifecycle*) dựa trên insight/feedback từ người dùng. *(Diễn giả dẫn chứng VPBank đã triển khai gần `100` use cases từ khối Front đến khối Back).*

### Câu 5: Vì sao nhiều AI POC/Demo rất tốt nhưng thất bại khi đưa vào Production hoặc bị dừng dùng?
Diễn giả nêu 2 nhóm nguyên nhân từ kinh nghiệm thực tế (tự triển khai tại VPBank lẫn cung cấp giải pháp bên ngoài như `AI Legal`):
1. **Lý do kinh doanh, ROI & chi phí vận hành:**
   - Ngay cả **AI Legal (pháp chế)** dù đòi hỏi độ chính xác cực cao vẫn gặp **"vùng xám" của luật**.
   - POC thành công nhưng **không mua được** vì **giá bán / chi phí vận hành** (GPU duy trì model truyền thống, hoặc chi phí token/call khi nhân với volume cực lớn của ngân hàng) **không khớp với ngân sách / ROI** của ngân hàng (đặc biệt ngân hàng quy mô nhỏ), cộng thêm năng lực hỗ trợ hậu mãi (*after-sales*) của vendor.
2. **Lý do tổ chức, quy trình & tích hợp IT:**
   - **Communication nội bộ** giữa các phòng ban, khác biệt **cơ cấu tổ chức & policy**.
   - **Tích hợp kỹ thuật (Integration):** Ngân hàng lớn hạ tầng hiện đại dễ tích hợp hơn ngân hàng nhỏ dùng hệ thống cũ; hoặc một bot Voice/Chat muốn trả lời *"vì sao tài khoản bị khóa"* phải gọi qua nhiều hệ thống `A, B, C / SoR (T24)` gây độ trễ và đứt gãy luồng.

### Câu 6: Với công cụ quản lý dòng tiền/đối soát SME, mô hình miễn phí thu CASA bán chéo hay thu phí SaaS/Premium thực tế hơn? VPBank coi trọng yếu tố nào khi xét đầu tư?
- Yếu tố quyết định đầu tư thuộc **khẩu vị rủi ro (risk appetite)** và định hướng lãnh đạo từng thời kỳ.
- Ở góc độ triển khai sản phẩm thực tế của diễn giả: **Hướng miễn phí cho SME/HKD gắn với hệ sinh thái ngân hàng (để tăng tiền gửi không kỳ hạn `CASA`, tăng room cho vay và bán chéo dịch vụ)** là thực tế hơn so với thu lẻ từng gói dịch vụ nhỏ; chi phí xây dựng/vận hành AI được gộp vào **bài toán ROI tổng thể của dự án trên volume khách hàng lớn**.

### Câu 7: Trong bài toán xử lý chênh lệch (Topic 2), nên thiết kế AI chỉ gợi ý hay tự động thực thi sau khi người có thẩm quyền phê duyệt?
- **Bắt buộc chia làm 2 giai đoạn (`2 Phases`)** theo mức độ trưởng thành của mô hình:
  - **Phase 1 (Read & Suggest Only):** AI **tuyệt đối không ghi/sửa số liệu vào hệ thống lõi** — chỉ đọc dữ liệu, đối chiếu hóa đơn/chứng từ và **đề xuất** cho cán bộ/kế toán tự kiểm tra xử lý *(tránh rủi ro AI sai hàng loạt trên hàng trăm–nghìn khách hàng)*.
  - **Phase 2 (Human-Approved Write + Rollback):** Chỉ sau khi chạy ổn định `1–2` năm với kiểm chứng quy mô lớn (VD chạy `1–2 triệu` cases, tỷ lệ sai sót khoảng `0,5%`) mới cho phép AI chuẩn bị lệnh cập nhật, nhưng **vẫn bắt buộc con người review từng phần khớp chứng từ rồi bấm Approve**, đồng thời luôn lưu **log kép** (AI đề xuất vs dữ liệu đã lưu) kèm **cơ chế Backup / Rollback**.

### Câu 8: Giai đoạn đầu thiếu dữ liệu thật, làm sao chứng minh giá trị và ROI một cách thuyết phục?
- **Về mặt kỹ thuật khi thiếu data thật:** Không cần bế tắc — có thể dùng AI tạo dữ liệu mẫu miễn là các trường **có liên kết logic với nhau**, và tập trung thiết kế **Ontology / các Entity Class chuẩn** phản ánh đúng quan hệ dữ liệu nghiệp vụ thay vì đợi đủ data thật.
- **Về mặt chứng minh ROI:** Quy đổi bằng bài toán kinh tế rõ ràng cùng nghiệp vụ (*As-is vs To-be*):
  - *Ví dụ minh họa từ diễn giả:* Giả sử có `1 triệu` ca chênh lệch/năm × `30 phút – 1 giờ`/ca thủ công → tốn ~`30 triệu` giờ công *(chia cho ~24.000 giờ/năm theo ví dụ tính nhẩm trong buổi)* tương đương **hàng trăm nhân sự** và **hàng chục tỷ đồng/năm**. Giải pháp AI chứng minh được giúp tiết kiệm bao nhiêu phần trong quỹ giờ/chi phí này sẽ thuyết phục được hội đồng đầu tư.
  - Ngoài bài toán tiết kiệm giờ công, ở khối kinh doanh (VD ~`5.000` nhân viên sales tư vấn hàng chục–hàng trăm sản phẩm tài chính), AI giúp **đồng bộ tri thức của các sales giỏi cho toàn hệ thống**, giảm tư vấn sai/thiếu làm mất trải nghiệm KH.

### Câu 9 (2 ý gộp): Thiết kế AI cho chủ HKD/SME ít thời gian & ngại công nghệ thế nào? Làm sao tách phần luật/biểu phí hay thay đổi với phần AI, và thiết kế cơ chế "tự học"?
1. **UX & Giá trị cho Chủ HKD / SME:**
   - HKD/SME chỉ quan tâm thực sự đến **2 điều**: **(1) Giúp tôi kiếm thêm khách hàng / thêm tiền** và **(2) Giúp tôi làm đúng kế toán / thuế để không vi phạm pháp luật**. Những tính năng phụ ít chạm tới 2 nhu cầu này (VD tự tạo ảnh/video quảng cáo) ít được duy trì sử dụng.
   - Cảnh báo domain: Với mảng kế toán thuần đã có các đơn vị chuyên sâu như MISA; nếu team không có chuyên gia kế toán/luật sư verify đầu ra thì không nên tự chế AI hạch toán kế toán dễ gây sai sót.
2. **Cách tách Luật/Biểu phí thay đổi & Thiết kế Multi-Agent:**
   - Nên **tách thành 2 AI Agent độc lập**:
     - **Agent 1 (Legal & Policy Agent):** Theo dõi các thay đổi về thông tư, pháp luật, hoặc chính sách/biểu phí của đối tác (VD sàn TMĐT đổi phí `5–10%` hoặc đổi kỳ trả tiền từ ngày `15` sang `28–30`), phân tích tác động (*impact*) tới sản phẩm/quy trình nào rồi **cảnh báo**.
     - **Agent 2 (Advisory / Operation Agent):** Nhận cảnh báo và sau khi **con người (CEO/cán bộ có thẩm quyền) phê duyệt**, áp dụng tri thức mới vào tư vấn/vận hành.
3. **Tại sao AI có System Prompt dài vẫn trả lời "ngu" & cách xây cơ chế Tự học:**
   - Khi khóa Agent trong một System Prompt đóng quá hẹp và thiếu thông tin liên kết, mô hình mất ngữ cảnh thực tế (VD bảo vẽ sơ đồ chữ T kế toán mà thiếu hệ thống tài khoản liên quan).
   - **Giải pháp:** Ghi log toàn bộ các câu hỏi/tình huống mà AI chưa trả lời được → Dùng mô hình/chuyên gia xử lý và **chưng cất tri thức (Knowledge Distillation)** có kiểm chứng bởi con người → Tổ chức dữ liệu bằng **Ontology & Graph Knowledge (`Knowledge Graph`)** thay vì chỉ nhồi text phẳng vào System Prompt.

### Câu 10 (2 phần cuối): Phân tầng phê duyệt (chặt quá bỏ app vs lỏng quá rủi ro) & xử lý tiền mặt tại quầy thế nào? Cuộc thi có giới hạn loại Model AI không?
1. **Phân tầng phê duyệt & Tiền mặt tại quầy:**
   - **Quy trình càng rườm rà nhiều tầng duyệt không đồng nghĩa an toàn hơn**, mà dễ làm khách hàng bỏ cuộc. Về trải nghiệm khách hàng (SME/HKD): chỉ cần đơn giản — *"đủ hồ sơ thì xử lý, thiếu hoặc không đạt thì báo rõ ngay"*. Mọi lớp kiểm soát nội bộ đa phòng ban (Thẩm định, Pháp chế, Rủi ro, Vận hành) cần **tự động hóa/số hóa ở hậu trường**, không đẩy độ phức tạp ra giao diện người dùng cuối.
   - **Với tiền mặt tại quầy (Minimart/HKD):** Hộ nhỏ thường ít sổ sách chính thức hoặc ngại chia sẻ, thông tin tự khai thiếu tính pháp lý. Giải pháp thực tế là **khuyến khích thanh toán số qua máy POS / QR / Merchant của VPBank** để tạo dòng tiền sạch làm cơ sở cấp vốn. *(Riêng câu hỏi kỹ thuật xử lý cảnh báo lệch quỹ tiền mặt tại quầy vs ưu tiên kênh thanh toán số trước, diễn giả ghi nhận lại để chuyên gia SME của VPBank phản hồi bổ sung qua BTC).*
2. **Giới hạn Model trong cuộc thi:**
   - **Không giới hạn.** Đội thi được tự do dùng model open-source tự host / local model hoặc các API thương mại (`OpenAI GPT`, `Claude`, `Groq`, `Gemini`, các model trên `AWS Bedrock` như `Cohere` / embedding models…), miễn chạy hiệu quả và giải quyết đúng bài toán ngân hàng/doanh nghiệp.

---

## Phần 3 — Đối chiếu trực tiếp vào Dự án CashCompass (`H4B_Vinfinity`)

Bảng dưới đây đối chiếu những yêu cầu khắt khe từ chuyên gia VPBank (Webinar #4) với kiến trúc hiện tại của CashCompass (`D-10` & `D-11` trong [PLAN.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/PLAN.md)):

### 3.1. Những điểm CashCompass đang đi TRÚNG ĐÍCH & VƯỢT KỲ VỌNG VPBank
1. **Tư duy Hybrid 3 Tuyến Phòng Thủ (`D-10`) khớp hoàn hảo khung `AI Native Bank` (`Slide 06–09`):**
   - Tách riêng **Tuyến 1 (ML truyền thống local `.joblib`)** cho dự báo mùa vụ, chấm điểm thay thế & bắt bất thường (`Isolation Forest`, `LightGBM + SHAP`) đúng như diễn giả khuyến nghị dùng ML truyền thống thay vì đẩy dữ liệu giao dịch nhạy cảm qua LLM.
   - Tách riêng **Tuyến 2 (`src/core/` Python Deterministic `50/50 & 684/684`) + Financial Advisory Agent** giúp giữ chuẩn xác tuyệt đối về con số tài chính (`Slide 05 #1` & `Slide 08`: *"Thiếu dữ liệu thì nói thiếu. Không tự vẽ ra số cho đẹp"*).
   - Tách riêng **Tuyến 3 (Legal & Compliance Critic LLM #2 + `knowledge/legal_corpus.json`)** trùng khớp 100% kiến trúc **tách đôi Agent (Advisory Agent vs Legal/Policy Critic Agent)** mà diễn giả khuyên dùng ở Câu 9 Q&A!
2. **Tuân thủ triệt để 4 "Red Lines" (`Slide 09`):**
   - CashCompass khóa cứng **không tự duyệt khoản vay** (`HTTP 403` Maker $\neq$ Checker, Luật TCTD 32/2024 Điều 102(4)), **không kết luận gian lận từ 1 dấu hiệu** (kết hợp nhiều quy tắc + ML Anomaly + con người xét), có **Pre-Decision Blocking Lock (`HTTP 409`)**, **PII-First Masking** (`store=False`), và **SHA-256 hash-chained audit trail** đáp ứng yêu cầu kiểm toán của khối Risk & InfoSec.
3. **Đáp ứng đúng khẩu vị giá trị cho VPBank & HKD (`Slide 04` & Q&A Câu 6, 8, 9):**
   - Chọn `SME1338` (Hộ kinh doanh An Đạt) làm Case #4 và hỗ trợ HKD thiếu BCTC qua `cash_runway` + dòng tiền ngân hàng (`Evidence` từ SoR), bám đúng pain point số 1–3 mà VPBank nêu trên Slide 04.

### 3.2. Các điểm Cần Bổ sung / Nâng cấp ngay từ góc nhìn VPBank
1. **Read-Only SoR Guardrail (`Slide 08` — *"Chỉ đọc nguồn được phép. Không gom mọi hồ sơ vào một câu hỏi"* & *Red Line #4: không rò rỉ dữ liệu người này cho người kia*):**
   - Bắt buộc đảm bảo ở lớp API/Agent/SQLite: mọi truy vấn của Agent đều được scope cứng theo đúng `sme_id` phiên hiện tại (chống IDOR / cross-SME leakage), và nếu AI phát hiện thiếu dữ liệu thì **trả lời rõ phần dữ liệu thiếu**, tuyệt đối không suy đoán số liệu bù vào.
2. **Phân biệt rõ giai đoạn `Phase 1 (Read & Suggest)` vs `Phase 2` trong Architecture & Demo (`Q&A Câu 7`):**
   - Nhấn mạnh trong BRD, README và phần thuyết trình: CashCompass MVP Vòng 2 đang vận hành chuẩn **Phase 1 an toàn ngân hàng** (đọc `working_capital.sqlite` qua 8 read-only tools → gợi ý phương án & checklist → RM Maker & Credit Checker bấm duyệt mới ghi trạng thái phê duyệt kèm rollback/audit hash-chain).
3. **Tích hợp & Định lượng ROI + Giải quyết UX "Gọn cho SME, Chặt ở Hậu trường" (`Q&A Câu 5, 8, 10`):**
   - Bổ sung phép tính **ROI theo chuẩn VPBank** vào Business Case / Presentation: lượng hóa thời gian cán bộ RM gom số liệu thủ công qua nhiều hệ thống vs sau khi có CashCompass + lợi ích thu hút **CASA & mở rộng tín dụng an toàn** cho nhóm HKD/SME.
   - Đảm bảo giao diện `Role = SME` cực kỳ tối giản (*chỉ thấy gap, thiếu chứng từ gì, vay được hay không nên vay*), giấu toàn bộ sự cồng kềnh của Maker-Checker / Risk / Legal ở hậu trường (`Role = RM / Credit Checker`), tránh lỗi *"quá nhiều bước khiến chủ shop bỏ app"*.
4. **Cơ chế Anti-Hallucination & "Học từ Feedback / RM Call-Note" (`Q&A Câu 4, 9`):**
   - Tận dụng tính năng **RM Call-Note (`BR-15/16`)** và **Audit Log** như vòng lặp *Human-in-the-loop*: mọi chỉnh sửa của RM/Checker hoặc trường hợp Agent thiếu dữ liệu đều được log lại có cấu trúc để làm dữ liệu kiểm chứng / cải thiện `legal_corpus.json` và rule/ontology về sau.
