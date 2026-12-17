"""Build CashCompass AI Flow & Mentor Brief PDF using Theme Kit v1.0 and headless Chrome."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "docs" / "ai_flow" / "CashCompass_AI_Flow_va_Mentor_Brief.pdf"
TMP_HTML = ROOT / "logs" / "ai_flow_mentor_brief.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Không tìm thấy Google Chrome hoặc Microsoft Edge để xuất PDF.")


def build_html() -> str:
    return """<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Kiến trúc AI Flow &amp; Phiếu Tham vấn Chuyên gia</title>
  <style>
    @page {
      size: A4 portrait;
      margin: 11mm 12mm;
    }
    :root {
      --forest: #063729;
      --emerald: #009B4D;
      --crimson: #C8102E;
      --gold: #C99A2E;
      --bg-soft: #F4F7F5;
      --surface: #FFFFFF;
      --border: #D4DFD9;
      --text: #10201A;
      --muted: #4A6057;
    }
    * {
      box-sizing: border-box;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }
    body {
      margin: 0;
      font-family: "Segoe UI", "Plus Jakarta Sans", Arial, sans-serif;
      color: var(--text);
      font-size: 9.7pt;
      line-height: 1.42;
      background: #FFFFFF;
    }
    .page-break {
      page-break-before: always;
    }
    .hero {
      background: var(--forest);
      color: #FFFFFF;
      border-top: 4px solid var(--gold);
      border-radius: 10px;
      padding: 14px 18px 12px;
      margin-bottom: 12px;
    }
    .hero-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }
    .hero-badge {
      background: var(--emerald);
      color: #FFFFFF;
      font-size: 7.8pt;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      letter-spacing: 0.3px;
      white-space: nowrap;
    }
    .hero h1 {
      margin: 6px 0 3px;
      font-size: 16pt;
      font-weight: 700;
      letter-spacing: -0.2px;
    }
    .hero-sub {
      margin: 0;
      font-size: 9.2pt;
      color: #D2E7DD;
    }
    .meta-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      margin-top: 9px;
      padding-top: 8px;
      border-top: 1px solid rgba(255, 255, 255, 0.16);
      font-size: 8.3pt;
      color: #E8F3EE;
    }
    .section-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 11.4pt;
      font-weight: 700;
      color: var(--forest);
      margin: 10px 0 7px;
      padding-bottom: 4px;
      border-bottom: 2px solid var(--emerald);
    }
    .section-pill {
      background: var(--forest);
      color: #FFFFFF;
      font-size: 7.6pt;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
    }
    .svg-wrap {
      border: 1px solid var(--border);
      border-radius: 10px;
      background: #FAFCFB;
      padding: 8px;
      margin-bottom: 10px;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 9px;
    }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px;
    }
    .card {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 9px 11px;
      background: var(--surface);
      break-inside: avoid;
    }
    .card-forest { border-left: 4px solid var(--forest); }
    .card-emerald { border-left: 4px solid var(--emerald); }
    .card-gold { border-left: 4px solid var(--gold); }
    .card-crimson { border-left: 4px solid var(--crimson); }
    .card h3 {
      margin: 0 0 4px;
      font-size: 9.6pt;
      color: var(--forest);
    }
    .card p {
      margin: 0;
      font-size: 8.7pt;
      color: var(--muted);
    }
    .layer-box {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 9px 12px;
      margin-bottom: 8px;
      background: var(--bg-soft);
      break-inside: avoid;
    }
    .layer-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 5px;
    }
    .layer-head strong {
      font-size: 9.8pt;
      color: var(--forest);
    }
    .tag {
      font-size: 7.4pt;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 999px;
      background: #E2EFE8;
      color: var(--forest);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .tag-gold { background: #F7EFE0; color: #8A6512; }
    .tag-crimson { background: #FAE5E9; color: var(--crimson); }
    ul.compact {
      margin: 0;
      padding-left: 16px;
    }
    ul.compact li {
      margin-bottom: 3.5px;
      font-size: 8.9pt;
    }
    .demo-case-title {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 4px;
    }
    .demo-case-title strong {
      font-size: 9.4pt;
      color: var(--forest);
    }
    .q-block {
      border: 1px solid var(--border);
      border-left: 4px solid var(--emerald);
      border-radius: 7px;
      padding: 6px 10px;
      margin-bottom: 5.5px;
      background: #FFFFFF;
      break-inside: avoid;
    }
    .q-block.group-b {
      border-left-color: var(--gold);
    }
    .q-title {
      font-weight: 700;
      font-size: 9pt;
      color: var(--forest);
      margin-bottom: 2px;
    }
    .q-ask {
      font-size: 8.45pt;
      line-height: 1.35;
      color: var(--text);
      margin-bottom: 2px;
    }
    .q-goal {
      font-size: 7.95pt;
      color: var(--muted);
    }
    .intro-banner {
      background: var(--bg-soft);
      border: 1px solid var(--border);
      border-left: 4px solid var(--forest);
      border-radius: 7px;
      padding: 6.5px 11px;
      font-size: 8.5pt;
      margin-bottom: 7px;
    }
    table.signoff {
      width: 100%;
      border-collapse: collapse;
      margin-top: 6px;
      font-size: 8.5pt;
    }
    table.signoff th {
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 7px 8px;
      font-weight: 600;
      border: 1px solid var(--forest);
    }
    table.signoff td {
      border: 1px solid var(--border);
      padding: 8px 8px;
      vertical-align: top;
    }
    table.signoff tr:nth-child(even) td {
      background: #F9FBFA;
    }
    .notes-cell {
      height: 44px;
      color: #7D9188;
      font-style: italic;
    }
    .summary-box {
      margin-top: 10px;
      border: 1.5px dashed var(--emerald);
      border-radius: 8px;
      padding: 10px 12px;
      min-height: 78px;
      background: #FAFCFB;
    }
    .summary-box strong {
      color: var(--forest);
      font-size: 9.2pt;
    }
    .footer-line {
      margin-top: 10px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 7.9pt;
      color: var(--muted);
    }
  </style>
</head>
<body>

  <!-- ==================== TRANG 1 ==================== -->
  <div class="hero">
    <div class="hero-top">
      <span style="font-size:8.2pt; font-weight:600; color:#F5D98E; letter-spacing:0.4px;">
        HACK4BIZ 2026 ROUND 2 · TOPIC 1 (VPBANK)
      </span>
      <span class="hero-badge">KIẾN TRÚC 3 TUYẾN PHÒNG THỦ (D-10)</span>
    </div>
    <h1>CashCompass — Kiến trúc AI Flow &amp; Phiếu Tham vấn Chuyên gia</h1>
    <p class="hero-sub">
      Trợ lý Tư vấn Tài trợ Vốn Lưu Động cho SME &amp; Hộ Kinh Doanh · “Know the gap early. Fund it right, or don’t borrow.”
    </p>
    <div class="meta-strip">
      <span><strong>Đơn vị phát triển:</strong> Team VINfinity</span>
      <span><strong>Ngày lập:</strong> 16/12/2026</span>
      <span><strong>Phạm vi:</strong> Tài liệu đồng bộ Team &amp; Tham vấn Chuyên gia / Mentor</span>
      <span><strong>Nền tảng:</strong> FastAPI · Python Core · 3 Local ML · Gemini/OpenAI · React</span>
    </div>
  </div>

  <div class="section-title">
    <span class="section-pill">PHẦN 1</span>
    <span>Sơ đồ Kiến trúc AI Flow Tổng thể (Data → Core → ML → LLM → Kiểm soát 4 Mắt)</span>
  </div>

  <div class="svg-wrap">
    <svg viewBox="0 0 760 448" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
      <defs>
        <marker id="arrowForest" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#063729"/>
        </marker>
        <marker id="arrowEmerald" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#009B4D"/>
        </marker>
        <marker id="arrowGold" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#C99A2E"/>
        </marker>
        <marker id="arrowGoldBack" markerWidth="8" markerHeight="8" refX="1" refY="4" orient="auto">
          <path d="M8,1 L1,4 L8,7 Z" fill="#C99A2E"/>
        </marker>
      </defs>

      <!-- INPUT LAYER -->
      <rect x="18" y="10" width="724" height="50" rx="8" fill="#EEF3F0" stroke="#063729" stroke-width="1.4"/>
      <text x="34" y="30" font-size="11.5" font-weight="700" fill="#063729">NGUỒN DỮ LIỆU ĐẦU VÀO</text>
      <text x="34" y="47" font-size="10.2" fill="#374C43">
        1.350 hồ sơ SME &amp; Hộ kinh doanh (SQLite: dòng tiền 26 tuần, sao kê, hóa đơn điện tử, công nợ, TSĐB) + Sự kiện thực tế (Call-Note / What-If)
      </text>

      <!-- ARROWS TO T1 & T2 -->
      <line x1="190" y1="60" x2="190" y2="86" stroke="#C99A2E" stroke-width="1.8" marker-end="url(#arrowGold)"/>
      <line x1="540" y1="60" x2="540" y2="86" stroke="#063729" stroke-width="1.8" marker-end="url(#arrowForest)"/>

      <!-- TANG 1: 3 LOCAL ML -->
      <rect x="18" y="88" width="318" height="148" rx="9" fill="#FFFDF8" stroke="#C99A2E" stroke-width="1.8"/>
      <rect x="18" y="88" width="318" height="26" rx="8" fill="#C99A2E"/>
      <text x="29" y="105" font-size="10.6" font-weight="700" fill="#FFFFFF">TẦNG 1: 3 MODEL ML LOCAL (&lt; 3 MB · &lt; 50ms)</text>

      <rect x="29" y="122" width="296" height="32" rx="5" fill="#FFF8E8" stroke="#E5CC8F"/>
      <text x="38" y="136" font-size="10" font-weight="700" fill="#6F4F09">1. Seasonal Forecaster (Chu kỳ mùa vụ)</text>
      <text x="38" y="149" font-size="8.9" fill="#5A4E33">Phát hiện hụt tiền sau đỉnh T12 → T1–T2 (-14,8%) tránh từ chối oan</text>

      <rect x="29" y="159" width="296" height="32" rx="5" fill="#FFF8E8" stroke="#E5CC8F"/>
      <text x="38" y="173" font-size="10" font-weight="700" fill="#6F4F09">2. LightGBM + SHAP (Uy tín thay thế HKD)</text>
      <text x="38" y="186" font-size="8.9" fill="#5A4E33">Chấm điểm từ cash_runway &amp; HĐĐT (không dùng cột CIC/BCTC)</text>

      <rect x="29" y="196" width="296" height="32" rx="5" fill="#FFF8E8" stroke="#E5CC8F"/>
      <text x="38" y="210" font-size="10" font-weight="700" fill="#6F4F09">3. Isolation Forest (Bắt bất thường đa chiều)</text>
      <text x="38" y="223" font-size="8.9" fill="#5A4E33">Nhận diện rút vốn chủ, 20 HKD R-19b &amp; chuỗi giao dịch lách ngưỡng</text>

      <!-- TANG 2: DETERMINISTIC CORE -->
      <rect x="414" y="88" width="328" height="148" rx="9" fill="#F6FAF8" stroke="#063729" stroke-width="1.8"/>
      <rect x="414" y="88" width="328" height="26" rx="8" fill="#063729"/>
      <text x="425" y="105" font-size="10.6" font-weight="700" fill="#FFFFFF">TẦNG 2: LÕI PYTHON TẤT ĐỊNH (0% SAI SỐ)</text>

      <rect x="425" y="122" width="306" height="32" rx="5" fill="#FFFFFF" stroke="#BFD4C9"/>
      <text x="434" y="136" font-size="10" font-weight="700" fill="#063729">Tính dòng tiền B(k) 26 tuần &amp; 10 Luật Phụ lục A</text>
      <text x="434" y="149" font-size="8.9" fill="#415B50">Đối soát chuẩn 50/50 &amp; 684/684; tách thâm hụt thực vs đệm an toàn</text>

      <rect x="425" y="159" width="306" height="32" rx="5" fill="#FFFFFF" stroke="#BFD4C9"/>
      <text x="434" y="173" font-size="10" font-weight="700" fill="#063729">Cổng Rủi ro R-19 / R-19b &amp; So sánh VPBank Alt</text>
      <text x="434" y="186" font-size="8.9" fill="#415B50">Chặn lỗ cấu trúc (SME0007), cờ 20 HKD R-19b, lãi hòa vốn RM</text>

      <rect x="425" y="196" width="306" height="32" rx="5" fill="#FFFFFF" stroke="#BFD4C9"/>
      <text x="434" y="210" font-size="10" font-weight="700" fill="#063729">Định lượng: SciPy MILP (R-18) + Monte Carlo CFaR</text>
      <text x="434" y="223" font-size="8.9" fill="#415B50">Tối ưu ghép 2 gói chi phí thấp &amp; dải rủi ro P50 / P90 / P95</text>

      <!-- BIDIRECTIONAL ARROW BETWEEN T1 & T2 -->
      <line x1="338" y1="158" x2="412" y2="158" stroke="#C99A2E" stroke-width="2" marker-start="url(#arrowGoldBack)" marker-end="url(#arrowGold)"/>
      <text x="375" y="146" text-anchor="middle" font-size="8.2" font-weight="700" fill="#8A6512">Tín hiệu</text>
      <text x="375" y="173" text-anchor="middle" font-size="8.2" font-weight="700" fill="#8A6512">không ghi đè</text>

      <!-- ARROW FROM T2 TO T3 -->
      <line x1="572" y1="236" x2="572" y2="262" stroke="#009B4D" stroke-width="2" marker-end="url(#arrowEmerald)"/>
      <text x="582" y="253" font-size="8.6" font-weight="700" fill="#007A3D">Read-only Tools &amp; Số liệu đã xác thực</text>

      <!-- TANG 3: LLM GATEWAY + LEGAL CRITIC -->
      <rect x="18" y="264" width="724" height="96" rx="9" fill="#F2FBF6" stroke="#009B4D" stroke-width="1.8"/>
      <rect x="18" y="264" width="724" height="25" rx="8" fill="#009B4D"/>
      <text x="30" y="281" font-size="11" font-weight="700" fill="#FFFFFF">
        TẦNG 3: LLM GATEWAY (Gemini Chính [store=False] → OpenAI Dự Phòng → Deterministic Safety Net)
      </text>

      <rect x="30" y="297" width="342" height="53" rx="6" fill="#FFFFFF" stroke="#A7DEC0"/>
      <text x="42" y="313" font-size="10.2" font-weight="700" fill="#063729">3A. Financial Advisory (Biên dịch Số liệu)</text>
      <text x="42" y="328" font-size="9.1" fill="#374C43">• Dual-Persona: Chủ HKD (dễ hiểu) vs Credit Reviewer (chuyên sâu)</text>
      <text x="42" y="341" font-size="9.1" fill="#374C43">• What-If tương tác &amp; RM Call-Note Parser → Scenario Snapshot</text>

      <rect x="388" y="297" width="342" height="53" rx="6" fill="#FFFFFF" stroke="#A7DEC0"/>
      <text x="400" y="313" font-size="10.2" font-weight="700" fill="#063729">3B. Legal &amp; Compliance Critic (Pháp lý &amp; Pháp chế)</text>
      <text x="400" y="328" font-size="9.1" fill="#374C43">• Versioned Legal RAG (Luật 32/2024, TT 39/29, TT 31/2024, PDPL 91/2025)</text>
      <text x="400" y="341" font-size="9.1" fill="#374C43">• PII-First → Injection Scan → Cách ly số user → verify_numbers()</text>

      <!-- ARROW T3 TO T4 -->
      <line x1="380" y1="360" x2="380" y2="384" stroke="#063729" stroke-width="2" marker-end="url(#arrowForest)"/>

      <!-- TANG 4: HUMAN IN THE LOOP & AUDIT -->
      <rect x="18" y="386" width="724" height="52" rx="8" fill="#063729"/>
      <text x="32" y="405" font-size="10.8" font-weight="700" fill="#F5D98E">
        TẦNG 4: KIỂM SOÁT CON NGƯỜI (MAKER–CHECKER) &amp; CHUỖI AUDIT SHA-256
      </text>
      <text x="32" y="423" font-size="9.6" fill="#FFFFFF">
        Consent C1/C2 + Right-to-Withdraw → RM Maker trình duyệt → Checker duyệt 4 mắt (HTTP 403/409, Re-Masking) → Lưu nhãn Offline Retraining
      </text>
    </svg>
  </div>

  <div class="grid-3">
    <div class="card card-forest">
      <h3>1. 0% Ảo giác Số liệu</h3>
      <p>LLM không tự cộng trừ hay bịa lãi suất. Mọi con số đều do Lõi Python tính và đi qua <code>verify_numbers()</code> trước khi ra giao diện.</p>
    </div>
    <div class="card card-gold">
      <h3>2. ML Bổ trợ, Không Ghi đè</h3>
      <p>3 model ML chỉ cung cấp cảnh báo mùa vụ, điểm HKD và bất thường; tuyệt đối không sửa công thức dòng tiền hay 10 luật Phụ lục A.</p>
    </div>
    <div class="card card-crimson">
      <h3>3. Con người Giữ Quyền Cuối</h3>
      <p>Hệ thống không bao giờ tự duyệt vay hay giải ngân (tuân thủ Điều 101 Luật TCTD 32/2024); mọi tư vấn ẩn trước khi Checker duyệt.</p>
    </div>
  </div>

  <!-- ==================== TRANG 2 ==================== -->
  <div class="page-break"></div>

  <div class="section-title" style="margin-top:0;">
    <span class="section-pill">PHẦN 2</span>
    <span>Giải thích Cơ chế Từng Tầng (Kèm Ví dụ Thực tế)</span>
  </div>

  <div class="layer-box">
    <div class="layer-head">
      <strong>Tầng 1 — 3 Model ML Local (Học quy luật dữ liệu, 0 đồng chi phí)</strong>
      <span class="tag tag-gold">LightGBM · Scikit-learn · &lt; 50ms</span>
    </div>
    <ul class="compact">
      <li><strong>Model #1 — Seasonal Forecaster (Dự báo chu kỳ mùa vụ):</strong> <em>Ví dụ:</em> Một quán kem đắt hàng mùa hè và vắng khách mùa đông, hoặc cửa hàng bán đỉnh tháng 12 rồi tụt <code>-14,8%</code> vào tháng 1–2. Nếu hệ thống nhìn bảng phẳng không hiểu chu kỳ sẽ tưởng doanh nghiệp suy kiệt và từ chối oan vốn nhập hàng chuẩn bị cho mùa cao điểm. Model tạo lớp phủ mùa vụ giúp nhận diện đúng bản chất chu kỳ.</li>
      <li><strong>Model #2 — LightGBM + SHAP (Chấm điểm rủi ro thay thế cho Hộ kinh doanh):</strong> <em>Ví dụ:</em> Hộ kinh doanh nhỏ thường thiếu báo cáo tài chính (BCTC) kiểm toán như công ty lớn. Model phân tích hành vi thực tế qua số tháng duy trì tiền mặt (<code>cash_runway</code>), lịch sử hóa đơn điện tử và biến động thu chi để chấm điểm uy tín thay cho BCTC, kèm chỉ số SHAP giải thích rõ yếu tố tăng/giảm rủi ro.</li>
      <li><strong>Model #3 — Isolation Forest (Bắt chuỗi bất thường đa chiều):</strong> <em>Ví dụ:</em> Nếu chỉ viết quy tắc cứng <code>if giao_dịch &gt; 100 triệu</code> thì dễ bị lách bằng cách chia nhỏ thành nhiều giao dịch 50 triệu. Isolation Forest tự học mật độ hành vi bình thường đa chiều (tần suất, quy mô, rút vốn chủ, tỷ lệ nợ cũ) để cô lập chuỗi hành vi lạc loài mà quy tắc tĩnh bỏ sót.</li>
    </ul>
  </div>

  <div class="layer-box">
    <div class="layer-head">
      <strong>Tầng 2 — Lõi Python Tất định (Chốt chặn Toán học &amp; Luật Cứng)</strong>
      <span class="tag">100% Minh bạch · Truy vết từng đồng</span>
    </div>
    <ul class="compact">
      <li>Tính chính xác số dư 26 tuần <code>B(k)</code> (<code>50/50</code> practice set), tách <strong>thâm hụt thực tế</strong> với <strong>đệm an toàn</strong> (14 ngày chi phí vận hành, tối thiểu 30 triệu VND) và lọc 10 luật Phụ lục A (<code>684/684</code>).</li>
      <li>Áp dụng <strong>SciPy MILP (<code>R-18</code>)</strong> ghép tối đa 2 gói sản phẩm chi phí thấp nhất khi 1 gói chưa đủ hạn mức, kết hợp <strong>Monte Carlo CFaR (P50/P90/P95)</strong> đo dải rủi ro nguồn trả nợ và cổng chặn <code>R-19 / R-19b</code>.</li>
    </ul>
  </div>

  <div class="layer-box">
    <div class="layer-head">
      <strong>Tầng 3 — LLM Gateway, Pháp chế &amp; Vòng lặp Dữ liệu An toàn</strong>
      <span class="tag tag-crimson">Gemini → OpenAI Fallback · Versioned Legal RAG</span>
    </div>
    <ul class="compact">
      <li><strong>Biên dịch &amp; Pháp chế:</strong> Dùng <code>Gemini</code> (chế độ không lưu prompt <code>store=False</code>) làm chính, tự động chuyển <code>OpenAI</code> khi quá tải, và rơi về mẫu tất định nếu mất mạng. Tra cứu điều khoản trực tiếp từ kho <strong>Versioned Legal RAG</strong> (Luật 32/2024, TT 39/2016 + TT 29/2026, TT 31/2024, PDPL 91/2025) để cập nhật luật tức thì không cần fine-tune.</li>
      <li><strong>Dữ liệu thời gian thực &amp; Học lại từ ca đánh giá sai:</strong> Sự kiện mới (call-note, hóa đơn mới) kích hoạt tính lại qua API khi vượt ngưỡng; mọi ca bị Checker từ chối được lưu vào chuỗi <strong>Audit SHA-256</strong> để lọc nhiễu và huấn luyện lại định kỳ (<em>Offline Retraining</em>), tuyệt đối không tự học online gây lệch chuẩn ngân hàng.</li>
    </ul>
  </div>

  <div class="section-title">
    <span class="section-pill">PHẦN 2B</span>
    <span>Minh họa Hệ thống trên 4 Ca Demo Chính thức (Từ SQLite 1.350 Hồ sơ)</span>
  </div>

  <div class="grid-2">
    <div class="card card-emerald">
      <div class="demo-case-title">
        <strong>Ca 1: SME0009 — Việt An Đồng Bằng (FMCG)</strong>
        <span class="tag">Thị trường</span>
      </div>
      <p>
        • <strong>Nhu cầu tuần 4:</strong> <code>5,306 tỷ VND</code> (thâm hụt <code>4,960 tỷ</code> + đệm <code>345,8M</code>).<br/>
        • <strong>Kết quả AI Flow:</strong> Gói #1 Vietcombank thế chấp tồn kho <code>15,16 tỷ</code> + <strong>Thẻ VPBank Alternative #2</strong> (lãi hòa vốn cạnh tranh nội bộ RM: <code>≤ 9,77%/năm</code>).
      </p>
    </div>
    <div class="card card-forest">
      <div class="demo-case-title">
        <strong>Ca 2: SME1091 — Thịnh Nguyên Đồng Bằng (Cơ khí)</strong>
        <span class="tag">Chỉ VPBank</span>
      </div>
      <p>
        • <strong>Nhu cầu tuần 4:</strong> <code>4,035 tỷ VND</code> (CIC nhóm 2, công nợ xác nhận <code>5,519 tỷ</code>).<br/>
        • <strong>What-If +2 tuần:</strong> Khách chậm trả khiến nhu cầu tăng lên <code>8,001 tỷ VND</code> → chuyển sang <code>PARTIAL_PLUS_OWNER</code> và ghim thẳng kịch bản vào gói trình Checker.
      </p>
    </div>
    <div class="card card-crimson">
      <div class="demo-case-title">
        <strong>Ca 3: SME0007 — Hoàng Long Biên Hòa (Logistics)</strong>
        <span class="tag tag-crimson">Chặn R-19</span>
      </div>
      <p>
        • <strong>Tình trạng:</strong> Có TSĐB BĐS <code>6,698 tỷ</code> &amp; CIC 1, nhưng biên gộp <code>15,24%</code> &lt; OpEx <code>25,14%</code>, âm lũy tiến tới tuần 26 (<code>-3,077 tỷ</code>).<br/>
        • <strong>Kết quả:</strong> Chặn cứng <code>DO_NOT_BORROW_STRUCTURAL</code> (Khuyên không vay).
      </p>
    </div>
    <div class="card card-gold">
      <div class="demo-case-title">
        <strong>Ca 4: SME1338 — Hộ kinh doanh An Đạt (Dịch vụ B2B)</strong>
        <span class="tag tag-gold">Khẩn 2 ngày</span>
      </div>
      <p>
        • <strong>Nhu cầu tuần 1:</strong> <code>368 triệu VND</code>, hạn chi <code>05/12/2026</code> (chỉ còn <strong>2 ngày</strong>).<br/>
        • <strong>Điểm nhấn:</strong> Gói <code>P-VPB-HKD</code> (HĐĐT) + khóa cảnh báo SLA (3 ngày &gt; 2 ngày, <code>HTTP 409</code>) + dự thảo PA sử dụng vốn theo Điều 102(1) Luật TCTD 32/2024.
      </p>
    </div>
  </div>

  <!-- ==================== TRANG 3 ==================== -->
  <div class="page-break"></div>

  <div class="section-title" style="margin-top:0;">
    <span class="section-pill">PHẦN 3</span>
    <span>Bộ Câu hỏi Tham vấn Chuyên gia / Mentor (Xác nhận Kiến trúc &amp; Thực chiến Ngân hàng)</span>
  </div>

  <div class="intro-banner">
    <strong>Mục tiêu buổi tham vấn:</strong> (1) Xác nhận tính đúng đắn và khả thi của <strong>kiến trúc AI Flow 3 tầng</strong> để chốt đóng băng thiết kế; (2) Thu thập <strong>kinh nghiệm vận hành tín dụng &amp; pháp chế thực tế</strong> tại ngân hàng (những ngưỡng đánh đổi ngoài dữ liệu giả lập) nhằm chuẩn hóa vào hệ thống.
  </div>

  <div class="section-title" style="font-size:10pt; border-bottom-color:var(--emerald); margin:4px 0 5px;">
    <span>Nhóm A — Xác nhận Cấu trúc Hệ thống &amp; Luồng AI Flow</span>
  </div>

  <div class="q-block">
    <div class="q-title">A1. Tách tuyệt đối Lõi tính toán cố định khỏi Tầng AI Ngôn ngữ (LLM)</div>
    <div class="q-ask">
      “Bên em tách riêng toàn bộ phép tính dòng tiền 26 tuần và điều kiện vay bằng công thức Python cố định, tuyệt đối không cho LLM tự tính mà chỉ dùng để diễn giải và đối chiếu điều khoản luật. Theo thực tế thẩm định ngân hàng, ranh giới cứng này đã chuẩn chưa hay khâu nào RM cần độ linh hoạt cao hơn?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Xác nhận kiến trúc Hybrid (0% bịa số) và xác định vùng được phép linh hoạt khi RM làm việc với khách hàng.</div>
  </div>

  <div class="q-block">
    <div class="q-title">A2. Độ bao phủ của 3 Model ML (Mùa vụ · Uy tín HKD · Bất thường)</div>
    <div class="q-ask">
      “Với phân khúc Hộ kinh doanh thiếu BCTC chuẩn, bọn em dùng 3 mô hình nhẹ đánh giá chu kỳ mùa vụ, chấm điểm từ sao kê/hóa đơn điện tử (không dùng CIC) và bắt chuỗi hành vi bất thường đa chiều. Trong thực tế đánh giá HKD tại Việt Nam, còn tín hiệu dòng tiền nào quan trọng nhất mà mô hình hay bỏ sót không ạ?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Xác nhận bộ feature cho LightGBM &amp; Isolation Forest (trước khi train checkpoint chính thức).</div>
  </div>

  <div class="q-block">
    <div class="q-title">A3. Vòng lặp học lại từ ca sai (Offline Retraining) &amp; Chống thiên kiến RM</div>
    <div class="q-ask">
      “Để tránh rủi ro lệch chuẩn, bên em không cho AI tự học trực tuyến mà lưu các ca bị Maker/Checker điều chỉnh hoặc từ chối vào chuỗi Audit để huấn luyện lại định kỳ. Thực tế vận hành, ngân hàng lọc nhiễu thế nào để mô hình không học nhầm thói quen chủ quan của từng RM?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Tiêu chuẩn lưu nhãn phản hồi trong Audit SHA-256 và quy trình quản trị model (Model Governance).</div>
  </div>

  <div class="q-block">
    <div class="q-title">A4. Kiểm soát ngưỡng cảnh báo giả (Alert Fatigue) cho mô hình Bất thường</div>
    <div class="q-ask">
      “Khi kết hợp Isolation Forest với quy tắc cứng để phát hiện bất thường dòng tiền, tỷ lệ cảnh báo nhầm bao nhiêu thì RM không bị ‘nhờn cảnh báo’, và nên giải thích lý do bất thường ở mức độ nào để RM kiểm tra ngay thay vì bỏ qua?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Ngưỡng <code>contamination</code> của Model #3 và cách trình bày lý do cảnh báo trên giao diện RM.</div>
  </div>

  <div class="section-title" style="font-size:10pt; border-bottom-color:var(--gold); margin:6px 0 5px;">
    <span>Nhóm B — Kinh nghiệm Thực chiến Tín dụng, SLA &amp; Pháp lý Ngân hàng</span>
  </div>

  <div class="q-block group-b">
    <div class="q-title">B1. Xử lý 20 HKD thâm hụt dai dẳng (R-19b) &amp; Doanh nghiệp lỗ có TSĐB tốt (SME0007)</div>
    <div class="q-ask">
      “Trong dữ liệu có nhóm HKD biên gộp dương nhưng dòng tiền 26 tuần không tự hồi phục và dư nợ cũ cao (~3 lần doanh thu), hoặc DN đang lỗ vận hành nhưng có bất động sản thế chấp (như SME0007). Thực tế ngân hàng sẽ chặn cứng để tránh đảo nợ ngầm hay cho vay có điều kiện kèm cơ cấu kỳ hạn?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Ngưỡng hành xử của cổng <code>R-19</code> và <code>R-19b</code> cho đúng khẩu vị rủi ro VPBank.</div>
  </div>

  <div class="q-block group-b">
    <div class="q-title">B2. Giải ngân khẩn 48 giờ (SME1338) vs Kiểm soát 4 Mắt &amp; Luật TCTD 32/2024</div>
    <div class="q-ask">
      “Với món vay vốn lưu động HKD ≤ 400 triệu (vẫn phải chứng minh mục đích &amp; nguồn trả nợ theo Điều 102(1) Luật 32/2024, không miễn như vay đời sống của TT 29/2026), nếu khách cần tiền trong 2 ngày nhưng duyệt 4 mắt mất 3 ngày: mẫu phương án rút gọn tự điền từ HĐĐT + e-KYC/OTP có đủ qua kiểm toán NHNN và kịp SLA không?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Cách xử lý thực tế cho khóa cảnh báo SLA (<code>HTTP 409</code>) trên Ca demo #4 <code>SME1338</code>.</div>
  </div>

  <div class="q-block group-b">
    <div class="q-title">B3. Kỷ luật định giá theo rủi ro (RAROC) trên ca so sánh thị trường (SME0009)</div>
    <div class="q-ask">
      “Khi sản phẩm của ngân hàng đứng thứ 2 sau đối thủ, hệ thống tính ra mức lãi suất hòa vốn cạnh tranh (ví dụ ≤ 9,77%/năm) và chỉ hiển thị ở màn hình nội bộ của RM (ẩn hoàn toàn với khách hàng). Việc hiển thị này có dễ dẫn tới lạm dụng xin giảm lãi phá sàn RAROC trong thực tế không ạ?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Quy tắc ẩn/hiện thông số định giá nội bộ theo vai trò (<code>rm</code> vs <code>sme</code> vs <code>credit_checker</code>).</div>
  </div>

  <div class="q-block group-b">
    <div class="q-title">B4. Tuân thủ Luật Bảo vệ DLCN 91/2025 &amp; Cục A05 khi dùng LLM thương mại</div>
    <div class="q-ask">
      “Dù hệ thống đã che PII (MST, SĐT, CCCD, STK) và bật chế độ không lưu dữ liệu (<code>store=False</code>) khi gọi API Gemini/OpenAI, thực tế ngân hàng tại Việt Nam chấp nhận phương án Enterprise Zero-Retention kèm hồ sơ DPIA/TIA nộp Cục A05, hay bắt buộc triển khai LLM trên hạ tầng VPC/on-premise trong nước?”
    </div>
    <div class="q-goal">→ <em>Cần chốt:</em> Lộ trình triển khai hạ tầng LLM từ MVP Vòng 2 lên Production thực tế tại ngân hàng.</div>
  </div>

  <!-- ==================== TRANG 4 ==================== -->
  <div class="page-break"></div>

  <div class="section-title" style="margin-top:0;">
    <span class="section-pill">PHẦN 4</span>
    <span>Phiếu Ghi nhận Xác nhận &amp; Kinh nghiệm Thực chiến từ Mentor</span>
  </div>

  <p style="margin:0 0 6px; font-size:8.7pt; color:var(--muted);">
    Điền trực tiếp kết luận trong buổi trao đổi để làm căn cứ chốt cấu hình kỹ thuật và cập nhật vào tài liệu hệ thống.
  </p>

  <table class="signoff">
    <thead>
      <tr>
        <th style="width:7%;">Mã</th>
        <th style="width:27%;">Nội dung tham vấn</th>
        <th style="width:18%;">Trạng thái chốt</th>
        <th style="width:48%;">Ý kiến, ngưỡng số liệu &amp; kinh nghiệm thực chiến từ Mentor</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>A1</strong></td>
        <td>Tách Lõi Python cố định khỏi LLM (0% bịa số)</td>
        <td>☐ Đồng ý<br/>☐ Cần chỉnh</td>
        <td class="notes-cell">Ghi nhận điểm cần linh hoạt cho RM (nếu có):</td>
      </tr>
      <tr>
        <td><strong>A2</strong></td>
        <td>3 Model ML (Mùa vụ, HKD không CIC, Bất thường)</td>
        <td>☐ Đồng ý<br/>☐ Bổ sung feature</td>
        <td class="notes-cell">Chỉ báo dòng tiền thực chiến cần thêm:</td>
      </tr>
      <tr>
        <td><strong>A3</strong></td>
        <td>Offline Retraining từ Audit &amp; chống thiên kiến RM</td>
        <td>☐ Đồng ý<br/>☐ Cần chỉnh</td>
        <td class="notes-cell">Cách lọc nhiễu / chọn ca chuẩn để retrain:</td>
      </tr>
      <tr>
        <td><strong>A4</strong></td>
        <td>Ngưỡng cảnh báo &amp; giải thích cho RM (Alert Fatigue)</td>
        <td>☐ Đồng ý<br/>☐ Cần chỉnh</td>
        <td class="notes-cell">Tỷ lệ cảnh báo giả tối đa &amp; cách hiển thị:</td>
      </tr>
      <tr>
        <td><strong>B1</strong></td>
        <td>Xử lý HKD thâm hụt dai dẳng (R-19b) &amp; DN lỗ có TSĐB</td>
        <td>☐ Chặn cứng<br/>☐ Có điều kiện</td>
        <td class="notes-cell">Khẩu vị rủi ro &amp; điều kiện cơ cấu kỳ hạn:</td>
      </tr>
      <tr>
        <td><strong>B2</strong></td>
        <td>Ca khẩn 48h (SME1338) vs 4 mắt &amp; Điều 102(1)</td>
        <td>☐ Luồng e-KYC<br/>☐ Giữ khóa SLA</td>
        <td class="notes-cell">Phương án sử dụng vốn rút gọn &amp; xử lý SLA:</td>
      </tr>
      <tr>
        <td><strong>B3</strong></td>
        <td>Hiển thị lãi hòa vốn nội bộ RM (SME0009 — RAROC)</td>
        <td>☐ Chỉ hiện RM<br/>☐ Ẩn / đổi ngưỡng</td>
        <td class="notes-cell">Cơ chế kiểm soát ngoại lệ định giá:</td>
      </tr>
      <tr>
        <td><strong>B4</strong></td>
        <td>PDPL 91/2025 &amp; Cục A05 (Zero-Retention vs VPC VN)</td>
        <td>☐ API + TIA A05<br/>☐ VPC trong nước</td>
        <td class="notes-cell">Khuyến nghị cho MVP &amp; Production Roadmap:</td>
      </tr>
    </tbody>
  </table>

  <div class="summary-box">
    <strong>TỔNG KẾT CHỐT PHIÊN LÀM VIỆC (Ngày trao đổi: ____ / ____ / 2026 · Mentor: _______________________):</strong>
    <div style="margin-top:8px; font-size:8.5pt; color:#7D9188;">
      1. Các thay đổi kiến trúc / ngưỡng quy tắc bắt buộc cập nhật vào Code &amp; BRD:<br/><br/>
      2. Điểm mạnh nhất của giải pháp cần nhấn mạnh trong Demo &amp; Presentation:
    </div>
  </div>

  <div class="footer-line">
    <span><strong>CashCompass</strong> — Team VINfinity (Hack4Biz 2026 Round 2)</span>
    <span>Theme Kit v1.0 · Tài liệu lưu hành nội bộ &amp; tham vấn chuyên gia</span>
  </div>

</body>
</html>
"""


def main() -> None:
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    TMP_HTML.write_text(build_html(), encoding="utf-8")

    browser = _find_browser()
    file_url = TMP_HTML.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        file_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(
            f"Xuất PDF thất bại (code={res.returncode}): {res.stderr or res.stdout}"
        )
    print(f"OK: Generated {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
