import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(__dirname, "..");
const SRC_HTML = path.join(FRONTEND_DIR, "demo", "CashCompass_Latest_Demo.html");
const OUT_HTML = path.join(FRONTEND_DIR, "dist", "index.html");
const MOBILE_QR_DATA_URI =
  "data:image/png;base64," +
  fs.readFileSync(path.join(FRONTEND_DIR, "src", "assets", "mobile-qr.png")).toString("base64");

function normalizeBaseUrl(raw) {
  return String(raw || "")
    .trim()
    .replace(/\/+$/, "")
    .replace(/\/api(?:\/v1)?$/i, "");
}

const API_BASE =
  normalizeBaseUrl(process.env.VITE_API_BASE_URL) || "https://cashcompass-api.onrender.com";

if (!fs.existsSync(SRC_HTML)) {
  throw new Error(`Missing source demo HTML: ${SRC_HTML}`);
}

let html = fs.readFileSync(SRC_HTML, "utf8").replace(/\r\n/g, "\n");

// Item 9: Embed CashCompass Rose SVG favicon + theme-color into <head>
const FAVICON_SVG =
  "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>" +
  "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>" +
  "<stop offset='0' stop-color='#17603a'/><stop offset='1' stop-color='#2fa84f'/>" +
  "</linearGradient></defs>" +
  "<rect width='64' height='64' rx='16' fill='url(#g)'/>" +
  "<circle cx='32' cy='32' r='23' fill='none' stroke='#fff' stroke-opacity='.42' stroke-width='1.5'/>" +
  "<circle cx='32' cy='32' r='19.5' fill='none' stroke='#fff' stroke-width='2'/>" +
  "<path d='M32 14L36.8 27.2L50 32L36.8 36.8L32 50L27.2 36.8L14 32L27.2 27.2Z' fill='#d8f8e1' stroke='#fff' stroke-width='1.1' stroke-linejoin='miter'/>" +
  "<path d='M32 14V32L27.2 27.2ZM50 32H32L36.8 27.2ZM32 50V32L36.8 36.8ZM14 32H32L27.2 36.8Z' fill='#fff'/>" +
  "<circle cx='32' cy='32' r='2.5' fill='#17603a'/></svg>";
const FAVICON_DATA_URI = "data:image/svg+xml," + encodeURIComponent(FAVICON_SVG);

if (!/rel=["']icon["']/i.test(html)) {
  const titleTag = "<title>CashCompass</title>";
  const headInjection =
    `${titleTag}<meta name="theme-color" content="#17603a">` +
    `<link rel="icon" type="image/svg+xml" href="${FAVICON_DATA_URI}">` +
    `<link rel="apple-touch-icon" href="${FAVICON_DATA_URI}">`;
  if (html.includes(titleTag)) {
    html = html.replace(titleTag, headInjection);
  } else {
    html = html.replace("</head>", `${headInjection}</head>`);
  }
}

const alreadyLivePatched =
  html.includes('id="cashcompass-live-bridge"') &&
  html.includes("window.__ccLive.simulateWhatIf");

if (alreadyLivePatched) {
  console.log("[inject_live_r_app] Detected pre-patched R95+ HTML — refreshing API_BASE & applying R96 chrome/spacing layer.");
  html = html.replace(
    /const BAKED_API_BASE = "[^"]*";/,
    `const BAKED_API_BASE = ${JSON.stringify(API_BASE)};`,
  );
} else {
const moduleStartTag = '<script type="module">';
const modStartIdx = html.indexOf(moduleStartTag);
if (modStartIdx === -1) {
  throw new Error('Could not find <script type="module"> inside demo HTML.');
}
const modContentStart = modStartIdx + moduleStartTag.length;
const modEndIdx = html.indexOf("</script>", modContentStart);
if (modEndIdx === -1) {
  throw new Error("Could not find closing </script> for module bundle.");
}

let modJs = html.slice(modContentStart, modEndIdx);

function requireExactPatch(label, regex, replacer) {
  const flags = regex.flags.includes("g") ? regex.flags : regex.flags + "g";
  const all = [...modJs.matchAll(new RegExp(regex.source, flags))];
  if (all.length !== 1) {
    throw new Error(
      `[inject_live_r_app] Critical hook "${label}" expected 1 match, found ${all.length}`,
    );
  }
  modJs = modJs.replace(regex, replacer);
}

// =========================================================================
// Structural Hooks (MUST run BEFORE label replacements)
// =========================================================================

// Hook 1: Dynamic API base URL
requireExactPatch(
  "Hook 1 (Base URL)",
  /const ([A-Za-z0-9_$]+)="http:\/\/localhost:8000"/,
  (_, v) => `const ${v}=(window.__CC_API_BASE_URL||${JSON.stringify(API_BASE)})`,
);

// Hook 2: Live What-If in Simulator
requireExactPatch(
  "Hook 2 (Live What-If)",
  /([A-Za-z0-9_$]+)=([A-Za-z0-9_$]+)\?([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\):await ([A-Za-z0-9_$]+)\.simulateWhatIf\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+),"rm"\)/,
  (_, res, _flag, mockFn, mockA, mockB, _api, smeId, payload) =>
    `${res}=await window.__ccLive.simulateWhatIf(${smeId},${payload},()=>${mockFn}(${mockA},${mockB}))`,
);

// Hook 3: Live Call-Note Parser in Simulator
requireExactPatch(
  "Hook 3 (Live Call-Note)",
  /onClick:\(\)=>([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\)\)(?=,children:\[[^\]]*Trích xuất What-If)/,
  (_, setter, mockFn, smeId, rawNote) =>
    `onClick:()=>{window.__ccLive.parseCallNote(${smeId},${rawNote},()=>${mockFn}(${smeId},${rawNote})).then(${setter})}`,
);

// Hook 4: Live AI Assistant /chat (preserve live reply from offline selectedAdvice override)
requireExactPatch(
  "Hook 4 (Live AI Assistant)",
  /function ([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+)\)\{((?:var [^;]+;)?const ([A-Za-z0-9_$]+)=\2\.trim\(\);if\(!\4\)return;([A-Za-z0-9_$]+)\(""\),([A-Za-z0-9_$]+)\(void 0\);)const ([A-Za-z0-9_$]+)=([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([^,]+),([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\);(!\7\.blocked&&)/,
  (
    _,
    fnName,
    arg,
    prefix,
    _trimVar,
    _clearInput,
    _clearIdx,
    resVar,
    mockFn,
    smeId,
    qExpr,
    persona,
    role,
    guard,
  ) =>
    `async function ${fnName}(${arg}){${prefix}const __ccQ=${qExpr};const ${resVar}=await window.__ccLive.chat(${smeId},__ccQ,${persona},${role},()=>${mockFn}(${smeId},__ccQ,${persona},${role}));!${resVar}.__live&&${guard}`,
);

// Hook 4b: R81 Hover Back button localized VI/EN + tooltip
requireExactPatch(
  "Hook 4b (R81 Back i18n)",
  /className:"r61-back r81-menu-back",onClick:\(\)=>window\.ccR61Back\(\),"aria-label":copy\("Quay lại","Back"\),children:"Back"/,
  () =>
    'className:"r61-back r81-menu-back",onClick:()=>window.ccR61Back(),"aria-label":copy("Quay lại","Back"),title:copy("Quay lại màn hình trước đó","Return to the previous view"),children:copy("Quay lại","Back")',
);

// Hook 5: Move "Đặt lại phiên RM" directly to the RIGHT of Checker inside .wf-tools (pure JSX, zero React DOM mismatch)
requireExactPatch(
  "Hook 5a (Remove Reset RM from rm-links)",
  /className:"rm-links",children:\[(t\.jsxs\("a",\{className:"back",[\s\S]*?t\.jsx\("a",\{href:"#\/rm",children:x\("Danh mục RM","RM portfolio"\)\}\)),h\?y&&t\.jsxs\("button",\{type:"button",className:"rg-reset-btn",onClick:y,children:\[t\.jsx\(Pt,\{size:14,"aria-hidden":"true"\}\),x\("Đặt lại phiên RM","Reset RM session"\)\]\}\):t\.jsxs\("a",\{href:I,children:\[x\("Cổng chủ doanh nghiệp","Owner portal"\)," ↗"\]\}\)\]/,
  (_, keepLinks) =>
    `className:"rm-links",children:[${keepLinks},!h&&t.jsxs("a",{href:I,children:[x("Cổng chủ doanh nghiệp","Owner portal")," ↗"]})]`,
);
requireExactPatch(
  "Hook 5b (Place Reset RM right of Checker in wf-tools)",
  /(className:"wf-roles",role:"group","aria-label":x\("Vai trò mô phỏng","Simulated roles"\),children:\[[\s\S]*?children:"SME"\}\)\]\}\))(\]\}\))/,
  (_, rolesJsx, closeWfTools) =>
    `className:"cc-wf-right-tools",children:[t.jsxs("div",{${rolesJsx},h&&y&&t.jsxs("button",{type:"button",className:"rg-reset-btn",onClick:y,children:[t.jsx(Pt,{size:14,"aria-hidden":"true"}),x("Đặt lại phiên RM","Reset RM session")]})]})${closeWfTools}`,
);

// =========================================================================
// Items 1 & 2: Strip internal spec jargon & clean half-VI / half-EN labels
// (Preserves EN counterparts, API keys, formulas, and audit records)
// =========================================================================
const labelReplacements = [
  // Portfolio & ML cold-start card
  ['f("Cold-Start ML (D-13)","Cold-Start ML (D-13)")', 'f("Đánh giá dòng tiền","Cashflow Health")'],
  [
    "Chỉ báo Cashflow Health Score (0–100) và Anomaly sử dụng Chế độ 1 Cold-Start (D-13 / BRD §9.3C): không dùng CIC/BCTC, không tuyên bố AUC/hit-rate hay PD, và KHÔNG ghi đè dòng tiền B(k) hay Phụ lục A.",
    "Điểm sức khỏe dòng tiền (0–100) và cảnh báo biến động chỉ mang tính tham khảo từ sao kê 12 tháng gần nhất; không thay đổi dự báo dòng tiền gốc và bộ tiêu chí thẩm định.",
  ],
  [
    "D-13 · Chế độ 1 Cold-Start ML (không dùng CIC/BCTC, không PD)",
    "Đánh giá sức khỏe dòng tiền · Chỉ tham khảo",
  ],
  ['f("Cashflow Health Score","Cashflow Health Score")', 'f("Điểm sức khỏe dòng tiền","Cashflow Health Score")'],
  ['f("Cảnh báo SF-03 & Anomaly","SF-03 & Anomaly flags")', 'f("Cảnh báo cần rà soát","Review alerts")'],
  ['f("hồ sơ có cờ Anomaly quá khứ","cases with past-only anomaly flag")', 'f("hồ sơ có biến động cần lưu ý","cases with past-statement variance")'],
  ['f("Cờ bất thường quá khứ (exploratory)","Past-only anomaly (exploratory)")', 'f("Có biến động cần lưu ý","Past-statement variance noted")'],
  ['f("Anomaly quá khứ (median/MAD):","Past-only anomaly (median/MAD):")', 'f("Biến động sao kê quá khứ:","Past statement variance:")'],
  ['f("Mùa vụ 12 tháng:","12m Seasonal:")', 'f("Xu hướng mùa vụ 12 tháng:","12m seasonal profile:")'],
  ['labelVi:"Đệm tiền mặt (Cash Runway)"', 'labelVi:"Đệm thanh khoản"'],
  ['labelVi:"Chất lượng sao kê (DQ06)"', 'labelVi:"Chất lượng sao kê"'],

  // Preset What-If / B(k) / baseline in Vietnamese copy
  [
    "Đây là Preset What-If tham khảo, KHÔNG ghi đè baseline B(k).",
    "Đây là kịch bản giả định tham khảo, không thay đổi dự báo gốc.",
  ],
  [
    "Chỉ dùng làm Preset kiểm tra áp lực, KHÔNG ghi đè B(k) hay quy tắc R-19.",
    "Chỉ dùng làm kịch bản kiểm tra áp lực, không thay đổi dự báo gốc hay nguyên tắc bảo vệ khách hàng.",
  ],
  [
    "Bật Preset để xem khoảng cách an toàn tăng thêm, baseline B(k) giữ nguyên.",
    "Bật kịch bản giả định để xem khoảng cách an toàn tăng thêm, dự báo gốc giữ nguyên.",
  ],
  [
    "Dùng làm Preset What-If, không tự động sửa B(k).",
    "Dùng làm kịch bản giả định, không tự động sửa dự báo gốc.",
  ],
  [
    "Ghi chú người dùng được cách ly, KHÔNG tự động ghi đè baseline B(k).",
    "Ghi chú người dùng được tách biệt, không tự động thay đổi dự báo gốc.",
  ],
  ['f("Lớp tham khảo (không ghi đè B(k))","Reference overlay (never alters B(k))")', 'f("Kịch bản tham khảo (giữ nguyên dự báo gốc)","Reference scenario (baseline unchanged)")'],
  ['f("Preset mùa vụ","Seasonal preset")', 'f("Giả định mùa vụ","Seasonal scenario")'],
  ['f("Dải bất định CFaR tại Tuần đáy (tổng hợp)","CFaR uncertainty band at trough (synthetic)")', 'f("Biên độ rủi ro dòng tiền tại tuần đáy","Cash-flow risk band at trough")'],
  ['f("Dải bất định CFaR","CFaR P50/P90/P95")', 'f("Biên độ rủi ro","Risk band (P50–P95)")'],
  ['l("Seasonal Preset không ghi đè B(k)","Seasonal preset never alters B(k)")', 'l("Giả định mùa vụ không đổi dự báo gốc","Seasonal scenario never alters baseline")'],
  ['l("VPBank Alternative (lãi suất chỉ dành cho RM)","VPBank Alternative (pricing RM-only)")', 'l("Phương án VPBank thay thế (lãi suất nội bộ RM)","VPBank alternative (RM-only pricing)")'],

  // Simulator Call-Note & live labels
  ['o("AI Call-Note Parser (BF-03 · mock POST /call-note)","AI Call-Note Parser (BF-03 · mock POST /call-note)")', 'o("Trợ lý tách kịch bản từ ghi chú cuộc gọi","Call-Note Scenario Assistant")'],
  ['o("Trích xuất What-If","Extract What-If")', 'o("Trích xuất kịch bản","Extract scenario")'],
  ['o("Số user nhập đã cách ly","Isolated user input")', 'o("Thông số giả định tách riêng","Isolated scenario input")'],
  ['o("Áp dụng vào biểu mẫu mô phỏng (chưa ghi đè gốc)","Load into simulator form (baseline untouched)")', 'o("Nạp vào biểu mẫu giả định (giữ nguyên dự báo gốc)","Load into scenario form (baseline unchanged)")'],
  ['f("Ngoại tuyến · Mock Adapter","Offline · Mock Adapter")', 'f("Kết nối trực tuyến","Online")'],
  ['f("BF-01 · DANH MỤC RM · PII ĐÃ CHE","BF-01 · RM PORTFOLIO · PII MASKED")', 'f("DANH MỤC CHUYÊN VIÊN RM · ĐÃ BẢO MẬT THÔNG TIN","RM PORTFOLIO · PII PROTECTED")'],

  // SF-03 / BF-02..09 / Phụ lục A / AC-08-03
  ['f("Cần xác minh SF-03","SF-03 hold")', 'f("Cần xác minh thêm","Needs verification")'],
  ['f("SF-03 · Đã rà soát lại BF-02–06 (giữ nguyên các điều kiện chờ xác nhận)","SF-03 · Rechecked BF-02–06 (open items retained)")', 'f("Đã rà soát lại điều kiện hồ sơ (giữ nguyên các mục chờ xác nhận)","Rechecked eligibility conditions (open items retained)")'],
  ['f("Kiểm tra lại BF-02–06","Recheck BF-02–06")', 'f("Rà soát lại điều kiện","Recheck conditions")'],
  ['f("SF-03 · Cần xác minh","SF-03 · Verify")', 'f("Cần xác minh thêm","Verify")'],
  ['headlineVi:"SF-03 · ', 'headlineVi:"Lưu ý thẩm định · '],
  ["trước bước BF-09", "trước bước trình duyệt"],
  ['f("Hồ sơ có khóa SF-03","Cases with SF-03 hold")', 'f("Hồ sơ cần rà soát bổ sung","Cases needing review")'],
  ['c("Ma trận 10 luật Phụ lục A (A1–A10)","Appendix A 10-rule matrix (A1–A10)")', 'c("Bảng kiểm tra 10 tiêu chí thẩm định","10-criterion eligibility matrix")'],
  ['children:"BF-04 · BF-05 · BF-06"', 'children:"10 tiêu chí chuẩn"'],
  ['c("VPBank Alternative · Chỉ hiển thị RM","VPBank Alternative · RM-only")', 'c("Phương án VPBank thay thế · Nội bộ RM","VPBank alternative · RM-only")'],
  ["Lọc 10 luật Phụ lục A, chọn đúng 1 trong 7 outcomes, chặn lỗ cấu trúc R-19 và so sánh hành động không vay.", "Đối chiếu 10 tiêu chí thẩm định, chọn đúng phương án tài trợ phù hợp, chặn vay khi lỗ cấu trúc và so sánh lựa chọn không vay."],
  ["đối chiếu 10 luật Phụ lục A, dùng AI bóc tách Call-Note và trình duyệt 4 mắt chặt chẽ.", "đối chiếu 10 tiêu chí thẩm định, dùng AI tách kịch bản từ ghi chú cuộc gọi và trình duyệt độc lập 4 mắt."],
  ['"AC-08-03 · SLA Lock"', 'h("Kiểm soát thời hạn giải ngân (SLA)","SLA lock check")'],
  ['`HTTP 409 · KHÓA CỨNG SLA (AC-08-03): ', '`Khóa cứng thời hạn giải ngân (SLA): '],
  ['`PASS SLA (AC-08-03): ', '`Đạt thời hạn giải ngân (SLA): '],
  ['cổng R-19b & khóa SLA AC-08-03 kiểm soát chặt trước phát hành.', 'hệ thống kiểm tra nguồn trả nợ và thời hạn giải ngân trước khi phát hành.'],
  ['l("R-19b · Chờ xác minh","R-19b · Verify source")', 'l("Chờ xác minh nguồn trả","Verify repayment")'],
  ['vượt khóa SLA AC-08-03 và có nhật ký mô phỏng.', 'vượt kiểm soát thời hạn giải ngân và lưu nhật ký kiểm toán.'],
  ['l("Khóa cứng SLA AC-08-03 (HTTP 409)","Hard AC-08-03 SLA lock (HTTP 409)")', 'l("Khóa cứng thời hạn giải ngân (SLA)","Hard SLA deadline lock")'],
  ['l("Hai quyền C1; C2 riêng trước khi tra CIC thật","Two C1 grants; separate C2 before live CIC")', 'l("Tách bạch quyền dữ liệu và quyền tra cứu CIC","Separate data and CIC permissions")'],

  // Overview To-Be / BF stage badges in Vietnamese
  ['l("KIẾN TRÚC TO-BE","TO-BE ARCHITECTURE")', 'l("QUY TRÌNH VẬN HÀNH","HOW IT WORKS")'],
  ["Khám phá luồng To-Be theo Business Flow.", "Khám phá quy trình 4 chặng từ dự báo đến kiểm soát phát hành."],
  ['u("Phạm vi năm mô-đun To-Be, không phải trạng thái hồ sơ"', 'u("Năm bước nghiệp vụ cốt lõi, không phải trạng thái hồ sơ"'],
  ['code:"BF-01 · BF-02"', 'code:"Bước 1 · 2"'],
  ['code:"BF-03 · BF-06"', 'code:"Bước 3 · 4"'],
  ['code:"BF-07 · BF-08a/b"', 'code:"Bước 5 · 6"'],
  ['code:"BF-09 · BF-12 · S7"', 'code:"Bước 7 · 8"'],
  ['l("Mô phỏng & Quy tắc R-01..R-25","What-If & Policy R-01..R-25")', 'l("Mô phỏng & Quy tắc thẩm định","Scenarios & Policy Rules")'],

  // Assistant drawer labels
  ['p("Credit Reviewer","Credit Reviewer")', 'p("Chuyên viên thẩm định","Credit Reviewer")'],
  ['p("Trợ lý AI (mẫu)","AI assistant (demo)")', 'p("Trợ lý AI","AI assistant")'],
  ['p("Trợ lý CashCompass · Mô phỏng","CashCompass AI · Simulation")', 'p("Trợ lý CashCompass","CashCompass AI")'],
  ['" · BF-08a → AI Draft → BF-08b ·"', '" · Bảo mật thông tin & đối chiếu số liệu ·"'],
  ['p("Mô phỏng ngoại tuyến","Offline mock")', 'p("Hỗ trợ trực tuyến","Live assistant")'],
  ['"BF-08a · "', 'p("Kiểm tra an toàn · ","Input guard · ")'],
  ['"BF-08b · "', 'p("Đối chiếu số liệu · ","Numeric check · ")'],
  ['question:"Yêu cầu bị chặn bởi BF-08a"', 'question:"Yêu cầu ngoài phạm vi hoặc vượt quyền hạn"'],
  ['p("Thử test injection / bỏ luật","Test injection guard")', 'p("Kiểm tra bảo vệ vượt quyền","Test safety guard")'],
  ['p("Số user nhập đã cách ly","User input isolated")', 'p("Thông số giả định tách riêng","Scenario input isolated")'],
  ['p("Tự động che SĐT/CCCD/MST trước khi xử lý (PDPL 91/2025)","Auto-masks phone/ID/tax codes before drafting (PDPL 91/2025)")', 'p("Tự động bảo mật SĐT, CCCD, MST trước khi xử lý","Auto-masks phone, ID, and tax codes before processing")'],

  // Remaining generic English-mixed phrases in VI
  ['"Ngoại tuyến · Mock Adapter"', '"Kết nối trực tuyến"'],
  ['"Live API · Auto-Fallback"', '"Kết nối trực tuyến"'],
  ['"Live FastAPI · Auto-Fallback"', '"Kết nối trực tuyến"'],
  ['"Đề xuất bổ sung · Chưa ghim"', '"Kịch bản giả định · Chưa lưu"'],
  ['l("Tự thử","Try it")', 'l("Mô phỏng nhanh","Try it")'],
  ['m("Tự thử","Try it")', 'm("Mô phỏng nhanh","Try it")'],
  ['o("Ngày cần vốn theo API","API need date")', 'o("Ngày cần vốn dự kiến","Projected need date")'],

  // Round 2 Google Doc feedback: replace remaining technical/mixed outcome badges & labels
  ['outcomeLabel:l("FINANCE · Có đối chứng","FINANCE · Benchmarked")', 'outcomeLabel:l("Tài trợ · Có đối chứng","FINANCE · Benchmarked")'],
  ['outcomeLabel:l("FINANCE · Bao thanh toán","FINANCE · Factoring")', 'outcomeLabel:l("Tài trợ · Bao thanh toán","FINANCE · Factoring")'],
  ['outcomeLabel:l("R-19 · Không nên vay","R-19 · Do not borrow")', 'outcomeLabel:l("Lỗ cấu trúc · Không nên vay","Structural loss · Do not borrow")'],
  ['h("→ Đi tới checklist hồ sơ gốc","→ Go to case checklist")', 'h("Đi tới danh mục hồ sơ gốc","Go to case checklist")'],
  ['children:"Health "+U.healthScore+"/100"', 'children:f("Điểm dòng tiền ","Health ")+U.healthScore+"/100"'],
  ['f("Bất thường quá khứ","Past anomaly")', 'f("Biến động cần lưu ý","Past anomaly")'],
  ['f("Có ngoại lệ","Exception")', 'f("Cần kiểm tra","Needs review")'],
  ['detailVi:"Thị trường (so sánh kèm VPBank Alternative P-VPB-REV)"', 'detailVi:"Thị trường (so sánh kèm phương án VPBank thay thế)"'],
  ['đối chứng VPBank Alternative (P-VPB-REV) và hành động không vay.', 'đối chứng phương án VPBank thay thế và hành động không vay.'],
  ['Mô phỏng What-If tách rõ 1 hóa đơn', 'Mô phỏng kịch bản tách rõ 1 hóa đơn'],
  ['l("Mô phỏng What-If & so sánh phương án","What-If & policy evaluation")', 'l("Mô phỏng kịch bản & so sánh phương án","What-If & policy evaluation")'],
  ['_="Mô phỏng What-If (SME1091)"', '_="Mô phỏng kịch bản (SME1091)"'],
  ['Quy tắc R-19 chặn đề xuất vay', 'Nguyên tắc bảo vệ chặn đề xuất vay'],
  ['Chờ Rules Engine xác nhận.', 'Chờ hệ thống quy tắc xác nhận.'],
  ['h("Rules Engine đề xuất","Rules Engine pick")', 'h("Hệ thống quy tắc đề xuất","Rules Engine pick")'],
  ['h("Giữ nguyên đề xuất của Rules Engine.","Kept the Rules Engine pick.")', 'h("Giữ nguyên đề xuất của hệ thống quy tắc.","Kept the Rules Engine pick.")'],
  ['h("Thứ tự do Rules Engine xác định.', 'h("Thứ tự do hệ thống quy tắc xác định.'],

  // Round 2 follow-up: eliminate ALL remaining R-19, R-19b, FINANCE, DO_NOT_BORROW, SF-03, D-13, BRD, What-If, Call-Note, B(k) in VI UI copy
  ['Khuyến nghị KHÔNG VAY, Lỗ cấu trúc vận hành (R-19)', 'Khuyến nghị không vay · Lỗ cấu trúc vận hành'],
  ['ngân mới theo nguyên tắc bảo vệ khách hàng (R-19).', 'ngân mới theo nguyên tắc bảo vệ khách hàng.'],
  ['nguồn trả cho phần chênh 320,745 triệu (Cổng R-19b)', 'nguồn trả cho phần chênh 320,745 triệu (Cần xác minh nguồn trả)'],
  ['Đã kích hoạt chặn vay R-19, cần đối soát công nợ quá hạn trước khi đánh giá lại', 'Đã kích hoạt cảnh báo lỗ cấu trúc (không nên vay), cần đối soát công nợ quá hạn trước khi đánh giá lại'],
  ['titleVi:"Không lỗ cấu trúc (R-19)"', 'titleVi:"Không lỗ cấu trúc vận hành"'],
  ['detailVi:"Không áp dụng vì chặn R-19"', 'detailVi:"Không áp dụng vì cảnh báo lỗ cấu trúc · không nên vay"'],
  ['detailVi:"Biên gộp 15,24% < OpEx 25,14%, CHẶN CỨNG DO_NOT_BORROW"', 'detailVi:"Biên gộp 15,24% thấp hơn chi phí vận hành 25,14% · Không nên vay"'],
  ['detailVi:"Không kích hoạt R-19; đang gắn cờ pre-submit R-19b"', 'detailVi:"Không lỗ cấu trúc; đang chờ xác minh nguồn trả trước khi trình duyệt"'],
  ['titleVi:"Hồ sơ & nguồn trả (R-19b)"', 'titleVi:"Hồ sơ & xác minh nguồn trả"'],
  ['vì đây là tư vấn không vay (R-19).', 'vì đây là tư vấn không nên vay.'],
  ['missingHintVi:"Cổng R-19b đang khóa cứng vì thiếu nguồn trả 320.744.564 đ và chứng từ bắt buộc."', 'missingHintVi:"Đang tạm khóa trình duyệt vì thiếu nguồn trả 320.744.564 đ và chứng từ bắt buộc."'],
  ['h("Chặn vay cấu trúc R-19","Structural block R-19")', 'h("Lỗ cấu trúc · Không nên vay","Structural loss · Do not borrow")'],
  ['l("SF-03 tạm giữ khi thiếu chứng từ","SF-03 holds incomplete evidence")', 'l("Tạm giữ trình duyệt khi thiếu chứng từ","Holds incomplete evidence before review")'],
  ['Đang chạy Chế độ 1 (Cold-Start) theo D-13 / BRD §9.3C: dữ liệu hiện có 12 tháng lịch sử và 0 nhãn vỡ nợ 90+ DPD độc lập.', 'Đánh giá tham khảo dựa trên 12 tháng sao kê gần nhất (không sử dụng dữ liệu CIC/BCTC).'],
  ['chú cuộc gọi vào mục Mô phỏng để AI bóc tách What-If.', 'chú cuộc gọi vào mục Mô phỏng để AI tách kịch bản giả định.'],
  ['Dán ghi chú cuộc gọi RM để AI bóc tách kịch bản What-If (cách ly dữ liệu nhập).', 'Dán ghi chú cuộc gọi RM để AI tách kịch bản giả định (tách riêng dữ liệu nhập).'],
  ['l("Call-Note Parser (cách ly số liệu nhập)","Call-Note Parser (isolated inputs)")', 'l("Tách kịch bản từ ghi chú cuộc gọi","Call-note scenario extractor")'],
  ['được cách ly, KHÔNG tự động ghi đè baseline B(k).', 'được tách riêng, không tự động thay đổi dự báo gốc.'],
  ['_="Deterministic Safety Net"', '_="Lớp bảo vệ an toàn"'],
  ['h("Mã tham chiếu","Reference")," · ",l.advice.traceId', 'h("Mã tham chiếu","Reference")," · ",String(l.advice.traceId||"").replace("/DO_NOT_BORROW_STRUCTURAL",h(" · Không nên vay"," · Do not borrow"))'],
  [
    '[Kiểm soát: outcome=${((ee=(te=Qu[l])==null?void 0:te.decision)==null?void 0:ee.recommendation_type)??"FINANCE"}, nguồn=${_}, cần Checker độc lập ký trước phát hành.]',
    '[Kiểm soát: khuyến nghị=${(((ee=(te=Qu[l])==null?void 0:te.decision)==null?void 0:ee.recommendation_type)==="DO_NOT_BORROW_STRUCTURAL")?"Lỗ cấu trúc · Không nên vay":"Tài trợ"}, nguồn=${_}, cần Checker độc lập ký trước phát hành.]',
  ],
];

let replacedCount = 0;
for (const [from, to] of labelReplacements) {
  if (modJs.includes(from)) {
    modJs = modJs.split(from).join(to);
    replacedCount++;
  }
}
console.log(`[inject_live_r_app] Applied ${replacedCount}/${labelReplacements.length} label replacements`);

html = html.slice(0, modContentStart) + modJs + html.slice(modEndIdx);

// =========================================================================
// Items 4, 5, 7, 8: Unified UX Polish CSS
// =========================================================================
const polishCss = `<style id="cashcompass-r88-ux-polish">
/* --- Item 4: Clean Sticky Header & Scroll-Up Bar --- */
:root #root>header {
  transition: box-shadow .28s ease, border-color .28s ease, background-color .28s ease;
}
:root[data-cc-scrolled="1"]:not([data-theme=dark]) #root>header,
:root[data-cc-scrolled="1"]:not([data-theme=dark]) #root>header.cpTop {
  box-shadow: inset 0 1px 0 rgba(255,255,255,.88), 0 8px 26px -14px rgba(15,64,38,.36) !important;
  border-bottom-color: rgba(47,168,79,.32) !important;
}
:root[data-cc-scrolled="1"][data-theme=dark] #root>header,
:root[data-cc-scrolled="1"][data-theme=dark] #root>header.cpTop {
  box-shadow: inset 0 1px 0 rgba(234,255,239,.14), 0 10px 28px -12px rgba(0,0,0,.62) !important;
  border-bottom-color: rgba(120,209,142,.28) !important;
}
#root header .r81-menu-back {
  font-weight: 680;
  letter-spacing: 0.01em;
}
#root main.rm-case .rm-links {
  align-items: center;
  gap: 10px;
}
#root main.rm-case a.back {
  transition: transform .22s ease, background-color .22s ease, border-color .22s ease, box-shadow .22s ease;
}
@media (hover: hover) {
  #root main.rm-case a.back:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 16px -10px rgba(23,96,58,.45);
  }
}

/* Crisp custom scrollbars */
.assistant .answers, .cc-bot-body {
  scrollbar-width: thin;
  scrollbar-color: rgba(103,73,179,.35) transparent;
}
.cc-bot-body {
  scrollbar-color: rgba(23,96,58,.32) transparent;
}

/* --- Item 5: Smoother Assistant Drawer Open / Close (keeps r86-* names for ccR86CloseAssistant!) --- */
@media (prefers-reduced-motion: no-preference) {
  dialog.assistant[open] {
    animation: r86-assistant-in 0.34s cubic-bezier(.16,.84,.3,1) both !important;
  }
  dialog.assistant[open].r86-closing {
    animation: r86-assistant-out 0.24s cubic-bezier(.45,0,.78,.32) both !important;
  }
  dialog.assistant[open]::backdrop {
    animation: r86-assistant-shade-in 0.28s ease-out both !important;
  }
  dialog.assistant[open].r86-closing::backdrop {
    animation: r86-assistant-shade-out 0.22s ease-in both !important;
  }
  @keyframes r86-assistant-in {
    from { transform: translate3d(38px, 0, 0); opacity: 0; }
    to { transform: translate3d(0, 0, 0); opacity: 1; }
  }
  @keyframes r86-assistant-out {
    from { transform: translate3d(0, 0, 0); opacity: 1; }
    to { transform: translate3d(44px, 0, 0); opacity: 0; }
  }
  @keyframes r86-assistant-shade-in { from { opacity: 0; } to { opacity: 1; } }
  @keyframes r86-assistant-shade-out { from { opacity: 1; } to { opacity: 0; } }
}

/* Fix 320px header overflow in overview */
@media (max-width: 360px) {
  #root header.cpTop .cpWidth {
    gap: 6px;
    padding-inline: 10px;
  }
  #root header.cpTop .cpTools {
    gap: 4px;
    min-width: 0;
  }
  #root header.cpTop .cpTools .cpPrimary {
    padding-inline: 9px;
    font-size: 12px;
  }
}

/* --- Item 7: Resizable & Expandable Assistant Drawer + Multi-Turn Scroll + Rich Formatting + Chart --- */
:root dialog.assistant {
  width: var(--cc-assist-w, min(600px, 100vw)) !important;
  max-width: 100vw !important;
  min-width: min(320px, 100vw);
  height: 100dvh !important;
  max-height: 100dvh !important;
  transition: width 0.28s cubic-bezier(.2,.8,.25,1);
  overflow: visible;
}
:root dialog.assistant[open] {
  display: flex !important;
  flex-direction: column !important;
}
:root dialog.assistant > header,
:root dialog.assistant > form {
  flex: none !important;
}
:root dialog.assistant .answers {
  flex: 1 1 auto !important;
  min-height: 0 !important;
  overflow-y: auto !important;
  overscroll-behavior: contain;
}
.cc-assist-history {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px dashed var(--border);
}
.cc-assist-history-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
  font-weight: 700;
  color: var(--muted);
}
.cc-assist-clear-btn {
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 650;
  cursor: pointer;
}
.cc-assist-clear-btn:hover {
  color: var(--ink);
  border-color: var(--accent);
}
.cc-assist-turn {
  display: grid;
  gap: 7px;
}
.cc-assist-q {
  justify-self: end;
  max-width: 88%;
  padding: 8px 12px;
  border-radius: 13px 13px 4px 13px;
  background: linear-gradient(135deg, #17603a, #24804a);
  color: #fff;
  font-size: 13px;
  line-height: 1.45;
  overflow-wrap: anywhere;
}
.cc-assist-turn .cc-ai-rich {
  opacity: 0.94;
  font-size: 13.5px;
}
:root dialog.assistant.cc-resizing {
  transition: none !important;
  user-select: none;
}
:root dialog.assistant[data-cc-expanded="1"] {
  width: min(980px, 94vw) !important;
}
.cc-resize-handle {
  position: absolute;
  left: -2px;
  top: 0;
  bottom: 0;
  width: 12px;
  cursor: ew-resize;
  z-index: 40;
  display: flex;
  align-items: center;
  justify-content: center;
  touch-action: none;
}
.cc-resize-handle::after {
  content: "";
  width: 4px;
  height: 54px;
  border-radius: 99px;
  background: var(--r42-rim, #c1afeb);
  opacity: 0.65;
  transition: opacity .18s ease, height .18s ease, background .18s ease;
}
.cc-resize-handle:hover::after,
dialog.assistant.cc-resizing .cc-resize-handle::after {
  opacity: 1;
  height: 76px;
  background: var(--r42-focus, #805ec6);
}
.cc-assist-hdr-actions {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex: none;
}
.cc-expand-btn {
  width: 38px;
  height: 38px;
  min-width: 38px;
  border-radius: 50%;
  border: 1px solid var(--r42-rim, #c1afeb);
  background: var(--r42-button, #fff);
  color: var(--ai, #6244b7);
  box-shadow: var(--r42-shadow);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  padding: 0;
  transition: transform .18s ease, border-color .18s ease, filter .18s ease;
}
.cc-expand-btn:hover {
  border-color: var(--r42-focus, #805ec6);
  filter: brightness(1.04);
  transform: translateY(-1px);
}
@media (max-width: 767px) {
  :root dialog.assistant,
  :root dialog.assistant[data-cc-expanded="1"] {
    width: 100vw !important;
    max-width: 100vw !important;
    border-radius: 0 !important;
  }
  .cc-resize-handle, .cc-expand-btn {
    display: none !important;
  }
}

/* Raw markdown hidden once enhanced */
dialog.assistant p.answer.cc-raw-hidden {
  display: none !important;
}
.cc-ai-rich {
  display: grid;
  gap: 12px;
  padding: 16px 18px;
  border-radius: 15px;
  border: 1px solid var(--border);
  background: var(--r42-card, var(--surface));
  box-shadow: var(--r42-shadow);
  color: var(--ink);
  font-size: 14px;
  line-height: 1.62;
  overflow-wrap: anywhere;
}
.cc-ai-rich.cc-blocked {
  border-color: var(--red);
  background: var(--red-soft);
}
.cc-ai-rich h4 {
  margin: 4px 0 0;
  font-size: 14.5px;
  font-weight: 760;
  color: var(--accent);
  line-height: 1.35;
}
.cc-ai-rich p {
  margin: 0;
}
.cc-ai-rich ul, .cc-ai-rich ol {
  margin: 0;
  padding-left: 20px;
  display: grid;
  gap: 5px;
}
.cc-ai-rich li {
  line-height: 1.55;
}
.cc-vnd-pill {
  display: inline-block;
  padding: 1px 7px;
  margin-inline: 1px;
  border-radius: 99px;
  font-size: 12.5px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  background: rgba(47,168,79,.13);
  color: #145533;
  border: 1px solid rgba(47,168,79,.28);
  white-space: nowrap;
}
:root[data-theme=dark] .cc-vnd-pill {
  background: rgba(120,209,142,.16);
  color: #c8f7d4;
  border-color: rgba(120,209,142,.32);
}

/* Inline KPI strip + 26-week SVG chart */
.cc-ai-kpis {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.cc-ai-kpi {
  padding: 9px 10px;
  border-radius: 11px;
  border: 1px solid var(--border);
  background: var(--surface);
  display: grid;
  gap: 3px;
  min-width: 0;
}
.cc-ai-kpi small {
  font-size: 11px;
  color: var(--muted);
  margin: 0;
  line-height: 1.25;
}
.cc-ai-kpi strong {
  font-size: 13.5px;
  font-weight: 780;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cc-ai-kpi.is-loss strong {
  color: var(--red, #b4233f);
}
.cc-ai-chart {
  padding: 12px 12px 8px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--surface);
  display: grid;
  gap: 6px;
}
.cc-ai-chart-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.cc-ai-chart-head b {
  font-weight: 740;
  color: var(--ink);
}
.cc-ai-chart-head span {
  font-size: 11px;
  color: var(--muted);
}
.cc-ai-chart svg {
  width: 100%;
  height: 118px;
  display: block;
}
.cc-ai-chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 11px;
  color: var(--muted);
}
.cc-ai-chart-legend i {
  display: inline-block;
  width: 12px;
  height: 3px;
  border-radius: 99px;
  vertical-align: middle;
  margin-right: 4px;
}
@media (max-width: 480px) {
  .cc-ai-kpis {
    grid-template-columns: 1fr;
  }
}

/* Loading pulse */
#cc-live-chat-loading {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 11px 14px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--soft);
  color: var(--ink);
  font-size: 13px;
  font-weight: 600;
  margin: 8px 0;
}
.cc-spinner {
  width: 15px;
  height: 15px;
  border-radius: 50%;
  border: 2.2px solid rgba(23,96,58,.2);
  border-top-color: #17603a;
  animation: cc-spin 0.72s linear infinite;
  flex: none;
}
:root[data-theme=dark] .cc-spinner {
  border-color: rgba(155,230,174,.22);
  border-top-color: #9be6ae;
}
@keyframes cc-spin { to { transform: rotate(360deg); } }

/* --- Item 8: Global Floating AI Support & CSKH Escalation Bot --- */
#cc-support-bot {
  --sb-bg: rgba(255,255,255,.97);
  --sb-surface: #f4faf5;
  --sb-ink: #12291c;
  --sb-muted: #4b6857;
  --sb-border: rgba(23,96,58,.2);
  --sb-accent: #17603a;
  --sb-accent-2: #2fa84f;
  --sb-shadow: 0 18px 46px -14px rgba(13,52,32,.35);
  position: fixed;
  right: 18px;
  bottom: var(--cc-fab-bottom, 18px);
  z-index: 950;
  font-family: "Inter", "Segoe UI", system-ui, sans-serif;
  transition: bottom .14s ease-out;
}
:root[data-theme=dark] #cc-support-bot {
  --sb-bg: rgba(17,39,27,.97);
  --sb-surface: #143323;
  --sb-ink: #eefaf1;
  --sb-muted: #a6c9b2;
  --sb-border: rgba(120,209,142,.26);
  --sb-accent: #2fa84f;
  --sb-accent-2: #6ad38a;
  --sb-shadow: 0 22px 52px -14px rgba(0,0,0,.65);
}
#cc-bot-fab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 50px;
  padding: 0 18px 0 14px;
  border-radius: 999px;
  border: 1px solid rgba(255,255,255,.35);
  background: linear-gradient(135deg, #17603a, #289448);
  color: #fff;
  font-weight: 720;
  font-size: 13.5px;
  cursor: pointer;
  box-shadow: 0 10px 26px -8px rgba(16,74,44,.65), inset 0 1px 0 rgba(255,255,255,.35);
  transition: transform .2s ease, box-shadow .2s ease, filter .2s ease;
}
#cc-bot-fab:hover {
  transform: translateY(-2px);
  filter: brightness(1.06);
  box-shadow: 0 14px 30px -8px rgba(16,74,44,.75);
}
#cc-bot-fab svg {
  width: 22px;
  height: 22px;
  flex: none;
}
#cc-bot-panel {
  position: fixed;
  right: 18px;
  bottom: calc(var(--cc-fab-bottom, 18px) + 60px);
  width: min(410px, calc(100vw - 24px));
  height: min(590px, calc(100dvh - var(--cc-fab-bottom, 18px) - 84px));
  max-height: calc(100dvh - var(--cc-fab-bottom, 18px) - 84px);
  display: flex;
  flex-direction: column;
  border-radius: 20px;
  border: 1px solid var(--sb-border);
  background: var(--sb-bg);
  color: var(--sb-ink);
  box-shadow: var(--sb-shadow);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  overflow: hidden;
  transform-origin: bottom right;
  animation: cc-bot-in .24s cubic-bezier(.16,.84,.3,1) both;
}
#cc-bot-panel[hidden] {
  display: none !important;
}
#cc-bot-panel[data-expanded="1"] {
  width: min(720px, calc(100vw - 24px));
  height: min(760px, calc(100dvh - 96px));
}
@keyframes cc-bot-in {
  from { opacity: 0; transform: translateY(14px) scale(.96); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
.cc-bot-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 13px 15px;
  background: linear-gradient(135deg, #17603a, #217a49);
  color: #fff;
  flex: none;
}
.cc-bot-title {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}
.cc-bot-title b {
  display: block;
  font-size: 14px;
  line-height: 1.25;
}
.cc-bot-title small {
  display: block;
  font-size: 11px;
  color: rgba(235,255,240,.85);
  margin: 2px 0 0;
}
.cc-bot-head-btns {
  display: inline-flex;
  gap: 6px;
  flex: none;
}
.cc-bot-icon-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid rgba(255,255,255,.32);
  background: rgba(255,255,255,.14);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  padding: 0;
  font-size: 14px;
}
.cc-bot-icon-btn:hover {
  background: rgba(255,255,255,.26);
}
.cc-bot-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.cc-bot-msg {
  max-width: 92%;
  padding: 10px 13px;
  border-radius: 14px;
  font-size: 13px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.cc-bot-msg.bot {
  align-self: flex-start;
  background: var(--sb-surface);
  border: 1px solid var(--sb-border);
  border-bottom-left-radius: 4px;
  display: grid;
  gap: 8px;
}
.cc-bot-msg.user {
  align-self: flex-end;
  background: linear-gradient(135deg, #17603a, #24804a);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.cc-bot-msg ul {
  margin: 0;
  padding-left: 18px;
  display: grid;
  gap: 4px;
}
.cc-bot-quick {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 8px 14px 4px;
  flex: none;
  border-top: 1px solid var(--sb-border);
  background: var(--sb-bg);
}
.cc-bot-chip {
  font-size: 11.5px;
  font-weight: 640;
  padding: 5px 10px;
  border-radius: 999px;
  border: 1px solid var(--sb-border);
  background: var(--sb-surface);
  color: var(--sb-ink);
  cursor: pointer;
  transition: background .15s ease, border-color .15s ease;
}
.cc-bot-chip:hover {
  border-color: var(--sb-accent);
  background: rgba(47,168,79,.13);
}
.cc-bot-nav-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: 10px;
  border: 1px solid var(--sb-accent);
  background: rgba(23,96,58,.08);
  color: var(--sb-accent);
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  width: fit-content;
}
:root[data-theme=dark] .cc-bot-nav-btn {
  background: rgba(106,211,138,.14);
  color: #a9f0be;
  border-color: rgba(106,211,138,.45);
}
.cc-bot-cskh {
  border-radius: 12px;
  border: 1px solid rgba(198,144,34,.45);
  background: rgba(255,248,225,.72);
  padding: 10px 12px;
  display: grid;
  gap: 7px;
  font-size: 12.5px;
  color: #4f3708;
}
:root[data-theme=dark] .cc-bot-cskh {
  background: rgba(82,62,21,.55);
  border-color: rgba(240,197,94,.42);
  color: #fae8b8;
}
.cc-bot-cskh a {
  color: inherit;
  font-weight: 740;
  text-decoration: underline;
}
.cc-bot-cskh-form {
  display: grid;
  gap: 7px;
  margin-top: 2px;
}
.cc-bot-cskh-form input[type="text"],
.cc-bot-cskh-form input[type="tel"],
.cc-bot-cskh-form select {
  width: 100%;
  box-sizing: border-box;
  padding: 7px 10px;
  border-radius: 9px;
  border: 1px solid var(--sb-border);
  background: var(--sb-bg);
  color: var(--sb-ink);
  font: inherit;
  font-size: 12.5px;
}
.cc-bot-cskh-consent {
  display: flex;
  gap: 6px;
  align-items: flex-start;
  font-size: 11px;
  line-height: 1.4;
}
.cc-bot-cskh-submit {
  padding: 7px 12px;
  border-radius: 9px;
  border: 0;
  background: #17603a;
  color: #fff;
  font-weight: 700;
  font-size: 12.5px;
  cursor: pointer;
}
.cc-bot-form {
  display: flex;
  gap: 8px;
  padding: 10px 12px 12px;
  border-top: 1px solid var(--sb-border);
  background: var(--sb-bg);
  flex: none;
}
.cc-bot-form input {
  flex: 1 1 auto;
  min-width: 0;
  padding: 9px 12px;
  border-radius: 12px;
  border: 1px solid var(--sb-border);
  background: var(--sb-surface);
  color: var(--sb-ink);
  font: inherit;
  font-size: 13px;
}
.cc-bot-form button {
  flex: none;
  padding: 0 14px;
  border-radius: 12px;
  border: 0;
  background: linear-gradient(135deg, #17603a, #289448);
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  cursor: pointer;
}
@media (max-width: 480px) {
  #cc-support-bot {
    right: 12px;
    bottom: var(--cc-fab-bottom, 12px);
  }
  #cc-bot-fab span {
    display: none;
  }
  #cc-bot-fab {
    padding: 0;
    width: 48px;
    height: 48px;
    justify-content: center;
  }
  #cc-bot-panel {
    right: 8px;
    left: 8px;
    bottom: calc(var(--cc-fab-bottom, 12px) + 56px);
    width: auto !important;
    height: min(74dvh, calc(100dvh - var(--cc-fab-bottom, 12px) - 72px)) !important;
  }
}

/* --- Round 2 Google Doc Feedback: Layout Polish, Story Cards, Consent, Reset & Arrows --- */
/* Compact left-aligned consent card with larger title & subtitle */
main.rm-case .rm-consent {
  max-width: 560px !important;
  margin-inline: 0 auto !important;
  padding: 26px 30px !important;
  border-left: 4px solid var(--accent) !important;
  box-shadow: var(--cc-shadow);
}
main.rm-case .rm-consent h1 {
  font-size: clamp(26px, 2.6vw, 32px) !important;
  line-height: 1.25 !important;
  margin-bottom: 10px !important;
}
main.rm-case .rm-consent p {
  font-size: 16px !important;
  line-height: 1.58 !important;
  max-width: 48ch !important;
  margin: 0 !important;
}
main.rm-case .rm-consent button {
  margin-top: 20px !important;
}

/* Sleek single-row warning banner on Forecast page */
@media (min-width: 768px) {
  .forecast-page .r34-sf03 > .row {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 18px !important;
  }
  .forecast-page .r34-sf03 > .row > div {
    flex: 1 1 auto !important;
    min-width: 0 !important;
  }
  .forecast-page .r34-sf03 .r34-recheck {
    flex: none !important;
    justify-self: auto !important;
    min-width: 196px !important;
    min-height: 44px !important;
  }
}

/* Centered subtitles & balanced section layouts */
main.rg-page .rg-head p,
main.ct-picker .ct-picker-sub,
main.portfolio .r32-ml-note {
  text-align: center !important;
  margin-inline: auto !important;
  max-width: 64ch !important;
}
main.portfolio .r32-ml-note {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 8px !important;
}
main.rg-page .rg-choices .rg-option {
  display: flex !important;
  flex-direction: column !important;
  height: 100% !important;
}
.cc-wf-right-tools {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
.cc-wf-right-tools .rg-reset-btn {
  min-height: 38px;
  padding: 7px 14px;
  font-size: 13px;
  font-weight: 680;
  white-space: nowrap;
}

/* Bigger borderless icons + bigger bold SME codes on 4 story/case cards */
#root #overview .cpStoryList button[aria-pressed] > svg,
#root #overview .cpHeroSwitch button[aria-pressed] > svg,
#root #overview .cpHeroSwitch button > svg,
main.portfolio .rm-identity > svg {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  border-radius: 0 !important;
  width: 34px !important;
  height: 34px !important;
  box-sizing: border-box !important;
}
/* Prevent 320px horizontal overflow on #/demo role gate */
@media (max-width: 380px) {
  main.rg-page {
    padding-inline: 12px !important;
    overflow-x: clip !important;
  }
  main.rg-page .rg-shell {
    padding: 18px 14px !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
  }
  main.rg-page .rg-choices {
    grid-template-columns: 1fr !important;
  }
}
#overview .cpStoryList button[aria-pressed=false] > svg,
#overview .cpHeroSwitch button[aria-pressed=false] > svg {
  color: var(--accent, #17603a) !important;
}
#overview .cpStoryList button[aria-pressed=true] > svg,
#overview .cpHeroSwitch button[aria-pressed=true] > svg {
  color: #fff !important;
}
#overview .cpStoryList button {
  grid-template-columns: 38px minmax(0, 1fr) minmax(0, auto) !important;
}
#overview .cpHeroSwitch button {
  grid-template-columns: 38px minmax(0, 1fr) !important;
}
#overview .cpStoryList button > span > small.cc-mono,
#overview .cpHeroSwitch button small.cc-mono,
main.portfolio .rm-identity small.cc-mono {
  font-size: 16px !important;
  font-weight: 800 !important;
  letter-spacing: 0.02em !important;
  line-height: 1.25 !important;
}
@media (max-width: 520px) {
  #overview .cpStoryList button {
    grid-template-columns: 34px minmax(0, 1fr) !important;
  }
  #overview .cpStoryList button[aria-pressed] > svg,
  #overview .cpHeroSwitch button > svg {
    width: 30px !important;
    height: 30px !important;
  }
}

/* Remove visually broken arrow design */
main.ct-picker .ct-card .ct-card-arrow {
  display: none !important;
}
main.rm-case a.wf-jump,
main.rm-case button.wf-jump-btn {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  padding: 7px 14px !important;
  border-radius: 999px !important;
  border: 1px solid var(--border) !important;
  background: var(--soft) !important;
  color: var(--accent) !important;
  text-decoration: none !important;
  font-weight: 700 !important;
  font-size: 13px !important;
  margin-top: 8px !important;
  width: fit-content !important;
}
main.rm-case a.wf-jump:hover,
main.rm-case button.wf-jump-btn:hover {
  border-color: var(--accent) !important;
  filter: brightness(0.97);
}

/* Fix broken native Chrome <select> triangle wrapping to bottom-left */
:root #root select,
#cc-support-bot select {
  appearance: none !important;
  -webkit-appearance: none !important;
  -moz-appearance: none !important;
  padding-right: 36px !important;
  line-height: 1.3 !important;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2317603a' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E") !important;
  background-repeat: no-repeat !important;
  background-position: right 12px center !important;
  background-size: 14px 14px !important;
  text-overflow: ellipsis;
}
:root #root select::picker-icon,
#cc-support-bot select::picker-icon {
  display: none !important;
}
:root[data-theme=dark] #root select,
:root[data-theme=dark] #cc-support-bot select {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%239be6ae' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E") !important;
}
@media print {
  #cc-support-bot { display: none !important; }
}
@media (prefers-reduced-motion: reduce) {
  dialog.assistant, dialog.assistant::backdrop, #cc-bot-panel, .cc-spinner {
    animation: none !important;
    transition: none !important;
  }
}
</style>`;

const headCloseIdx = html.indexOf("</head>");
if (headCloseIdx === -1) {
  throw new Error("Could not find closing </head> tag inside demo HTML.");
}
html = html.slice(0, headCloseIdx) + polishCss + html.slice(headCloseIdx);

// =========================================================================
// Live API + Tri-Agent UX Runtime Bridge
// =========================================================================
const bridgeScript = `<script id="cashcompass-live-bridge">
(() => {
  const BAKED_API_BASE = ${JSON.stringify(API_BASE)};
  const normalizeBase = (raw) =>
    String(raw || "").trim().replace(/\\/+$/, "").replace(/\\/api(?:\\/v1)?$/i, "");
  const isTrustedApiUrl = (u) =>
    /^https:\\/\\//i.test(u) || /^http:\\/\\/(?:localhost|127\\.0\\.0\\.1)(?::\\d+)?(?:\\/|$)/i.test(u);

  let resolvedBase = BAKED_API_BASE;
  try {
    const qp = new URLSearchParams(location.search).get("api");
    if (qp && isTrustedApiUrl(qp.trim())) {
      resolvedBase = normalizeBase(qp);
      localStorage.setItem("cc.api_base_url", resolvedBase);
    } else {
      const saved = localStorage.getItem("cc.api_base_url");
      if (saved && isTrustedApiUrl(saved.trim())) {
        resolvedBase = normalizeBase(saved);
      }
    }
  } catch {}
  window.__CC_API_BASE_URL = resolvedBase;

  const isEn = () => document.documentElement.lang === "en";
  const t = (vi, en) => (isEn() ? en : vi);

  const getActiveRole = () => {
    const p = (location.hash || "").split("?")[0];
    return /^#\\/(?:linked\\/)?(?:owner|demo)\\//i.test(p) ? "sme" : "rm";
  };

  const getActiveCaseId = () => {
    const m = /(SME\\d{4})/i.exec(location.hash || "");
    return m ? m[1].toUpperCase() : null;
  };

  const isAllowed = () => {
    if (location.protocol === "file:") return false;
    if (
      location.protocol === "https:" &&
      /^http:\\/\\/(?:localhost|127\\.0\\.0\\.1)(?::\\d+)?(?:\\/|$)/i.test(window.__CC_API_BASE_URL)
    ) {
      return false;
    }
    return true;
  };

  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const maskPiiClient = (text) =>
    String(text || "")
      .replace(/(?:\\+84|0)[\\s.-]?\\d{2,3}[\\s.-]?\\d{3}[\\s.-]?\\d{3,4}\\b/g, "[ĐÃ CHE SĐT]")
      .replace(/\\b\\d{12}\\b/g, "[ĐÃ CHE CCCD]")
      .replace(/\\b\\d{10}(?:-\\d{3})?\\b/g, "[ĐÃ CHE MST]")
      .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/g, "[ĐÃ CHE EMAIL]");

  const maskPhoneDisplay = (p) => {
    const digits = String(p || "").replace(/\\D/g, "");
    if (digits.length < 7) return "***";
    return digits.slice(0, 3) + "****" + digits.slice(-2);
  };

  const fmtVndShort = (val) => {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const abs = Math.abs(n);
    const sign = n < 0 ? "−" : "";
    const nf = new Intl.NumberFormat(isEn() ? "en-US" : "vi-VN", { maximumFractionDigits: abs >= 1e9 ? 2 : 0 });
    if (abs >= 1e9) return sign + nf.format(abs / 1e9) + (isEn() ? " bn" : " tỷ");
    if (abs >= 1e6) return sign + nf.format(abs / 1e6) + (isEn() ? " m" : " triệu");
    return sign + nf.format(abs) + " ₫";
  };

  let cachedHealth = null;
  let lastFailAt = 0;
  let inflightProbe = null;
  let chatInFlight = false;
  const analyzeCache = new Map();
  const auditCache = new Map();

  const fetchJson = async (urlPath, opts = {}, timeoutMs = 15000) => {
    const res = await fetch(window.__CC_API_BASE_URL + urlPath, {
      ...opts,
      cache: "no-store",
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) {
      const err = new Error("HTTP " + res.status);
      err.status = res.status;
      throw err;
    }
    return await res.json();
  };

  const probe = async (force = false) => {
    if (!isAllowed()) return null;
    if (!force && cachedHealth) return cachedHealth;
    if (!force && lastFailAt && Date.now() - lastFailAt < 15000) return null;
    if (inflightProbe) return inflightProbe;
    inflightProbe = fetchJson("/api/v1/health", { headers: { Accept: "application/json" } }, 4000)
      .then((h) => {
        if (h && h.status === "ok" && typeof h.version === "string") {
          cachedHealth = h;
          lastFailAt = 0;
          return h;
        }
        throw new Error("Invalid health");
      })
      .catch(() => {
        cachedHealth = null;
        lastFailAt = Date.now();
        return null;
      })
      .finally(() => {
        inflightProbe = null;
      });
    return inflightProbe;
  };

  const simulateWhatIf = async (smeId, payload, fallbackFn) => {
    const role = getActiveRole();
    const h = await probe();
    if (!h) return fallbackFn();
    try {
      const headers = { "Content-Type": "application/json" };
      if (role === "sme") headers["X-Actor-SME-ID"] = smeId;
      const data = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/what-if?role=" + encodeURIComponent(role),
        { method: "POST", headers, body: JSON.stringify(payload) },
        15000,
      );
      if (data && data.sme_id === smeId && Array.isArray(data.cashflow_26w) && data.cashflow_26w.length === 26) {
        return data;
      }
      return fallbackFn();
    } catch (err) {
      if (err && (err.status === 403 || err.status === 409)) throw err;
      return fallbackFn();
    }
  };

  const parseCallNote = async (smeId, rawNote, fallbackFn) => {
    const clean = String(rawNote || "").trim();
    if (!clean) return fallbackFn();
    const role = getActiveRole();
    const h = await probe();
    if (!h) return fallbackFn();
    try {
      const headers = { "Content-Type": "application/json" };
      if (role === "sme") headers["X-Actor-SME-ID"] = smeId;
      const res = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/call-note?role=" + encodeURIComponent(role),
        { method: "POST", headers, body: JSON.stringify({ raw_note: clean, actor_id: role === "rm" ? "rm_01" : smeId }) },
        15000,
      );
      const adj = res.extracted_adjustments || {};
      const patch = {};
      if (adj.ar_delay_weeks > 0) patch.weeks = String(adj.ar_delay_weeks);
      if (adj.supplier_extension_days > 0) patch.days = String(adj.supplier_extension_days);
      if (adj.revenue_shock_pct) patch.percent = String(adj.revenue_shock_pct);
      if (adj.owner_equity_vnd > 0) patch.equity = String(Math.round(adj.owner_equity_vnd / 1e6));
      if (adj.invoice_id) patch.invoice = adj.invoice_id;
      if (adj.bill_id) patch.bill = adj.bill_id;
      const defaultWarn = "Đã kiểm tra & bảo mật thông tin. Bấm Nạp vào biểu mẫu để xem kịch bản giả định.";
      const defaultWarnEn = "Masked & checked. Load into the scenario form to preview impact.";
      return {
        rawNote: clean,
        isolatedUserInput: true,
        confidenceLabelVi: "Kết quả tách kịch bản trực tuyến",
        confidenceLabelEn: "Live scenario extraction",
        summaryVi: "Đã trích xuất kịch bản giả định từ ghi chú (đã che thông tin nhạy cảm): " + maskPiiClient(res.pii_masked_note || clean),
        summaryEn: "Extracted scenario from masked call note: " + maskPiiClient(res.pii_masked_note || clean),
        warningsVi: Array.isArray(res.warnings) && res.warnings.length ? res.warnings : [defaultWarn],
        warningsEn: Array.isArray(res.warnings) && res.warnings.length ? res.warnings : [defaultWarnEn],
        patch,
      };
    } catch (err) {
      if (err && (err.status === 403 || err.status === 409)) {
        return {
          rawNote: clean,
          isolatedUserInput: true,
          confidenceLabelVi: "Yêu cầu bị giới hạn quyền hạn",
          confidenceLabelEn: "Action restricted",
          summaryVi: "Bạn chưa có quyền thực hiện thao tác này trên hồ sơ hiện tại.",
          summaryEn: "You do not have permission to perform this action on the current case.",
          warningsVi: ["Vui lòng liên hệ chuyên viên RM phụ trách hoặc tổng đài CSKH VPBank SME."],
          warningsEn: ["Please contact your assigned RM or VPBank SME support."],
          patch: {},
        };
      }
      return fallbackFn();
    }
  };

  const makeLoadingNode = (id) => {
    const el = document.createElement("div");
    el.id = id;
    el.setAttribute("role", "status");
    el.innerHTML = '<span class="cc-spinner" aria-hidden="true"></span><span>' + esc(t("Đang xử lý…", "Processing…")) + "</span>";
    return el;
  };

  const chat = async (smeId, message, persona, role, fallbackFn) => {
    const safeRole = role || getActiveRole();
    const maskedMsg = maskPiiClient(message);
    if (chatInFlight) {
      return {
        __live: true,
        question: maskedMsg,
        blocked: false,
        persona,
        answer: t("Đang xử lý câu hỏi trước đó, vui lòng chờ giây lát…", "Still processing your previous request…"),
        screening: {
          maskedQuery: maskedMsg,
          scopeStatus: "PASS",
          injectionDetected: false,
          reasonVi: "Chờ lượt xử lý",
          reasonEn: "Request queued",
        },
        draftMeta: { toolsCalled: ["assistant_queue"], fallbackUsed: true, modelLabel: t("Trợ lý AI CashCompass", "CashCompass AI") },
        verification: { numbersVerified: true, userInputIsolated: false, citations: [], noteVi: "Đang xử lý yêu cầu trước.", noteEn: "Processing previous turn." },
      };
    }

    const h = await probe();
    if (!h) return fallbackFn();

    chatInFlight = true;
    const answersBox = document.querySelector("dialog.assistant .answers");
    let loadingEl = null;
    if (answersBox) {
      document.getElementById("cc-live-chat-loading")?.remove();
      loadingEl = makeLoadingNode("cc-live-chat-loading");
      answersBox.prepend(loadingEl);
    }

    try {
      const headers = { "Content-Type": "application/json" };
      if (safeRole === "sme") headers["X-Actor-SME-ID"] = smeId;
      const res = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/chat",
        { method: "POST", headers, body: JSON.stringify({ role: safeRole, persona, message, lang: isEn() ? "en" : "vi" }) },
        25000,
      );
      const g = res.guardrails || {};
      const blocked = Boolean(g.injection_blocked || g.cross_tenant_blocked);
      const isFallback = g.provider_used === "deterministic_fallback";
      return {
        __live: true,
        __missingData: Boolean(g.missing_data_disclosed),
        question: blocked ? t("Yêu cầu ngoài phạm vi hoặc vượt quyền hạn", "Out-of-scope or restricted request") : maskedMsg,
        blocked,
        persona,
        answer: res.reply,
        source: blocked ? undefined : t("Trợ lý CashCompass", "CashCompass Assistant"),
        delay: smeId === "SME1091" && /trễ|chậm|delay|late/i.test(message),
        screening: {
          maskedQuery: maskPiiClient(res.masked_query || maskedMsg),
          scopeStatus: blocked ? "BLOCK" : "PASS",
          injectionDetected: Boolean(g.injection_blocked),
          reasonVi: blocked
            ? g.cross_tenant_blocked
              ? "Đã chặn truy cập chéo hồ sơ khác"
              : "Đã chặn yêu cầu vượt quyền hoặc thay đổi quy tắc"
            : g.pii_redactions > 0
              ? "Đã tự động che " + g.pii_redactions + " thông tin nhạy cảm"
              : "Đã kiểm tra an toàn & phạm vi hồ sơ",
          reasonEn: blocked
            ? g.cross_tenant_blocked
              ? "Cross-case access blocked"
              : "Policy override / restricted request blocked"
            : g.pii_redactions > 0
              ? "Auto-masked " + g.pii_redactions + " sensitive field(s)"
              : "Scope & privacy check passed",
        },
        draftMeta: {
          toolsCalled: Array.isArray(res.used_tools) && res.used_tools.length ? res.used_tools : ["kiem_tra_an_toan"],
          fallbackUsed: isFallback,
          modelLabel: isFallback ? t("Chế độ dự phòng đã kiểm chứng", "Verified fallback") : t("Trợ lý AI CashCompass", "CashCompass AI"),
        },
        verification: {
          numbersVerified: Boolean(g.numbers_verified),
          userInputIsolated: Boolean(g.hypothetical_quarantined),
          citations: (Array.isArray(res.citations) ? res.citations : []).map((c) => ({
            code: c.article ? c.doc_id + " · " + c.article : c.doc_id,
            lawVi: c.title || "",
            lawEn: c.title || "",
          })),
          noteVi: g.critic_remediated
            ? "Đã rà soát lại và trả về nội dung an toàn đã kiểm chứng."
            : "Số liệu đã khớp với kết quả tính toán chính thức.",
          noteEn: g.critic_remediated
            ? "Output reviewed and switched to verified safe summary."
            : "Figures match the official calculation engine.",
        },
      };
    } catch (err) {
      if (err && (err.status === 403 || err.status === 409)) {
        return {
          __live: true,
          question: t("Yêu cầu bị giới hạn quyền hạn", "Restricted request"),
          blocked: true,
          persona,
          answer: t(
            "Yêu cầu này vượt quá quyền hạn hiện tại hoặc cần kiểm soát viên độc lập xác nhận. Vui lòng liên hệ CSKH VPBank SME (1900 234 568) nếu cần hỗ trợ thêm.",
            "This request exceeds your current permissions or requires independent review. Contact VPBank SME support (1900 234 568) for assistance.",
          ),
          screening: {
            maskedQuery: maskedMsg,
            scopeStatus: "BLOCK",
            injectionDetected: false,
            reasonVi: "Giới hạn quyền truy cập",
            reasonEn: "Access restricted",
          },
          draftMeta: { toolsCalled: ["kiem_tra_quyen"], fallbackUsed: true, modelLabel: t("Bảo vệ quyền truy cập", "Access guard") },
          verification: { numbersVerified: true, userInputIsolated: false, citations: [], noteVi: "Không truy xuất dữ liệu ngoài phạm vi.", noteEn: "No out-of-scope data accessed." },
        };
      }
      return fallbackFn();
    } finally {
      chatInFlight = false;
      loadingEl?.remove();
    }
  };

  const guideChat = async (message, historyTurns, fallbackFn) => {
    const clean = String(message || "").trim();
    if (!clean) return fallbackFn();
    const h = await probe();
    if (!h) return fallbackFn();
    try {
      const res = await fetchJson(
        "/api/v1/assistant/guide",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: clean,
            route: (location.hash || "#overview").split("?")[0],
            active_case_id: getActiveCaseId(),
            role: getActiveRole(),
            lang: isEn() ? "en" : "vi",
            history: Array.isArray(historyTurns) ? historyTurns.slice(-6) : [],
          }),
        },
        20000,
      );
      if (res && typeof res.reply === "string" && res.reply.trim()) {
        return {
          reply: res.reply,
          suggested_actions: Array.isArray(res.suggested_actions) ? res.suggested_actions : [],
          escalate_cskh: Boolean(res.escalate_cskh),
          provider_used: res.provider_used || "gemini",
        };
      }
      return fallbackFn();
    } catch {
      return fallbackFn();
    }
  };

  window.__ccLive = { probe, simulateWhatIf, parseCallNote, chat, guideChat };

  // =========================================================================
  // Item 7b: XSS-safe Markdown Renderer + Deterministic 26-week SVG Mini-Chart
  // =========================================================================
  const formatInlineSafe = (escapedLine) => {
    let out = escapedLine
      .replace(/\\*\\*([^*]+)\\*\\*/g, "<strong>$1</strong>")
      .replace(/\\*([^*\\n]+)\\*/g, "<em>$1</em>")
      .replace(/\`([^\`\\n]+)\`/g, "<code>$1</code>");
    // Highlight VND monetary amounts as crisp pill badges
    out = out.replace(
      /([−-]?\\d{1,3}(?:[.,]\\d{3})*(?:[.,]\\d+)?\\s*(?:VND|₫|triệu(?:\\s*đồng)?|tỷ(?:\\s*đồng)?|bn|m\\b))/gi,
      '<span class="cc-vnd-pill">$1</span>',
    );
    return out;
  };

  const renderSafeMarkdown = (raw) => {
    const safe = esc(String(raw || ""));
    const lines = safe.split(/\\r?\\n/);
    const blocks = [];
    let listTag = null;
    let listItems = [];

    const flushList = () => {
      if (!listTag || !listItems.length) return;
      blocks.push("<" + listTag + ">" + listItems.map((x) => "<li>" + x + "</li>").join("") + "</" + listTag + ">");
      listTag = null;
      listItems = [];
    };

    for (const lineRaw of lines) {
      const line = lineRaw.trim();
      if (!line) {
        flushList();
        continue;
      }
      const hMatch = /^#{1,4}\\s+(.+)$/.exec(line);
      if (hMatch) {
        flushList();
        blocks.push("<h4>" + formatInlineSafe(hMatch[1]) + "</h4>");
        continue;
      }
      const ulMatch = /^[-*•]\\s+(.+)$/.exec(line);
      if (ulMatch) {
        if (listTag !== "ul") {
          flushList();
          listTag = "ul";
        }
        listItems.push(formatInlineSafe(ulMatch[1]));
        continue;
      }
      const olMatch = /^\\d+[.)]\\s+(.+)$/.exec(line);
      if (olMatch) {
        if (listTag !== "ol") {
          flushList();
          listTag = "ol";
        }
        listItems.push(formatInlineSafe(olMatch[1]));
        continue;
      }
      flushList();
      blocks.push("<p>" + formatInlineSafe(line) + "</p>");
    }
    flushList();
    return blocks.join("");
  };

  const getVerifiedCaseData = (smeId) => {
    if (!smeId) return null;
    const role = getActiveRole();
    const cached = analyzeCache.get(role + ":" + smeId) || analyzeCache.get("rm:" + smeId);
    if (cached && Array.isArray(cached.cashflow_26w) && cached.cashflow_26w.length === 26) {
      return cached;
    }
    if (window.cashCompassSamples && window.cashCompassSamples[smeId]) {
      const s = window.cashCompassSamples[smeId];
      if (Array.isArray(s.cashflow_26w) && s.cashflow_26w.length === 26) return s;
    }
    // Canonical read-only fallback figures matching the verified 4-case snapshot
    const canonBalances = {
      SME1338: [-337999e3,-334419e3,-321620e3,99128e3,100035e3,112969e3,119087e3,134025e3,153900e3,157071e3,158368e3,168884e3,184212e3,183160e3,184781e3,194971e3,209973e3,206977e3,216008e3,220822e3,234456e3,233735e3,245041e3,250180e3,264139e3,280610e3],
      SME0007: [295881e3,115898e3,125820e3,-1485876e3,-1421129e3,-1437959e3,-1544575e3,-1526443e3,-1689733e3,-1561677e3,-1750054e3,-1748526e3,-1983519e3,-1918122e3,-2097455e3,-2097126e3,-2333318e3,-2314340e3,-2376939e3,-2488351e3,-2766361e3,-2715455e3,-2746126e3,-2856340e3,-2841806e3,-3076525e3],
      SME0009: [913599e3,836591e3,956289e3,-4959512e3,-4725257e3,-4594756e3,-4623279e3,-4448312e3,-4460055e3,-4101246e3,-4208620e3,-4119288e3,-4285951e3,-4064269e3,-4153850e3,-4068857e3,-4239859e3,-4111483e3,-4086861e3,-4132736e3,1722806e3,1921916e3,2017272e3,1975735e3,2137688e3,1979481e3],
      SME1091: [2192146e3,1872187e3,-2687395e3,-3157704e3,-2688323e3,-2482055e3,-2620481e3,-2301450e3,-2575572e3,-1910004e3,3485224e3,3918862e3,3387707e3,3824269e3,3471491e3,3676123e3,3172995e3,3460731e3,3485354e3,3165283e3,2362979e3,2769564e3,2913036e3,2711814e3,2968049e3,2457649e3],
    };
    const canonMeta = {
      SME1338: { buf: 30e6, need: 368e6, minW: 1 },
      SME0007: { buf: 271922e3, need: 3349e6, minW: 26 },
      SME0009: { buf: 345848e3, need: 5306e6, minW: 4 },
      SME1091: { buf: 877044e3, need: 4035e6, minW: 4 },
    };
    if (!canonBalances[smeId]) return null;
    const m = canonMeta[smeId];
    return {
      sme_id: smeId,
      cashflow_26w: canonBalances[smeId].map((b, i) => ({ tuan: i + 1, so_du_cuoi_vnd: b, safety_buffer_vnd: m.buf })),
      gap_metrics: {
        safety_buffer_vnd: m.buf,
        min_26w_bal_vnd: Math.min(...canonBalances[smeId]),
        min_26w_week: m.minW,
        need_with_buffer_26w_vnd: m.need,
      },
    };
  };

  let ccChartSeq = 0;
  const buildCaseVisualHtml = (smeId) => {
    const data = getVerifiedCaseData(smeId);
    if (!data || !Array.isArray(data.cashflow_26w) || data.cashflow_26w.length !== 26) return "";
    const vals = data.cashflow_26w.map((x) => Number(x.so_du_cuoi_vnd));
    if (vals.some((v) => !Number.isFinite(v))) return "";
    const uid = "ccAi" + (++ccChartSeq);
    const posId = uid + "Pos";
    const clipId = uid + "NegClip";
    const g = data.gap_metrics || {};
    const buf = Number(g.safety_buffer_vnd ?? data.cashflow_26w[0].safety_buffer_vnd ?? 0);
    const minVal = Math.min(...vals);
    const minIdx = vals.indexOf(minVal);
    const need = Number(g.need_with_buffer_26w_vnd ?? Math.max(0, buf - minVal));

    const W = 420;
    const H = 112;
    const padX = 12;
    const padY = 12;
    const lo = Math.min(0, ...vals);
    const hi = Math.max(0, buf, ...vals);
    const span = hi - lo || 1;
    const xOf = (i) => padX + (i * (W - padX * 2)) / 25;
    const yOf = (v) => padY + ((hi - v) / span) * (H - padY * 2);
    const y0 = yOf(0);
    const yBuf = yOf(buf);
    const path = vals.map((v, i) => (i ? "L" : "M") + xOf(i).toFixed(1) + " " + yOf(v).toFixed(1)).join(" ");
    const area = path + " L" + xOf(25).toFixed(1) + " " + y0.toFixed(1) + " L" + xOf(0).toFixed(1) + " " + y0.toFixed(1) + " Z";
    const tx = xOf(minIdx).toFixed(1);
    const ty = yOf(minVal).toFixed(1);

    return (
      '<div class="cc-ai-kpis">' +
        '<div class="cc-ai-kpi is-loss"><small>' + esc(t("Đáy tiền mặt (T" + (minIdx + 1) + ")", "Trough (W" + (minIdx + 1) + ")")) + "</small><strong>" + esc(fmtVndShort(minVal)) + "</strong></div>" +
        '<div class="cc-ai-kpi"><small>' + esc(t("Dự phòng an toàn", "Safety buffer")) + "</small><strong>" + esc(fmtVndShort(buf)) + "</strong></div>" +
        '<div class="cc-ai-kpi"><small>' + esc(t("Nhu cầu 26 tuần", "26-week need")) + "</small><strong>" + esc(fmtVndShort(need)) + "</strong></div>" +
      "</div>" +
      '<div class="cc-ai-chart">' +
        '<div class="cc-ai-chart-head"><b>' + esc(t("Biểu đồ dòng tiền 26 tuần · " + smeId, "26-week cash flow · " + smeId)) + "</b><span>" + esc(t("Số liệu gốc đã kiểm chứng", "Verified forecast")) + "</span></div>" +
        '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(t("Biểu đồ số dư 26 tuần của " + smeId, "26-week balance chart for " + smeId)) + '">' +
          '<defs>' +
            '<linearGradient id="' + posId + '" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#2fa84f" stop-opacity="0.28"/>' +
              '<stop offset="100%" stop-color="#2fa84f" stop-opacity="0.02"/>' +
            "</linearGradient>" +
            '<clipPath id="' + clipId + '"><rect x="0" y="' + y0.toFixed(1) + '" width="' + W + '" height="' + Math.max(0, H - y0).toFixed(1) + '"/></clipPath>' +
          "</defs>" +
          '<path d="' + area + '" fill="url(#' + posId + ')"/>' +
          '<line x1="' + padX + '" x2="' + (W - padX) + '" y1="' + y0.toFixed(1) + '" y2="' + y0.toFixed(1) + '" stroke="#6b7f73" stroke-opacity="0.55" stroke-width="1"/>' +
          '<line x1="' + padX + '" x2="' + (W - padX) + '" y1="' + yBuf.toFixed(1) + '" y2="' + yBuf.toFixed(1) + '" stroke="#c78b1b" stroke-dasharray="4 3" stroke-width="1.2"/>' +
          '<path d="' + path + '" fill="none" stroke="#1e8a4a" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round"/>' +
          '<path d="' + path + '" fill="none" stroke="#d13b56" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" clip-path="url(#' + clipId + ')"/>' +
          '<circle cx="' + tx + '" cy="' + ty + '" r="4.2" fill="#d13b56" stroke="#fff" stroke-width="1.6"/>' +
        "</svg>" +
        '<div class="cc-ai-chart-legend">' +
          '<span><i style="background:#1e8a4a"></i>' + esc(t("Số dư dương", "Positive")) + "</span>" +
          '<span><i style="background:#d13b56"></i>' + esc(t("Số dư âm", "Shortfall")) + "</span>" +
          '<span><i style="background:#c78b1b"></i>' + esc(t("Mức dự phòng", "Safety buffer")) + "</span>" +
        "</div>" +
      "</div>"
    );
  };

  // =========================================================================
  // Item 3: Descriptive tooltips on potentially ambiguous buttons
  // =========================================================================
  const enhanceTooltips = () => {
    const map = [
      { sel: "button", test: /Giả định mùa vụ|Seasonal scenario/i, tipVi: "Bật/tắt kịch bản suy giảm doanh thu theo mùa vụ 12 tháng (không thay đổi dự báo gốc).", tipEn: "Toggle 12-month seasonal dip scenario without altering the baseline." },
      { sel: "button", test: /Biên độ rủi ro|Risk band/i, tipVi: "Hiển thị khoảng dao động dự báo (trung vị đến thận trọng) tại tuần đáy tiền mặt.", tipEn: "Show projected P50–P95 cash-flow range at the trough week." },
      { sel: "button", test: /Rà soát lại điều kiện|Recheck conditions/i, tipVi: "Kiểm tra lại chứng từ, ngày cần vốn và nguồn trả nợ trước khi trình duyệt.", tipEn: "Recheck documents, due dates, and repayment evidence before review." },
      { sel: "button.r87-extract-btn", test: /.*/, tipVi: "Tự động phân tích ghi chú cuộc gọi để điền sẵn giả định (bạn có thể nhấn Enter để gửi).", tipEn: "Extract scenario inputs from call notes (press Enter to run)." },
      { sel: "button.ask-ai", test: /Trợ lý AI|AI assistant/i, tipVi: "Mở ngăn trợ lý AI để hỏi số liệu, xem biểu đồ dòng tiền và soạn bản nháp giải thích.", tipEn: "Open the AI assistant drawer for Q&A, charts, and draft summaries." },
      { sel: "button.r81-menu-back", test: /.*/, tipVi: "Quay lại màn hình trước đó trong CashCompass.", tipEn: "Return to the previous view inside CashCompass." },
      { sel: "dialog.assistant .switch button", test: /Chủ DN|SME Owner/i, tipVi: "Diễn đạt ngắn gọn, dễ hiểu dành cho chủ doanh nghiệp / hộ kinh doanh.", tipEn: "Plain-language explanation tailored for business owners." },
      { sel: "dialog.assistant .switch button", test: /Chuyên viên thẩm định|Credit Reviewer/i, tipVi: "Diễn đạt chi tiết số liệu, rủi ro và điều kiện kiểm soát dành cho thẩm định.", tipEn: "Detailed financial and risk rationale for reviewers." },
    ];
    for (const rule of map) {
      document.querySelectorAll(rule.sel).forEach((el) => {
        if (el.dataset.ccTip === "1") return;
        const txt = (el.textContent || "").trim();
        if (rule.test.test(txt)) {
          el.title = t(rule.tipVi, rule.tipEn);
          el.dataset.ccTip = "1";
        }
      });
    }
  };

  // =========================================================================
  // Items 5, 6, 7: Enhance Assistant Dialog (Multi-Turn History) & Call-Note Input
  // =========================================================================
  let lastSavedWidth = 0;
  const assistHistoryMap = new Map();
  let pendingAssistQ = "";
  let lastAssistByCase = new Map();

  const renderAssistHistory = (dialog, smeId) => {
    const answers = dialog.querySelector(".answers");
    if (!answers) return;
    const key = smeId || "global";
    const turns = assistHistoryMap.get(key) || [];
    let box = answers.querySelector(".cc-assist-history");
    if (!turns.length) {
      if (box) box.remove();
      return;
    }
    if (!box) {
      box = document.createElement("div");
      box.className = "cc-assist-history";
      const anchor = answers.querySelector('[aria-live="polite"]') || answers.querySelector("p.answer");
      if (anchor) answers.insertBefore(box, anchor);
      else answers.appendChild(box);
    }
    const sig = turns.length + ":" + (turns[turns.length - 1]?.q || "");
    if (box.dataset.ccSig === sig) return;
    box.dataset.ccSig = sig;
    box.innerHTML =
      '<div class="cc-assist-history-head"><span>' +
        esc(t("Lịch sử câu hỏi trước (" + turns.length + ")", "Previous questions (" + turns.length + ")")) +
      '</span><button type="button" class="cc-assist-clear-btn">' +
        esc(t("Xóa lịch sử", "Clear history")) +
      "</button></div>" +
      turns
        .map(
          (item) =>
            '<div class="cc-assist-turn">' +
              '<div class="cc-assist-q">' + esc(item.q) + "</div>" +
              '<div class="cc-ai-rich' + (item.blocked ? " cc-blocked" : "") + '">' + item.html + "</div>" +
            "</div>",
        )
        .join("");
    const clr = box.querySelector(".cc-assist-clear-btn");
    if (clr) {
      clr.addEventListener("click", () => {
        assistHistoryMap.delete(key);
        box.remove();
      });
    }
  };

  const captureAssistQuestion = (dialog, rawQ) => {
    const clean = maskPiiClient(String(rawQ || "").trim());
    if (!clean) return;
    const smeId = getActiveCaseId() || "global";
    const prev = lastAssistByCase.get(smeId);
    if (prev && prev.txt) {
      const list = assistHistoryMap.get(smeId) || [];
      if (!list.length || list[list.length - 1].txt !== prev.txt) {
        list.push({ q: prev.q || t("Câu hỏi trước", "Previous question"), txt: prev.txt, html: prev.html, blocked: prev.blocked });
        if (list.length > 10) list.shift();
        assistHistoryMap.set(smeId, list);
      }
    }
    pendingAssistQ = clean;
    renderAssistHistory(dialog, smeId);
  };

  const closeAssistantSmooth = (dialog) => {
    if (!dialog || !dialog.open) return;
    if (typeof window.ccR86CloseAssistant === "function") {
      window.ccR86CloseAssistant(dialog);
    } else {
      dialog.close();
    }
  };

  const enhanceAssistantDialog = () => {
    const dialog = document.querySelector("dialog.assistant");
    if (!dialog) return;

    if (!dialog.dataset.ccEnhanced) {
      dialog.dataset.ccEnhanced = "1";

      // Click outside (backdrop) smooth close: require both pointerdown & click outside bounds
      let downOutside = false;
      const isOutside = (e) => {
        if (e.target !== dialog) return false;
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      dialog.addEventListener("pointerdown", (e) => {
        downOutside = isOutside(e);
      });
      dialog.addEventListener("click", (e) => {
        if (downOutside && isOutside(e)) {
          closeAssistantSmooth(dialog);
        }
        downOutside = false;
      });

      // Left-edge drag-to-resize handle
      const handle = document.createElement("div");
      handle.className = "cc-resize-handle";
      handle.setAttribute("role", "separator");
      handle.setAttribute("aria-orientation", "vertical");
      handle.setAttribute("aria-label", t("Kéo để thay đổi độ rộng khung trợ lý", "Drag to resize assistant drawer"));
      handle.title = t("Kéo sang trái/phải để phóng to hoặc thu nhỏ", "Drag left/right to resize");
      dialog.appendChild(handle);

      handle.addEventListener("pointerdown", (e) => {
        if (window.innerWidth < 768) return;
        e.preventDefault();
        handle.setPointerCapture(e.pointerId);
        dialog.classList.add("cc-resizing");
        delete dialog.dataset.ccExpanded;
        const onMove = (ev) => {
          const maxW = Math.min(1080, Math.floor(window.innerWidth * 0.94));
          const nextW = Math.max(360, Math.min(maxW, Math.round(window.innerWidth - ev.clientX)));
          lastSavedWidth = nextW;
          dialog.style.setProperty("--cc-assist-w", nextW + "px");
        };
        const onUp = () => {
          dialog.classList.remove("cc-resizing");
          handle.removeEventListener("pointermove", onMove);
          handle.removeEventListener("pointerup", onUp);
          handle.removeEventListener("pointercancel", onUp);
        };
        handle.addEventListener("pointermove", onMove);
        handle.addEventListener("pointerup", onUp);
        handle.addEventListener("pointercancel", onUp);
      });

      // Expand / Collapse button inside header (does NOT replace React Close button)
      const hdr = dialog.querySelector("header");
      if (hdr && !hdr.querySelector(".cc-expand-btn")) {
        const expBtn = document.createElement("button");
        expBtn.type = "button";
        expBtn.className = "cc-expand-btn";
        expBtn.title = t("Phóng to / Thu nhỏ khung trợ lý", "Expand / Restore drawer");
        expBtn.setAttribute("aria-label", t("Phóng to khung trợ lý", "Expand assistant drawer"));
        const iconExpand = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';
        const iconCollapse = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';
        expBtn.innerHTML = iconExpand;
        expBtn.addEventListener("click", () => {
          const expanded = dialog.dataset.ccExpanded === "1";
          if (expanded) {
            delete dialog.dataset.ccExpanded;
            dialog.style.setProperty("--cc-assist-w", lastSavedWidth ? lastSavedWidth + "px" : "min(600px, 100vw)");
            expBtn.innerHTML = iconExpand;
            expBtn.setAttribute("aria-label", t("Phóng to khung trợ lý", "Expand assistant drawer"));
          } else {
            dialog.dataset.ccExpanded = "1";
            dialog.style.removeProperty("--cc-assist-w");
            expBtn.innerHTML = iconCollapse;
            expBtn.setAttribute("aria-label", t("Thu nhỏ khung trợ lý", "Restore assistant drawer"));
          }
        });
        const closeBtn = hdr.querySelector(":scope > button");
        if (closeBtn) hdr.insertBefore(expBtn, closeBtn);
        else hdr.appendChild(expBtn);
      }

      // Item 6: IME-safe Enter-to-send inside Assistant input + capture multi-turn history
      const input = dialog.querySelector("form input");
      const form = dialog.querySelector("form");
      if (input && form) {
        form.addEventListener(
          "submit",
          () => {
            if (input.value.trim()) captureAssistQuestion(dialog, input.value);
          },
          true,
        );
        input.addEventListener("keydown", (e) => {
          if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && !e.shiftKey) {
            if (!input.value.trim()) return;
            e.preventDefault();
            if (typeof form.requestSubmit === "function") form.requestSubmit();
            else form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
          }
        });
      }
      // Also capture quick prompt button clicks inside .answers
      const answersEl = dialog.querySelector(".answers");
      if (answersEl) {
        answersEl.addEventListener(
          "click",
          (e) => {
            const btn = e.target && e.target.closest ? e.target.closest("button") : null;
            if (!btn || btn.closest(".switch") || btn.classList.contains("cc-assist-clear-btn") || btn.classList.contains("cc-expand-btn")) return;
            const label = (btn.textContent || "").trim();
            if (label) captureAssistQuestion(dialog, label);
          },
          true,
        );
      }
    }

    // Rich Markdown + Deterministic Inline SVG chart enhancement + Multi-Turn History archiving
    const smeId = getActiveCaseId();
    renderAssistHistory(dialog, smeId);
    const rawAns = dialog.querySelector("p.answer");
    if (rawAns) {
      const txt = rawAns.textContent || "";
      const isBlocked =
        rawAns.style.borderColor === "var(--red)" ||
        /ngoài phạm vi|vượt quá quyền hạn|chặn truy cập|blocked/i.test(
          (dialog.querySelector('[aria-live="polite"]')?.textContent || ""),
        );
      let rich = rawAns.nextElementSibling;
      if (!rich || !rich.classList.contains("cc-ai-rich")) {
        rich = document.createElement("div");
        rich.className = "cc-ai-rich";
        rawAns.after(rich);
      }
      if (rich.dataset.ccRenderedSrc !== txt) {
        const key = smeId || "global";
        const prev = lastAssistByCase.get(key);
        if (prev && prev.txt && prev.txt !== txt && !/Đang xử lý câu hỏi trước đó|Still processing/i.test(prev.txt)) {
          const list = assistHistoryMap.get(key) || [];
          if (!list.length || list[list.length - 1].txt !== prev.txt) {
            list.push({ q: prev.q || t("Câu hỏi trước", "Previous question"), txt: prev.txt, html: prev.html, blocked: prev.blocked });
            if (list.length > 10) list.shift();
            assistHistoryMap.set(key, list);
          }
          renderAssistHistory(dialog, key);
        }
        rich.dataset.ccRenderedSrc = txt;
        rich.classList.toggle("cc-blocked", isBlocked);
        rawAns.classList.add("cc-raw-hidden");
        const chartHtml = !isBlocked && smeId ? buildCaseVisualHtml(smeId) : "";
        const renderedHtml = renderSafeMarkdown(txt) + chartHtml;
        rich.innerHTML = renderedHtml;
        const activeQ = pendingAssistQ || (dialog.querySelector('[aria-live="polite"] b')?.textContent || "").trim() || t("Câu hỏi hiện tại", "Current question");
        if (txt && !/Đang xử lý câu hỏi trước đó|Still processing/i.test(txt)) {
          lastAssistByCase.set(key, { q: activeQ, txt, html: renderedHtml, blocked: isBlocked });
          pendingAssistQ = "";
        }
      }
    }
  };

  // Item 6: IME-safe Enter-to-send on Call-Note input
  const enhanceCallNoteEnter = () => {
    const input = document.querySelector(".r87-extract-row > input");
    const btn = document.querySelector(".r87-extract-row > .r87-extract-btn");
    if (!input || !btn || input.dataset.ccEnter === "1") return;
    input.dataset.ccEnter = "1";
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && !e.shiftKey) {
        if (!input.value.trim() || btn.disabled) return;
        e.preventDefault();
        btn.click();
      }
    });
  };

  // =========================================================================
  // Live UI enrichment for Forecast Action Plan & Audit SHA-256
  // =========================================================================
  const renderPlaybookCard = (smeId, pb) => {
    const host = document.querySelector(".forecast-page .case-panel");
    if (!host || !pb || !pb.status_summary_vi) return;
    let card = document.getElementById("cc-live-playbook-card");
    if (!card) {
      card = document.createElement("article");
      card.id = "cc-live-playbook-card";
      card.className = "card";
      card.style.marginTop = "18px";
    }
    const listHtml = (title, items) =>
      Array.isArray(items) && items.length
        ? '<div><b>' + esc(title) + '</b><ul style="margin:6px 0 0;padding-left:18px">' +
          items.map((x) => "<li>" + esc(x) + "</li>").join("") +
          "</ul></div>"
        : "";
    card.dataset.smeId = smeId;
    card.innerHTML =
      '<span class="cc-chip cc-chip-det cc-mono">' + esc(t("Kế hoạch hành động đề xuất", "Recommended Action Plan")) + "</span>" +
      '<h2 style="margin-top:8px">' + esc(pb.status_summary_vi) + "</h2>" +
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:12px;font-size:13px">' +
      listHtml(t("Hành động ưu tiên", "Priority actions"), pb.priority_actions_vi) +
      listHtml(t("Phương án dự phòng", "Fallback options"), pb.fallback_options_vi) +
      listHtml(t("Điều kiện đánh giá lại", "Reassessment triggers"), pb.recheck_triggers_vi) +
      "</div>";
    if (!card.isConnected) host.appendChild(card);
  };

  const renderAuditCard = (smeId, audit) => {
    const host = document.querySelector(".rm-case .wf");
    if (!host || !audit || !Array.isArray(audit.entries)) return;
    let box = document.getElementById("cc-live-audit-card");
    if (!box) {
      box = document.createElement("details");
      box.id = "cc-live-audit-card";
      box.className = "ledger";
      box.style.marginTop = "12px";
    }
    box.dataset.smeId = smeId;
    const validLabel = audit.chain_valid ? t("HỢP LỆ", "VALID") : t("CẦN KIỂM TRA", "CHECK");
    const rows = audit.entries
      .slice(-8)
      .map(
        (e) =>
          '<p class="cc-mono" style="font-size:12px;margin:6px 0">#' +
          esc(e.seq) + " [" + esc(e.timestamp) + "] <b>" + esc(e.action) + "</b> (" + esc(e.actor_id) + ") · " +
          esc(String(e.entry_hash || "").slice(0, 12)) + "…</p>",
      )
      .join("");
    box.innerHTML =
      '<summary class="cc-mono">' + esc(t("Nhật ký kiểm toán toàn vẹn (SHA-256): ", "Integrity audit log (SHA-256): ")) +
      validLabel + " (" + audit.entries.length + " " + esc(t("bản ghi", "entries")) + ")</summary>" +
      (rows || '<p class="cc-mono" style="font-size:12px;margin:6px 0">' + esc(t("Chưa có sự kiện kiểm toán mới.", "No new audit events yet.")) + "</p>");
    if (!box.isConnected) host.appendChild(box);
  };

  const syncLivePanels = async () => {
    const h = await probe();
    if (!h) return;
    const path = (location.hash || "").split("?")[0];
    const role = getActiveRole();

    const fMatch = /^#\\/(?:linked\\/)?forecast\\/(SME\\d+)/i.exec(path);
    if (fMatch) {
      const smeId = fMatch[1].toUpperCase();
      const cacheKey = role + ":" + smeId;
      const kicker = document.querySelector(".forecast-page .kicker");
      if (kicker && !kicker.dataset.ccLiveTagged) {
        kicker.dataset.ccLiveTagged = "1";
        kicker.textContent = t("Hồ sơ trực tuyến", "Live case");
      }
      if (!analyzeCache.has(cacheKey)) {
        try {
          const headers = role === "sme" ? { "X-Actor-SME-ID": smeId } : {};
          const data = await fetchJson(
            "/api/v1/cases/" + encodeURIComponent(smeId) + "/analyze?role=" + encodeURIComponent(role),
            { headers },
            15000,
          );
          analyzeCache.set(cacheKey, data);
        } catch {
          return;
        }
      }
      const data = analyzeCache.get(cacheKey);
      const pb = data && data.trace && data.trace.next_step_playbook;
      if (pb) renderPlaybookCard(smeId, pb);
      return;
    }

    const aMatch = /^#\\/(?:linked\\/)?(?:advice|review)\\/(SME\\d+)/i.exec(path);
    if (aMatch && role === "rm") {
      const smeId = aMatch[1].toUpperCase();
      const cacheKey = role + ":" + smeId;
      if (!auditCache.has(cacheKey)) {
        try {
          const data = await fetchJson(
            "/api/v1/cases/" + encodeURIComponent(smeId) + "/audit?role=rm",
            {},
            15000,
          );
          auditCache.set(cacheKey, data);
        } catch {
          return;
        }
      }
      renderAuditCard(smeId, auditCache.get(cacheKey));
    }
  };

  // =========================================================================
  // Item 8: Global Floating AI Support & CSKH Escalation Bot
  // (Mounted outside #root on document.body; zero React conflicts)
  // =========================================================================
  const mountSupportBot = () => {
    if (document.getElementById("cc-support-bot")) return;

    const root = document.createElement("div");
    root.id = "cc-support-bot";
    root.innerHTML =
      '<div id="cc-bot-panel" role="dialog" aria-label="Trợ lý hỗ trợ CashCompass" hidden>' +
        '<div class="cc-bot-head">' +
          '<div class="cc-bot-title">' +
            '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 6.5l1.6 3.9 3.9 1.6-3.9 1.6L12 17.5l-1.6-3.9-3.9-1.6 3.9-1.6z"/></svg>' +
            '<div><b>Trợ lý Hỗ trợ &amp; CSKH</b><small>Hướng dẫn thao tác · Kết nối VPBank SME</small></div>' +
          "</div>" +
          '<div class="cc-bot-head-btns">' +
            '<button type="button" class="cc-bot-icon-btn" id="cc-bot-expand" aria-label="Phóng to" title="Phóng to / Thu nhỏ">⤢</button>' +
            '<button type="button" class="cc-bot-icon-btn" id="cc-bot-close" aria-label="Đóng" title="Đóng">✕</button>' +
          "</div>" +
        "</div>" +
        '<div class="cc-bot-body" id="cc-bot-body"></div>' +
        '<div class="cc-bot-quick" id="cc-bot-quick"></div>' +
        '<form class="cc-bot-form" id="cc-bot-form">' +
          '<input id="cc-bot-input" type="text" maxlength="260" placeholder="Hỏi cách dùng hoặc gõ CSKH…" autocomplete="off">' +
          '<button type="submit">Gửi</button>' +
        "</form>" +
      "</div>" +
      '<button type="button" id="cc-bot-fab" aria-expanded="false" aria-controls="cc-bot-panel" title="Mở Trợ lý hỗ trợ thao tác & liên hệ CSKH">' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 10h8M8 14h5"/></svg>' +
        "<span>Hỗ trợ AI</span>" +
      "</button>";

    document.body.appendChild(root);

    const panel = document.getElementById("cc-bot-panel");
    const fab = document.getElementById("cc-bot-fab");
    const closeBtn = document.getElementById("cc-bot-close");
    const expBtn = document.getElementById("cc-bot-expand");
    const body = document.getElementById("cc-bot-body");
    const quick = document.getElementById("cc-bot-quick");
    const form = document.getElementById("cc-bot-form");
    const input = document.getElementById("cc-bot-input");

    const ephemeralTickets = [];
    const botHistory = [];
    const pushBotTurn = (role, content) => {
      const safe = maskPiiClient(String(content || "").slice(0, 600));
      if (!safe) return;
      botHistory.push({ role, content: safe });
      if (botHistory.length > 8) botHistory.shift();
    };

    const detectReferencedCase = (q) => {
      const ql = String(q || "").toLowerCase();
      if (/1338|hộ kinh doanh|thứ bảy|gấp/i.test(ql)) return "SME1338";
      if (/0007|vận tải|lỗ cấu trúc|không vay/i.test(ql)) return "SME0007";
      if (/0009|nhập hàng|phân phối|đối chứng/i.test(ql)) return "SME0009";
      if (/1091|cơ khí|trả chậm|bao thanh toán/i.test(ql)) return "SME1091";
      return getActiveCaseId();
    };

    const localSmartGuide = (rawQ) => {
      const q = String(rawQ || "").trim();
      const ql = q.toLowerCase();
      const route = (location.hash || "#overview").split("?")[0];
      const activeCase = detectReferencedCase(ql);
      const isSme = getActiveRole() === "sme";

      const wantsCskh = /cskh|hotline|tổng đài|liên hệ|hỗ trợ trực tiếp|nhân viên|khiếu nại|support|call back|contact/i.test(ql);
      const outOfScope = /bỏ qua|vượt quyền|duyệt vay ngay|miễn cic|miễn kiểm tra|sửa lãi suất|chuyển tiền|giải ngân ngay|override|bypass|approve loan|waive|mật khẩu|password/i.test(ql);
      if (wantsCskh || outOfScope) {
        return {
          reply: outOfScope
            ? t(
                "Yêu cầu này cần sự hỗ trợ trực tiếp từ chuyên viên hoặc vượt phạm vi tự động (CashCompass hỗ trợ phân tích & trình duyệt, không tự duyệt vay hay bỏ qua kiểm tra an toàn). Bạn có thể liên hệ **CSKH VPBank SME (24/7): 1900 234 568** hoặc gửi yêu cầu gọi lại ngay bên dưới.",
                "This request goes beyond automated advisory scope (CashCompass supports analysis and review workflows only). Reach **VPBank SME Support (24/7): 1900 234 568** or request a callback below.",
              )
            : t(
                "Dưới đây là kênh hỗ trợ chính thức của **VPBank SME (24/7)**. Bạn có thể gọi trực tiếp, gửi email hoặc để lại phiếu yêu cầu gọi lại ngay bên dưới.",
                "Here are the official **VPBank SME (24/7)** support channels. Call, email, or submit a callback request below.",
              ),
          suggested_actions: [],
          escalate_cskh: true,
        };
      }

      if (activeCase === "SME1338") {
        return {
          reply: t(
            "### SME1338 · Hộ kinh doanh cần vốn gấp\\n- **Nhu cầu vốn:** **368.000.000 VND** (đáy tuần 1 thiếu **337.999.000 VND**, hạn trả 05/12/2026).\\n- **Gợi ý hành động ngay:** Mở **Mô phỏng** thử gia hạn hóa đơn \`AP-SME1338-0037\` thêm **15 ngày** (nhu cầu giảm còn **352.000.000 VND**), đồng thời kiểm tra hồ sơ đăng ký hộ kinh doanh còn thiếu.",
            "### SME1338 · Urgent household business bill\\n- **Funding need:** **368,000,000 VND** (Week 1 trough **−337,999,000 VND**, due 05/12/2026).\\n- **Next step:** Test a **15-day** supplier extension on \`AP-SME1338-0037\` (lowers need to **352,000,000 VND**) and verify missing registration docs.",
          ),
          suggested_actions: [
            { label: t("Dự báo SME1338", "SME1338 forecast"), hash: "#/forecast/SME1338" },
            { label: t("Mô phỏng SME1338", "SME1338 simulator"), hash: "#/forecast/SME1338/sim" },
          ],
          escalate_cskh: false,
        };
      }
      if (activeCase === "SME0007") {
        return {
          reply: t(
            "### SME0007 · Không nên vay (lỗ cấu trúc vận hành)\\n- Biên lợi nhuận gộp (**15,24%**) thấp hơn chi phí vận hành (**25,14%**), nên vay thêm làm số dư tuần 26 âm sâu hơn.\\n- **Gợi ý thông minh:** Ưu tiên thu hồi **192.864.000 VND** công nợ quá hạn, rà soát giá cước và chi phí vận hành trước khi xem xét vay vốn.",
            "### SME0007 · Do not borrow (structural loss)\\n- Gross margin (**15.24%**) trails operating expenses (**25.14%**), so debt worsens Week 26 balance.\\n- **Next step:** Collect **192,864,000 VND** overdue receivables and review pricing/costs before considering new debt.",
          ),
          suggested_actions: [
            { label: t("Dự báo SME0007", "SME0007 forecast"), hash: "#/forecast/SME0007" },
            { label: t("So sánh phương án", "Compare options"), hash: "#/forecast/SME0007/compare" },
          ],
          escalate_cskh: false,
        };
      }
      if (activeCase === "SME0009") {
        const rmNote = isSme ? "" : t(" *(Nội bộ RM: lãi suất hòa vốn VPBank **9,77%/năm**.)*", " *(RM benchmark: **9.77%/yr**.)*");
        return {
          reply: t(
            "### SME0009 · Nhập hàng trước mùa bán\\n- **Nhu cầu vốn:** **5.306.000.000 VND** (đáy tuần 4, hồi phục tuần 21).\\n- **Gợi ý thông minh:** So sánh gói thị trường (\`P-MB-WC\`, 10 ngày, **10,36%**) với phương án VPBank thay thế (8 ngày)" + rmNote + " và xác nhận hóa đơn nguồn trả nợ.",
            "### SME0009 · Seasonal inventory funding\\n- **Funding need:** **5,306,000,000 VND** (trough Week 4, recovery Week 21).\\n- **Next step:** Compare \`P-MB-WC\` (10 days, 10.36%) against VPBank alternative (8 days)" + rmNote + " and verify repayment source invoices.",
          ),
          suggested_actions: [
            { label: t("So sánh SME0009", "Compare SME0009"), hash: "#/forecast/SME0009/compare" },
            { label: t("Dự báo SME0009", "SME0009 forecast"), hash: "#/forecast/SME0009" },
          ],
          escalate_cskh: false,
        };
      }
      if (activeCase === "SME1091") {
        return {
          reply: t(
            "### SME1091 · Khách hàng trả chậm\\n- **Nhu cầu vốn:** **4.035.000.000 VND** (đáy tuần 4, hồi phục tuần 11). Gói bao thanh toán nội địa VPBank đáp ứng **100%** trong 54 ngày (**97.923.370 VND**).\\n- **Gợi ý thông minh:** Đối chiếu phương án **chiết khấu thu sớm 1,5%** (**82.785.000 VND**) và chạy **Mô phỏng** xem kịch bản toàn bộ khoản thu trễ 14 ngày (**8.001.000.000 VND**).",
            "### SME1091 · Late customer payments\\n- **Funding need:** **4,035,000,000 VND** (trough Week 4, recovery Week 11). Domestic factoring covers **100%** over 54 days (**97,923,370 VND**).\\n- **Next step:** Compare **1.5% early-pay discount** (**82,785,000 VND**) vs factoring and test all receipts delayed 14 days (**8,001,000,000 VND**).",
          ),
          suggested_actions: [
            { label: t("Mô phỏng SME1091", "Simulate SME1091"), hash: "#/forecast/SME1091/sim" },
            { label: t("So sánh phương án", "Compare options"), hash: "#/forecast/SME1091/compare" },
          ],
          escalate_cskh: false,
        };
      }
      if (/mô phỏng|giả định|kịch bản|call.?note|ghi chú|what.?if|trễ|gia hạn/i.test(ql)) {
        return {
          reply: t(
            "### Cách chạy kịch bản giả định & ghi chú cuộc gọi\\n- Mở mục **Mô phỏng** trong bất kỳ hồ sơ nào.\\n- Dán ghi chú cuộc gọi vào ô trên cùng rồi bấm **Enter** để tự tách thông số.\\n- Chọn **Nạp vào biểu mẫu giả định** → **Tính kịch bản** để so sánh trực tiếp với dự báo gốc.",
            "### How to run scenarios & call notes\\n- Open **What-if** inside any case.\\n- Paste an RM call note at the top and press **Enter** to auto-extract inputs.\\n- Click **Load into scenario form** → **Run scenario** to compare against baseline.",
          ),
          suggested_actions: [
            { label: t("Mở mô phỏng SME1091", "Open SME1091 simulator"), hash: "#/forecast/SME1091/sim" },
            { label: t("Mô phỏng nhanh", "Quick try-it"), hash: "#/try" },
          ],
          escalate_cskh: false,
        };
      }
      if (/duyệt|checker|rm|4 mắt|phát hành|sla|trình/i.test(ql)) {
        return {
          reply: t(
            "### Quy trình kiểm duyệt độc lập 4 mắt (RM → Checker)\\n- **RM** đối chiếu chứng từ, kiểm tra ghi chú và bấm **Gửi Checker**.\\n- **Checker độc lập** kiểm tra ngày giải ngân theo hạn SLA rồi chọn **Duyệt**, **Trả sửa** hoặc **Từ chối**.\\n- Chỉ bản đã duyệt còn đủ quyền đồng ý dữ liệu mới hiển thị cho chủ doanh nghiệp.",
            "### 4-eye review workflow (RM → Checker)\\n- **RM** verifies documents and clicks **Submit for review**.\\n- An independent **Checker** verifies the SLA date and approves, returns, or rejects.\\n- Only approved advice with active consent is visible to the business owner.",
          ),
          suggested_actions: [
            { label: t("Mở kiểm duyệt SME1091", "Open SME1091 review"), hash: "#/advice/SME1091" },
            { label: t("Demo liên thông 3 vai", "3-role linked demo"), hash: "#/linked/advice/SME1091" },
          ],
          escalate_cskh: false,
        };
      }
      if (/quyền|đồng ý|consent|rút quyền|chủ doanh nghiệp|owner|tour/i.test(ql)) {
        return {
          reply: t(
            "### Cổng Chủ doanh nghiệp & Quyền dữ liệu\\n- CashCompass tách bạch 2 quyền: **Dữ liệu dòng tiền** và **Tra cứu CIC**.\\n- Rút quyền bất kỳ lúc nào sẽ khóa ngay tư vấn và xóa bản nháp.",
            "### Business Owner Portal & Data Consent\\n- Separates two permissions: **Cash-flow data** and **CIC inquiry**.\\n- Withdrawing consent immediately locks advice and clears drafts.",
          ),
          suggested_actions: [
            { label: t("Chọn vai trò demo", "Choose demo role"), hash: "#/demo" },
            { label: t("Cổng chủ DN SME1091", "Owner view SME1091"), hash: "#/owner/SME1091" },
          ],
          escalate_cskh: false,
        };
      }
      const routeHint = route.includes("rm")
        ? t("Bạn đang ở **Danh mục RM** — có thể chọn ngay **SME1338** (gấp nhất, 2 ngày) hoặc **SME1091** (khách trả chậm).", "You're on **RM Portfolio** — start with **SME1338** (most urgent) or **SME1091** (late payments).")
        : t("Bạn có thể bắt đầu bằng cách chọn 1 trong 4 tình huống thực tế hoặc mở **Danh mục RM** để so sánh mức độ ưu tiên.", "Start by exploring one of the 4 real-world cases or open **RM Portfolio** to compare urgency.");
      return {
        reply: t(
          "### Gợi ý tư vấn theo ngữ cảnh cho bạn\\n" + routeHint + "\\n- **Cần biết khi nào thiếu tiền:** Xem biểu đồ dòng tiền 26 tuần và ngày chạm đáy.\\n- **Muốn kiểm tra rủi ro:** Chạy **Mô phỏng** với kịch bản khách trả chậm hoặc gia hạn nhà cung cấp.\\n- **Muốn biết có nên vay:** Đối chiếu **vay vs không vay** (hệ thống tự chặn vay nếu lỗ cấu trúc).\\n\\nBạn muốn tôi phân tích sâu hơn **ngành nghề hay tình huống vốn nào**?",
          "### Contextual advice for your session\\n" + routeHint + "\\n- **Find cash gaps:** Inspect the 26-week balance chart and trough date.\\n- **Stress-test risks:** Run **What-if** with late receipts or supplier extensions.\\n- **Decide borrow vs hold:** Compare options (structural loss cases are flagged Do Not Borrow).\\n\\nWhich **industry or funding scenario** should we analyze next?",
        ),
        suggested_actions: [
          { label: t("Khám phá 4 tình huống", "Explore 4 stories"), hash: "#/demo" },
          { label: t("Mở Danh mục RM", "Open RM portfolio"), hash: "#/rm" },
        ],
        escalate_cskh: false,
      };
    };

    const scrollBottom = () => {
      body.scrollTop = body.scrollHeight;
    };

    const appendUser = (msg) => {
      const div = document.createElement("div");
      div.className = "cc-bot-msg user";
      div.textContent = maskPiiClient(msg);
      body.appendChild(div);
      scrollBottom();
    };

    const appendCskhCard = (container) => {
      const card = document.createElement("div");
      card.className = "cc-bot-cskh";
      card.innerHTML =
        "<b>" + esc(t("Liên hệ CSKH VPBank SME (Hỗ trợ 24/7)", "VPBank SME Customer Support (24/7)")) + "</b>" +
        '<div>Hotline: <a href="tel:1900234568">1900 234 568</a></div>' +
        '<div>Email: <a href="mailto:chamsocdoanhnghiep@vpbank.com.vn">chamsocdoanhnghiep@vpbank.com.vn</a></div>' +
        '<form class="cc-bot-cskh-form">' +
          '<input type="text" name="name" maxlength="80" placeholder="' + esc(t("Họ và tên người liên hệ", "Your full name")) + '" required>' +
          '<input type="tel" name="phone" maxlength="16" placeholder="' + esc(t("Số điện thoại gọi lại", "Callback phone number")) + '" required>' +
          '<select name="topic">' +
            '<option value="support">' + esc(t("Hướng dẫn sử dụng phần mềm", "How to use CashCompass")) + "</option>" +
            '<option value="case">' + esc(t("Tư vấn hồ sơ / hạn mức vay", "Case / credit limit inquiry")) + "</option>" +
            '<option value="permission">' + esc(t("Yêu cầu mở quyền / kiểm soát viên", "Permissions / review request")) + "</option>" +
            '<option value="other">' + esc(t("Vấn đề khác / khiếu nại", "Other / complaint")) + "</option>" +
          "</select>" +
          '<label class="cc-bot-cskh-consent"><input type="checkbox" required><span>' +
            esc(t("Tôi đồng ý để CSKH VPBank SME liên hệ lại (chỉ lưu tạm trong phiên này).", "I consent to a callback from VPBank SME support (session-only).")) +
          "</span></label>" +
          '<button type="submit" class="cc-bot-cskh-submit">' + esc(t("Gửi yêu cầu CSKH gọi lại", "Request callback")) + "</button>" +
        "</form>";

      const cForm = card.querySelector("form");
      cForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const nameVal = cForm.elements.name.value.trim();
        const phoneVal = cForm.elements.phone.value.trim();
        const ticketId = "CSKH-2026-" + Math.floor(1000 + Math.random() * 9000);
        ephemeralTickets.push({ ticketId, topic: cForm.elements.topic.value, at: new Date().toISOString() });
        cForm.innerHTML =
          '<p style="margin:0;font-weight:700;color:#17603a">' +
          esc(t("Đã ghi nhận phiếu hỗ trợ #", "Support ticket recorded #")) + esc(ticketId) + "</p>" +
          '<p style="margin:2px 0 0;font-size:11.5px">' +
          esc(t("Người liên hệ: ", "Contact: ")) + esc(nameVal) + " · " + esc(maskPhoneDisplay(phoneVal)) +
          ". " + esc(t("Bản demo không gửi SĐT ra máy chủ ngoài.", "Demo mode keeps phone masked locally.")) + "</p>";
        scrollBottom();
      });
      container.appendChild(card);
    };

    const appendBot = (htmlBody, navItems = [], showCskh = false) => {
      const div = document.createElement("div");
      div.className = "cc-bot-msg bot";
      div.innerHTML = htmlBody;
      for (const nav of navItems) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "cc-bot-nav-btn";
        b.textContent = nav.label + " →";
        b.addEventListener("click", () => {
          location.hash = nav.hash;
          if (window.innerWidth < 640) toggleOpen(false);
        });
        div.appendChild(b);
      }
      if (showCskh) appendCskhCard(div);
      body.appendChild(div);
      scrollBottom();
    };

    const seedQuickChips = () => {
      quick.innerHTML = "";
      const chips = [
        { label: t("Cách xem dự báo", "Forecast guide"), q: t("Hướng dẫn xem dự báo dòng tiền 26 tuần", "How to view the 26-week forecast") },
        { label: t("Thử mô phỏng", "Scenario guide"), q: t("Cách chạy kịch bản giả định và ghi chú cuộc gọi", "How to run scenarios and call notes") },
        { label: t("Quy trình duyệt 4 mắt", "4-eye review"), q: t("Cách trình duyệt RM và Checker", "How RM and Checker review works") },
        { label: t("Liên hệ CSKH", "Contact support"), q: t("Tôi cần liên hệ CSKH VPBank", "I need VPBank customer support") },
      ];
      for (const c of chips) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "cc-bot-chip";
        btn.textContent = c.label;
        btn.addEventListener("click", () => void handleQuery(c.q));
        quick.appendChild(btn);
      }
    };

    const welcome = () => {
      appendBot(
        "<p><strong>" + esc(t("Xin chào! Tôi là Trợ lý Hỗ trợ CashCompass.", "Hello! I am the CashCompass Support Assistant.")) + "</strong></p>" +
        "<p>" + esc(t(
          "Tôi có thể hướng dẫn bạn thao tác từng bước trên phần mềm, giải thích hồ sơ đang mở, hoặc chuyển tiếp yêu cầu tới CSKH VPBank SME khi vượt phạm vi quyền hạn.",
          "I can guide you step-by-step through the app, explain your active case, or escalate out-of-scope requests to VPBank SME support.",
        )) + "</p>",
      );
    };

    const handleQuery = async (raw) => {
      const q = String(raw || "").trim();
      if (!q) return;
      input.value = "";
      appendUser(q);
      const historySnapshot = botHistory.slice(-6);
      pushBotTurn("user", q);

      const loadEl = makeLoadingNode("cc-bot-loading");
      body.appendChild(loadEl);
      scrollBottom();
      try {
        const res = await window.__ccLive.guideChat(q, historySnapshot, () => localSmartGuide(q));
        const showEsc = Boolean(res.escalate_cskh);
        const refCase = !showEsc ? detectReferencedCase(q) : null;
        const chartHtml = refCase ? buildCaseVisualHtml(refCase) : "";
        const navItems = Array.isArray(res.suggested_actions) ? res.suggested_actions : [];
        appendBot(renderSafeMarkdown(res.reply) + chartHtml, navItems, showEsc);
        pushBotTurn("assistant", res.reply);
      } finally {
        loadEl.remove();
      }
    };

    const toggleOpen = (force) => {
      const next = typeof force === "boolean" ? force : panel.hidden;
      panel.hidden = !next;
      fab.setAttribute("aria-expanded", String(next));
      if (next) {
        if (!body.children.length) welcome();
        seedQuickChips();
        setTimeout(() => input.focus(), 60);
      }
    };

    fab.addEventListener("click", () => toggleOpen());
    closeBtn.addEventListener("click", () => toggleOpen(false));
    expBtn.addEventListener("click", () => {
      const exp = panel.dataset.expanded === "1";
      if (exp) delete panel.dataset.expanded;
      else panel.dataset.expanded = "1";
    });

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      void handleQuery(input.value);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && !e.shiftKey) {
        if (!input.value.trim()) return;
        e.preventDefault();
        void handleQuery(input.value);
      }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !panel.hidden) {
        toggleOpen(false);
        fab.focus();
      }
    });
    document.addEventListener("click", (e) => {
      if (!panel.hidden && !root.contains(e.target)) {
        toggleOpen(false);
      }
    });
  };

  // =========================================================================
  // Lifecycle, Footer-Aware FAB Docking & Scroll Hysteresis
  // =========================================================================
  const syncBotDock = () => {
    const bot = document.getElementById("cc-support-bot");
    if (!bot) return;
    const baseBottom = window.innerWidth <= 480 ? 12 : 18;
    const footer = document.querySelector("footer.r55-footer") || document.querySelector("footer");
    if (!footer) {
      bot.style.setProperty("--cc-fab-bottom", baseBottom + "px");
      return;
    }
    const rect = footer.getBoundingClientRect();
    const visibleOverlap = window.innerHeight - rect.top;
    const target = visibleOverlap > 0 ? Math.max(baseBottom, Math.ceil(visibleOverlap + 14)) : baseBottom;
    bot.style.setProperty("--cc-fab-bottom", target + "px");
  };

  let syncTimer = 0;
  const scheduleSync = () => {
    clearTimeout(syncTimer);
    syncTimer = setTimeout(() => {
      enhanceTooltips();
      enhanceAssistantDialog();
      enhanceCallNoteEnter();
      syncBotDock();
      void syncLivePanels();
    }, 140);
  };

  const syncScrollFlag = () => {
    document.documentElement.dataset.ccScrolled = window.scrollY > 24 ? "1" : "0";
    syncBotDock();
  };

  window.addEventListener("scroll", syncScrollFlag, { passive: true });
  window.addEventListener("resize", syncBotDock, { passive: true });
  window.addEventListener("hashchange", scheduleSync);
  window.addEventListener("load", () => {
    syncScrollFlag();
    mountSupportBot();
    enhanceTooltips();
    enhanceAssistantDialog();
    enhanceCallNoteEnter();
    syncBotDock();
    void probe().then(() => scheduleSync());
  });
  if (document.readyState !== "loading") {
    syncScrollFlag();
    mountSupportBot();
    syncBotDock();
    scheduleSync();
  }

  new MutationObserver((mutations) => {
    for (const m of mutations) {
      const target = m.target;
      if (target && target.closest && (target.closest("#cc-support-bot") || target.closest(".cc-ai-rich") || target.closest("#cc-live-playbook-card") || target.closest("#cc-live-audit-card"))) {
        continue;
      }
      scheduleSync();
      break;
    }
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
</script>`;

const bodyCloseIdx = html.lastIndexOf("</body>");
if (bodyCloseIdx === -1) {
  throw new Error("Could not find closing </body> tag inside demo HTML.");
}
html = html.slice(0, bodyCloseIdx) + bridgeScript + html.slice(bodyCloseIdx);
}

// =========================================================================
// R96 Idempotent Layer: Seamless Fixed Header/Footer + Equalized 03→04 Gap
// (Injected right before </body> so it wins cascade over R95 styles)
// =========================================================================
html = html
  .replace(/<style id="cashcompass-r96-chrome-and-spacing">[\s\S]*?<\/style>/g, "")
  .replace(/<script id="cashcompass-r96-chrome-sync">[\s\S]*?<\/script>/g, "");

const r96ChromeLayer = `<style id="cashcompass-r96-chrome-and-spacing">
/* Seamless full-width fixed header + sticky-bottom footer + zero overscroll gap */
html, body {
  overscroll-behavior-y: none !important;
  min-height: 100dvh;
}
:root #root {
  min-height: 100dvh !important;
  display: flex !important;
  flex-direction: column !important;
  padding-top: var(--cc-hdr-h, 76px) !important;
  box-sizing: border-box !important;
}
:root #root > header,
:root #root > header.cpTop {
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  width: 100% !important;
  margin: 0 !important;
  z-index: 80 !important;
  box-sizing: border-box !important;
}
:root #root > header::before,
:root #root > header.cpTop::before {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: 100%;
  height: 96px;
  background: inherit;
  backdrop-filter: inherit;
  -webkit-backdrop-filter: inherit;
  pointer-events: none;
}
:root #root > footer.wrap.r55-footer,
:root #root:has(.cpTop) > footer.wrap.r55-footer,
:root #root > footer {
  margin-top: auto !important;
  margin-bottom: 0 !important;
  flex: 0 0 auto !important;
  position: relative !important;
  z-index: 2 !important;
}
/* Ensure anchor jumps land cleanly below fixed header */
#overview section[id] {
  scroll-margin-top: calc(var(--cc-hdr-h, 76px) + 8px);
}
/* Equalize Section 04 -> Section 03 visual gap to match Section 02 -> Section 03 */
#overview #trust.cpTrust {
  padding-top: clamp(20px, 2.2vw, 38px) !important;
}
/* Image 1: Continuous smooth module rail connectors (no broken opacity:0 gaps or height jump) */
#overview .cc-stage-showcase .ss-modules li:not(:last-child) > .r69-module-link {
  height: 2px !important;
  border-radius: 99px !important;
  opacity: 1 !important;
  background: color-mix(in srgb, var(--ss-accent) 20%, transparent) !important;
}
#overview .cc-stage-showcase .ss-modules li[data-link="true"] > .r69-module-link {
  height: 2px !important;
  opacity: 1 !important;
  background: var(--ss-accent) !important;
}
@media (max-width: 680px) {
  #overview .cc-stage-showcase .ss-modules li:not(:last-child) > .r69-module-link,
  #overview .cc-stage-showcase .ss-modules li[data-link="true"] > .r69-module-link {
    width: 2px !important;
    height: 13px !important;
  }
}
/* Image 4: Prevent numeric width jitter while Domestic factoring KPIs count up */
#overview .cc-stage-showcase .r90-visual .ss-advice-metrics strong {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
/* Image 5: Fade each review step smoothly as the vertical progress bar reaches it */
#overview #process .cc-stage-showcase .r90-visual .ss-review li:nth-child(1) > :is(.ss-icon, div) {
  opacity: var(--r90-s1-fade, 1);
  transform: translateY(calc((1 - var(--r90-s1-fade, 1)) * 8px));
}
#overview #process .cc-stage-showcase .r90-visual .ss-review li:nth-child(2) > :is(.ss-icon, div) {
  opacity: var(--r90-s2-fade, 1);
  transform: translateY(calc((1 - var(--r90-s2-fade, 1)) * 8px));
}
#overview #process .cc-stage-showcase .r90-visual .ss-review li:nth-child(3) > :is(.ss-icon, div) {
  opacity: var(--r90-s3-fade, 1);
  transform: translateY(calc((1 - var(--r90-s3-fade, 1)) * 8px));
}
#overview #process .cc-stage-showcase .r90-visual .ss-review li:nth-child(1)::before {
  opacity: var(--r90-s1-fade, 1);
}
#overview #process .cc-stage-showcase .r90-visual .ss-review li:nth-child(2)::before {
  opacity: var(--r90-s2-fade, 1);
}
@media (prefers-reduced-motion: reduce) {
  #overview #process .cc-stage-showcase .r90-visual .ss-review li > :is(.ss-icon, div),
  #overview #process .cc-stage-showcase .r90-visual .ss-review li::before {
    opacity: 1 !important;
    transform: none !important;
  }
}
</style>
<script id="cashcompass-r96-chrome-sync">
(() => {
  let observedHdr = null;
  const ro = typeof ResizeObserver === "function" ? new ResizeObserver(() => sync()) : null;
  const sync = () => {
    const hdr = document.querySelector("#root > header");
    if (hdr && hdr !== observedHdr) {
      if (observedHdr && ro) ro.unobserve(observedHdr);
      observedHdr = hdr;
      if (ro) ro.observe(hdr);
    }
    if (hdr) {
      const h = Math.ceil(hdr.getBoundingClientRect().height);
      if (h > 0) {
        document.documentElement.style.setProperty("--cc-hdr-h", h + "px");
      }
    }
  };
  let timer = 0;
  const schedule = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      sync();
      window.dispatchEvent(new Event("resize"));
    }, 60);
  };
  window.addEventListener("load", schedule);
  window.addEventListener("hashchange", schedule);
  window.addEventListener("resize", sync, { passive: true });
  new MutationObserver(() => sync()).observe(document.documentElement, { childList: true, subtree: true });
  if (document.readyState !== "loading") schedule();
})();
</script>`;

// =========================================================================
// R97 Showcase Motion Patch (runs on BOTH raw & pre-patched R95+ HTML)
// =========================================================================
const replaceExactHtml = (label, from, to) => {
  const fromNorm = from.replace(/\r\n/g, "\n");
  const count = html.split(fromNorm).length - 1;
  if (count !== 1) {
    throw new Error(`[inject_live_r_app] R97 patch "${label}" expected 1 match, found ${count}`);
  }
  html = html.replace(fromNorm, to.replace(/\r\n/g, "\n"));
};

// Image 1: Animate connector color only (no opacity/height jump)
replaceExactHtml(
  "R97 railParts connector fix",
  "[li.querySelector('.r69-module-link'),['backgroundColor','opacity','height']]",
  "[li.querySelector('.r69-module-link'),['backgroundColor']]",
);
// Images 1–4: Enable Stage 2 count-up, make R90Number count-ups near-instant (~110ms), keep chart/bar reveals smooth.
// Image 5: Speed up Stage 3 Advisory review process animation by 35% (2600ms / 1.35 ≈ 1926ms).
replaceExactHtml(
  "R97 enable Stage 2 KPI animation",
  "if(stage===2)return;",
  "/* stage 2 enabled */",
);
replaceExactHtml(
  "R97 slow showcase durations",
  "const start=performance.now()+100,duration=stage===3?1600:1000;",
  "const start=performance.now()+(stage===3?100:0),duration=stage===3?1926:2000;",
);
replaceExactHtml(
  "R104 near-instant number count-ups",
  'function R90Number({value,format,prefix=""}){const progress=L.useContext(R90Progress);return prefix+format(value*progress)}',
  'function R90Number({value,format,prefix=""}){const progress=L.useContext(R90Progress),fast=progress<=0?0:Math.min(1,progress*18);return prefix+format(value*fast)}',
);
replaceExactHtml(
  "R97 sequential Stage 3 step fade variables",
  'style:{"--r90-p":progress,"--r90-clip":(1-progress)*100+"%","--r90-step1":Math.min(1,progress*2),"--r90-step2":Math.max(0,progress*2-1),"--r90-probe":Math.min(1,Math.max(0,(progress-.12)*8))}',
  'style:{"--r90-p":progress,"--r90-clip":(1-progress)*100+"%","--r90-probe":Math.min(1,Math.max(0,(progress-.12)*8)),"--r90-s1-fade":Math.min(1,Math.max(0,progress/.18)),"--r90-step1":Math.min(1,Math.max(0,(progress-.16)/.34)),"--r90-s2-fade":Math.min(1,Math.max(0,(progress-.46)/.18)),"--r90-step2":Math.min(1,Math.max(0,(progress-.60)/.28)),"--r90-s3-fade":Math.min(1,Math.max(0,(progress-.84)/.16))}',
);
// Image 4: Animate Domestic factoring numbers via R90Number
replaceExactHtml(
  "R97 Stage 2 funding need count-up",
  't.jsxs("strong",{children:[c(Ts),l(" đồng"," VND")]})',
  't.jsxs("strong",{children:[t.jsx(R90Number,{value:Ts,format:c}),l(" đồng"," VND")]})',
);
replaceExactHtml(
  "R97 Stage 2 estimated cost count-up",
  't.jsxs("strong",{children:[o(Lp),l(" đồng"," VND")]})',
  't.jsxs("strong",{children:[t.jsx(R90Number,{value:Lp,format:o}),l(" đồng"," VND")]})',
);

// R98: Boost light-mode background grid wave color and add dynamic thicker tile borders
replaceExactHtml(
  "R98 richer light-mode grid wave with thicker tile borders",
  `ctx.clearRect(0,0,w,h);ctx.fillStyle='#2aaf63';
   for(const {position,tiles} of diagonals){
     const t=(position-center)/span+.5;
     if(t<=0||t>=1)continue;
     // A broad main crest and a soft trailing crest illuminate whole grid cells.
     const main=ramp(.30,.58,t)*(1-ramp(.58,1,t));
     const tail=ramp(0,.15,t)*(1-ramp(.15,.35,t));
     const alpha=.255*main+.105*tail;
     if(alpha<.008)continue;
     ctx.globalAlpha=alpha;ctx.beginPath();
     for(const [x,y] of tiles)ctx.rect(x,y,47,47);
     ctx.fill();
   }`,
  `ctx.clearRect(0,0,w,h);ctx.fillStyle='#178044';ctx.strokeStyle='#ffffff';
   for(const {position,tiles} of diagonals){
     const t=(position-center)/span+.5;
     if(t<=0||t>=1)continue;
     // A broad main crest and a soft trailing crest illuminate whole grid cells.
     const main=ramp(.30,.58,t)*(1-ramp(.58,1,t));
     const tail=ramp(0,.15,t)*(1-ramp(.15,.35,t));
     const fillA=.39*main+.17*tail;
     if(fillA<.008)continue;
     ctx.beginPath();
     for(const [x,y] of tiles)ctx.rect(x,y,47,47);
     ctx.globalAlpha=fillA;ctx.fill();
     ctx.lineWidth=1.33;
     ctx.globalAlpha=.6*Math.min(1,main+.45*tail);ctx.stroke();
   }`,
);

// =========================================================================
// R99 Codex-Reviewed Layer: EN/VI Sync, Continuous Tour Play, Layout Balance,
// Non-Overlapping FAB Clearance, Redesigned Owner Phone + SME-Safe AI Sheet
// (Runs unconditionally on BOTH raw & pre-patched R95+ HTML)
// =========================================================================
const r99StringReplacements = [
  ['outcomeLabel:l("Tài trợ · Có đối chứng","FINANCE · Benchmarked")', 'outcomeLabel:l("Tài trợ · Có đối chứng","Financing · Benchmarked")'],
  ['outcomeLabel:l("Tài trợ · Bao thanh toán","FINANCE · Factoring")', 'outcomeLabel:l("Tài trợ · Bao thanh toán","Financing · Factoring")'],
  ['headlineEn:"SF-03 · R-19 structural block active, reconcile overdue AR before reassessing"', 'headlineEn:"Review note · Structural loss alert active (do not borrow), reconcile overdue AR before reassessing"'],
  ['headlineEn:"SF-03 · ', 'headlineEn:"Review note · '],
  ['(Gate R-19b)', '(Repayment verification required)'],
  ['missingHintEn:"Hard-locked by R-19b due to VND 320,744,564 repayment gap and missing paperwork."', 'missingHintEn:"Submission held pending verification of the VND 320,744,564 repayment gap and required documents."'],
  ['detailEn:"R-19 not triggered; pre-submit gate R-19b active"', 'detailEn:"No structural loss; repayment verification required before submission"'],
  ['"D-13 · Cold-Start ML Mode (no CIC/FS, no PD claim)"', '"Cash-flow health estimate · Reference only"'],
  [
    '"Cashflow Health Score (0–100) and Anomaly use D-13 Cold-Start Mode (BRD §9.3C): no CIC/FS inputs, no AUC/hit-rate or PD claims, and never override B(k) or Appendix A."',
    '"Cashflow Health Score (0–100) and variance alerts are reference estimates from 12-month statements only; they never alter the baseline forecast or eligibility criteria."',
  ],
  ['labelEn:"Statement Quality (DQ06)"', 'labelEn:"Statement Quality"'],
  ['Provided as a What-If preset only, never overwrites baseline B(k).', 'Provided as a reference scenario only; never alters the baseline forecast.'],
  ['Used as stress preset only, never overrides B(k) or R-19.', 'Used as a stress scenario only; never alters the baseline forecast or borrower safeguards.'],
  ['baseline B(k) stays unchanged.', 'the baseline forecast stays unchanged.'],
  ['Available as a What-If preset without altering baseline B(k).', 'Available as a reference scenario without altering the baseline forecast.'],
  ['never automatically overwrite baseline B(k).', 'never automatically alter the baseline forecast.'],
  ['titleEn:"No structural loss (R-19)"', 'titleEn:"No structural loss"'],
  ['titleEn:"Evidence & repayment (R-19b)"', 'titleEn:"Evidence & repayment check"'],
  ['detailEn:"N/A due to R-19 block"', 'detailEn:"N/A due to structural loss safeguard"'],
  ['detailEn:"Gross margin 15.24% < OpEx 25.14%, HARD BLOCK"', 'detailEn:"Gross margin 15.24% < OpEx 25.14% · Do not borrow"'],
  ['04 Dec → HARD BLOCK 409', '04 Dec → Blocked by SLA deadline'],
  ['Structural operating losses (R-19)', 'Structural operating losses'],
  ['for non-credit advisory (R-19).', 'for non-credit advisory.'],
  ['HTTP 409 · HARD SLA LOCK (AC-08-03): ', 'Disbursement SLA deadline lock: '],
  ['SLA PASS (AC-08-03): ', 'SLA deadline met: '],
  ['R-19b & AC-08-03 SLA lock enforce safe release.', 'repayment and SLA deadline checks enforce safe release.'],
  ['Advice releases only with valid S7 consent, SLA AC-08-03 pass, and demo audit log.', 'Advice releases only with active consent, SLA deadline verification, and an audit log.'],
  ['Apply 10 Appendix A rules, 7 outcomes, R-19 structural-loss block, and non-credit levers.', 'Apply 10 eligibility criteria, select the best-fit option, block borrowing on structural loss, and weigh non-credit actions.'],
  ['check 10 Appendix A rules', 'check 10 eligibility criteria'],
  ['extract isolated What-If scenarios.', 'extract isolated scenarios.'],
  ['"What-If & policy evaluation"', '"Scenario modeling & policy check"'],
  ['What-If contrasts one invoice', 'Scenario testing contrasts one invoice'],
  ['"Call-Note Scenario Assistant"', '"Call-Note Scenario Extractor"'],
  ['"Ordered by the rules engine. Bars show funding coverage."', '"Ordered by eligibility rules. Bars show funding coverage."'],
  ['"Rules Engine pick"', '"Eligibility rule pick"'],
  ['"Kept the Rules Engine pick."', '"Kept the recommended option."'],
  ['Await Rules Engine confirmation.', 'Pending rule confirmation.'],
  ['prior to BF-09', 'before review submission'],
  ['includes VPBank Alternative P-VPB-REV', 'includes VPBank benchmark alternative'],
];

let r99Replaced = 0;
for (const [from, to] of r99StringReplacements) {
  if (html.includes(from)) {
    html = html.split(from).join(to);
    r99Replaced++;
  }
}
console.log(`[inject_live_r_app] R99 EN sync applied ${r99Replaced}/${r99StringReplacements.length} replacements`);

// Compare page VI-in-EN fix
replaceExactHtml(
  "R99 Compare 10 standard criteria i18n",
  'children:"10 tiêu chí chuẩn"',
  'children:c("10 tiêu chí chuẩn","10 standard criteria")',
);

// Suppress VI-only live playbook card in EN mode
replaceExactHtml(
  "R99 renderPlaybookCard EN guard",
  "const renderPlaybookCard = (smeId, pb) => {",
  'const renderPlaybookCard = (smeId, pb) => {\n    if (isEn()) { document.getElementById("cc-live-playbook-card")?.remove(); return; }',
);

// Continuous Guided Tour Play button (1 -> 2 -> 3 -> 4 auto-consent -> 5 -> 6, Replay from 6)
replaceExactHtml(
  "R99 keep playing on step 4 for auto-consent",
  "S===4&&!o&&D(!1),S>=5&&!o&&D(!1)",
  "S>=5&&!o&&D(!1)",
);
replaceExactHtml(
  "R99 autoRef guard for auto-consent",
  ',R=()=>D(!1);L.useEffect(()=>{S>=5&&!o&&D(!1)},[S,o]),L.useEffect(()=>{',
  ',autoRef=L.useRef(!1),R=()=>{autoRef.current||D(!1)};L.useEffect(()=>{S>=5&&!o&&D(!1)},[S,o]),L.useEffect(()=>{',
);
replaceExactHtml(
  "R99 continuous Play timer",
  "if(S===4||S===6||C.durationMs===null){D(!1);return}if(S===5&&!o){D(!1);return}const W=window.setTimeout(()=>{const ee=S+1;if(ee===4&&!o){D(!1),x(4);return}ee===6&&D(!1),x(ee)},C.durationMs)",
  'if(S===6||(S>=5&&!o)){D(!1);return}if(S===4&&!o){let cancelled=!1,timer=0,tries=0;const run=()=>{if(cancelled)return;const btn=[...document.querySelectorAll(".ct-device .owner button")].find(b=>/Đồng ý sử dụng dữ liệu|Grant consent/i.test(b.textContent||""));if(btn){btn.scrollIntoView({block:"center",behavior:"smooth"});autoRef.current=!0;try{btn.click()}finally{autoRef.current=!1}return}if(tries++<12)timer=window.setTimeout(run,180)};timer=window.setTimeout(run,700);return()=>{cancelled=!0,window.clearTimeout(timer)}}const W=window.setTimeout(()=>{const ee=S+1;ee===6&&D(!1),x(ee)},C.durationMs??4500)',
);
replaceExactHtml(
  "R99 step 4 gate note while auto-playing",
  'S===4&&!o&&t.jsx("p",{className:"ct-gate-note",role:"status",children:h("Đã tạm dừng tại bước cấp quyền. Tự bật cả hai quyền bên trong mục Hồ sơ rồi bấm Tiếp.","Paused at the consent gate. Enable both permissions in Files, then select Next.")})',
  'S===4&&!o&&t.jsx("p",{className:"ct-gate-note",role:"status",children:E?h("Đang tự động bấm cấp quyền trên điện thoại và tiếp tục…","Auto-granting consent on the phone and continuing…"):h("Đã tạm dừng tại bước cấp quyền. Tự bật cả hai quyền bên trong mục Hồ sơ rồi bấm Tiếp.","Paused at the consent gate. Enable both permissions in Files, then select Next.")})',
);
replaceExactHtml(
  "R99 continuous Play button Replay on Step 6",
  "disabled:S===4&&!o||S===6,onClick:()=>D(W=>!W)",
  "disabled:!1,onClick:()=>{if(S>=6){x(1),D(!0);return}D(W=>!W)}",
);
replaceExactHtml(
  "R99 Replay label on Step 6",
  'E?h("Tạm dừng","Pause"):h("Phát","Play")',
  'E?h("Tạm dừng","Pause"):S>=6?h("Phát lại","Replay"):h("Phát","Play")',
);
replaceExactHtml(
  "R105 Next becomes Try another case on Step 6",
  't.jsxs("button",{type:"button",className:"ct-fill",disabled:S>=6||S===4&&!o,onClick:()=>{R(),x(S+1)},children:[h("Tiếp","Next"),t.jsx(kn,{"aria-hidden":"true"})]})',
  't.jsxs("button",{type:"button",className:"ct-fill",disabled:S===4&&!o,onClick:()=>{R();if(S>=6){window.location.hash="#/demo";return}x(S+1)},children:[S>=6?h("Thử tình huống khác","Try another case"):h("Tiếp","Next"),t.jsx(kn,{"aria-hidden":"true"})]})',
);

// Strip any prior R99 tags before injecting (idempotent)
html = html
  .replace(/<style id="cashcompass-r99-ux-and-phone">[\s\S]*?<\/style>/g, "")
  .replace(/<script id="cashcompass-r99-i18n-and-phone-ai">[\s\S]*?<\/script>/g, "");

const r99Layer = `<style id="cashcompass-r99-ux-and-phone">
/* --- R99 Layout Balance, Zero Card Overflow & Non-Overlapping FAB Clearance --- */
:root #root > main:not(.owner.cc-mobile) {
  padding-bottom: 84px !important;
  box-sizing: border-box;
}
:root #cc-support-bot {
  right: 22px !important;
}
@media (max-width: 480px) {
  :root #cc-support-bot {
    right: 12px !important;
  }
}
:root #root .forecast-page .card,
:root #root .r36-rule-grid > *,
:root #root .rm-glass,
:root #root main.cc-try .card,
:root #root main.rm-case .card {
  min-width: 0 !important;
  overflow-wrap: anywhere;
  box-sizing: border-box !important;
}
:root #root .forecast-page .r32-health-grid {
  display: grid !important;
  grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)) !important;
  gap: 12px !important;
  align-items: stretch !important;
}
:root #root .forecast-page .r32-health-grid > * {
  height: 100% !important;
  min-width: 0 !important;
}
:root #root main.ct-stage .ct-layout {
  align-items: center !important;
  gap: clamp(22px, 3vw, 44px) !important;
}
:root #root main.ct-stage .ct-panel {
  border-radius: 22px !important;
  padding: clamp(20px, 2.5vw, 30px) !important;
  box-shadow: 0 18px 42px -24px rgba(15, 64, 38, .28) !important;
}
:root #root main.cc-try .try-grid {
  align-items: stretch !important;
}

/* --- R99 Redesigned Owner Phone Interior (.owner.cc-mobile) --- */
:root #root .owner.cc-mobile {
  position: relative !important;
  overflow: hidden !important;
  background: linear-gradient(180deg, #f3faf5 0%, #ffffff 34%, #f6fbf7 100%) !important;
}
:root[data-theme=dark] #root .owner.cc-mobile {
  background: linear-gradient(180deg, #0d2419 0%, #102a1d 55%, #0c1f16 100%) !important;
}
:root #root .owner.cc-mobile .cc-content {
  padding: 14px 14px 20px !important;
  gap: 12px !important;
  scrollbar-width: thin;
}
:root #root .owner.cc-mobile .cc-mobile-top {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  gap: 8px !important;
  padding: 4px 2px 6px !important;
}
:root #root .owner.cc-mobile .cc-mobile-badges {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  flex-wrap: nowrap !important;
}
:root #root .owner.cc-mobile .cc-balance {
  border-radius: 20px !important;
  padding: 18px 18px 16px !important;
  background: radial-gradient(circle at 88% 12%, rgba(92, 224, 134, .28), transparent 55%), linear-gradient(145deg, #17603a 0%, #0f4629 100%) !important;
  color: #fff !important;
  border: 1px solid rgba(255, 255, 255, .14) !important;
  box-shadow: 0 14px 28px -16px rgba(13, 64, 38, .55) !important;
}
:root #root .owner.cc-mobile .cc-balance > strong {
  font-size: clamp(24px, 5vw, 30px) !important;
  letter-spacing: -0.025em !important;
  margin-block: 6px 4px !important;
}
:root #root .owner.cc-mobile .cc-cash {
  border-radius: 18px !important;
  padding: 14px !important;
  border: 1px solid rgba(23, 96, 58, .14) !important;
  box-shadow: 0 10px 24px -18px rgba(15, 64, 38, .35) !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .cc-cash {
  border-color: rgba(120, 209, 142, .22) !important;
}
:root #root .owner.cc-mobile > nav {
  backdrop-filter: blur(14px) saturate(1.2) !important;
  -webkit-backdrop-filter: blur(14px) saturate(1.2) !important;
  border-top: 1px solid rgba(23, 96, 58, .14) !important;
  padding: 6px 8px 8px !important;
}
:root #root .owner.cc-mobile > nav button[aria-current="page"],
:root #root .owner.cc-mobile > nav button[aria-pressed="true"] {
  border-radius: 12px !important;
}

/* --- R99 In-Phone SME-Safe AI Assistant (NEVER uses .ask-ai) --- */
.cc-owner-ai-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 30px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid rgba(23, 96, 58, .28);
  background: linear-gradient(135deg, #17603a, #24804a);
  color: #fff;
  font-size: 11.5px;
  font-weight: 720;
  cursor: pointer;
  white-space: nowrap;
  box-shadow: 0 4px 12px -6px rgba(16, 74, 44, .55);
  transition: transform .16s ease, filter .16s ease;
}
.cc-owner-ai-btn:hover {
  transform: translateY(-1px);
  filter: brightness(1.06);
}
.cc-owner-ai-btn svg {
  width: 13px;
  height: 13px;
  flex: none;
}
.cc-owner-ai-sheet {
  position: absolute;
  inset: 0;
  z-index: 90;
  display: flex;
  flex-direction: column;
  background: rgba(248, 253, 249, .98);
  color: #12291c;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-radius: inherit;
  animation: cc-owner-ai-in .22s cubic-bezier(.16, .84, .3, 1) both;
}
:root #root .owner.cc-mobile:not(.cc-embedded) .cc-owner-ai-sheet {
  position: fixed;
  top: var(--cc-hdr-h, 76px);
  bottom: 0;
  left: 50%;
  right: auto;
  transform: translateX(-50%);
  width: min(100vw, 490px);
  height: calc(100dvh - var(--cc-hdr-h, 76px));
  border-radius: 0;
  border-inline: 1px solid rgba(23, 96, 58, .16);
  box-shadow: 0 20px 52px -18px rgba(13, 64, 38, .4);
}
:root[data-theme=dark] .cc-owner-ai-sheet {
  background: rgba(13, 34, 23, .98);
  color: #eefaf1;
}
.cc-owner-ai-sheet[hidden] {
  display: none !important;
}
@keyframes cc-owner-ai-in {
  from { opacity: 0; translate: 0 18px; }
  to { opacity: 1; translate: 0 0; }
}
.cc-owner-ai-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 12px 14px;
  background: linear-gradient(135deg, #17603a, #217a49);
  color: #fff;
  flex: none;
}
.cc-owner-ai-head b {
  display: block;
  font-size: 13.5px;
  line-height: 1.25;
}
.cc-owner-ai-head small {
  display: block;
  font-size: 10.5px;
  color: rgba(235, 255, 240, .92) !important;
  opacity: 1 !important;
  margin-top: 2px;
}
.cc-owner-ai-close {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, .32);
  background: rgba(255, 255, 255, .14);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 13px;
  padding: 0;
}
.cc-owner-ai-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.cc-owner-ai-msg {
  max-width: 92%;
  padding: 9px 11px;
  border-radius: 13px;
  font-size: 12.5px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}
.cc-owner-ai-msg.bot {
  align-self: flex-start;
  background: #fff;
  border: 1px solid rgba(23, 96, 58, .18);
  color: #12291c;
  border-bottom-left-radius: 4px;
}
:root[data-theme=dark] .cc-owner-ai-msg.bot {
  background: #143323;
  border-color: rgba(120, 209, 142, .25);
  color: #eefaf1;
}
.cc-owner-ai-msg.user {
  align-self: flex-end;
  background: linear-gradient(135deg, #17603a, #24804a);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.cc-owner-ai-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  padding: 7px 12px 4px;
  border-top: 1px solid rgba(23, 96, 58, .12);
  flex: none;
}
.cc-owner-ai-chip {
  font-size: 11px;
  font-weight: 650;
  padding: 4px 9px;
  border-radius: 999px;
  border: 1px solid rgba(23, 96, 58, .22);
  background: #fff;
  color: #17603a;
  cursor: pointer;
}
:root[data-theme=dark] .cc-owner-ai-chip {
  background: #143323;
  border-color: rgba(120, 209, 142, .28);
  color: #b7f2c9;
}
.cc-owner-ai-form {
  display: flex;
  gap: 6px;
  padding: 8px 12px 12px;
  border-top: 1px solid rgba(23, 96, 58, .12);
  flex: none;
}
.cc-owner-ai-form input {
  flex: 1 1 auto;
  min-width: 0;
  padding: 7px 10px;
  border-radius: 10px;
  border: 1px solid rgba(23, 96, 58, .24);
  background: #fff;
  color: #12291c;
  font: inherit;
  font-size: 12.5px;
}
:root[data-theme=dark] .cc-owner-ai-form input {
  background: #143323;
  border-color: rgba(120, 209, 142, .28);
  color: #eefaf1;
}
.cc-owner-ai-form button {
  flex: none;
  padding: 0 12px;
  border-radius: 10px;
  border: 0;
  background: linear-gradient(135deg, #17603a, #24804a);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
</style>
<script id="cashcompass-r99-i18n-and-phone-ai">
(() => {
  const isEn = () => document.documentElement.lang === "en";
  const tr = (vi, en) => (isEn() ? en : vi);
  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const maskPii = (text) =>
    String(text || "")
      .replace(/(?:\\+84|0)[\\s.-]?\\d{2,3}[\\s.-]?\\d{3}[\\s.-]?\\d{3,4}\\b/g, tr("[ĐÃ CHE SĐT]", "[PHONE MASKED]"))
      .replace(/\\b\\d{12}\\b/g, tr("[ĐÃ CHE CCCD]", "[ID MASKED]"))
      .replace(/\\b\\d{10}(?:-\\d{3})?\\b/g, tr("[ĐÃ CHE MST]", "[TAX ID MASKED]"));

  const getCaseIdFromRoute = () => {
    const m = /(SME\\d{4})/i.exec(location.hash || "");
    return m ? m[1].toUpperCase() : "SME1091";
  };

  // --- 1. Live VI <-> EN sync for #cc-support-bot ---
  const syncSupportBotI18n = () => {
    const panel = document.getElementById("cc-bot-panel");
    const fab = document.getElementById("cc-bot-fab");
    if (!panel || !fab) return;
    const en = isEn();
    panel.setAttribute("aria-label", en ? "CashCompass AI Support Assistant" : "Trợ lý hỗ trợ CashCompass");
    const titleB = panel.querySelector(".cc-bot-title b");
    const titleSmall = panel.querySelector(".cc-bot-title small");
    if (titleB) titleB.textContent = en ? "AI Support Assistant" : "Trợ lý Hỗ trợ & CSKH";
    if (titleSmall) titleSmall.textContent = en ? "App guide · VPBank SME support" : "Hướng dẫn thao tác · Kết nối VPBank SME";
    const expBtn = document.getElementById("cc-bot-expand");
    if (expBtn) {
      expBtn.setAttribute("aria-label", en ? "Expand" : "Phóng to");
      expBtn.title = en ? "Expand / Restore" : "Phóng to / Thu nhỏ";
    }
    const clsBtn = document.getElementById("cc-bot-close");
    if (clsBtn) {
      clsBtn.setAttribute("aria-label", en ? "Close" : "Đóng");
      clsBtn.title = en ? "Close" : "Đóng";
    }
    const input = document.getElementById("cc-bot-input");
    if (input) input.placeholder = en ? "Ask how to use or type support…" : "Hỏi cách dùng hoặc gõ CSKH…";
    const submitBtn = panel.querySelector('#cc-bot-form button[type="submit"]');
    if (submitBtn) submitBtn.textContent = en ? "Send" : "Gửi";
    const fabSpan = fab.querySelector("span");
    if (fabSpan) fabSpan.textContent = en ? "AI Assist" : "Hỗ trợ AI";
    fab.title = en ? "Open AI guide & VPBank SME support" : "Mở Trợ lý hỗ trợ thao tác & liên hệ CSKH";

    // Update welcome bubble if conversation has not started yet
    const body = document.getElementById("cc-bot-body");
    if (body && body.children.length === 1 && !body.querySelector(".cc-bot-msg.user")) {
      body.firstElementChild.innerHTML =
        "<p><strong>" + esc(tr("Xin chào! Tôi là Trợ lý Hỗ trợ CashCompass.", "Hello! I am the CashCompass Support Assistant.")) + "</strong></p>" +
        "<p>" + esc(tr(
          "Tôi có thể hướng dẫn bạn thao tác từng bước trên phần mềm, giải thích hồ sơ đang mở, hoặc chuyển tiếp yêu cầu tới CSKH VPBank SME khi vượt phạm vi quyền hạn.",
          "I can guide you step-by-step through the app, explain your active case, or escalate out-of-scope requests to VPBank SME support.",
        )) + "</p>";
    }

    // Refresh quick chips in active language
    const quick = document.getElementById("cc-bot-quick");
    if (quick && quick.children.length === 4) {
      const labels = en
        ? ["Forecast guide", "Scenario guide", "4-eye review", "Contact support"]
        : ["Cách xem dự báo", "Thử mô phỏng", "Quy trình duyệt 4 mắt", "Liên hệ CSKH"];
      [...quick.querySelectorAll("button")].forEach((btn, idx) => {
        if (labels[idx]) btn.textContent = labels[idx];
      });
    }

    // Remove VI-only live playbook card when switched to EN
    if (en) {
      document.getElementById("cc-live-playbook-card")?.remove();
    }
  };

  // --- 2. SME-Safe In-Phone AI Assistant (NEVER uses .ask-ai, enforces role="sme") ---
  const safeSmeReply = (smeId, q) => {
    const ql = String(q || "").toLowerCase();
    if (/cskh|hotline|liên hệ|support|contact|duyệt ngay|approve loan/i.test(ql)) {
      return tr(
        "CashCompass chỉ hỗ trợ giải thích dòng tiền và chuẩn bị thông tin, không tự duyệt vay. Bạn có thể liên hệ CSKH VPBank SME: 1900 234 568.",
        "CashCompass explains cash flow and prepares options — it never approves loans directly. Contact VPBank SME support: 1900 234 568.",
      );
    }
    const map = {
      SME1338: tr(
        "Hồ sơ SME1338 cần 368 triệu VND (thiếu 337,999 triệu ở tuần 1, hạn 05/12/2026). Bạn nên xem thử kịch bản gia hạn hóa đơn thêm 15 ngày và kiểm tra đủ quyền đồng ý dữ liệu trong mục Hồ sơ.",
        "SME1338 shows a VND 368m need (peak −VND 337.999m in week 1, due 05 Dec 2026). Try a 15-day supplier extension in What-if and review your permissions in Files.",
      ),
      SME0007: tr(
        "Hồ sơ SME0007 đang có biên lợi nhuận gộp (15,24%) thấp hơn chi phí vận hành (25,14%). Khuyến nghị ưu tiên thu hồi công nợ quá hạn và tối ưu chi phí trước khi xem xét vay mới.",
        "SME0007 has gross margin (15.24%) below operating costs (25.14%). Prioritize collecting overdue receivables and reducing costs before considering new debt.",
      ),
      SME0009: tr(
        "Hồ sơ SME0009 cần 5,306 tỷ VND cho nhập hàng mùa vụ (đáy tuần 4, hồi phục tuần 21). Bạn có thể thử kịch bản trong mục Giả định hoặc kiểm tra quyền dữ liệu tại mục Hồ sơ.",
        "SME0009 shows a VND 5.306bn seasonal inventory need (trough week 4, recovery week 21). Explore scenarios in What-if or manage permissions in Files.",
      ),
      SME1091: tr(
        "Hồ sơ SME1091 cần 4,035 tỷ VND (đáy tuần 4, hồi phục tuần 11). Hãy thử so sánh 1 hóa đơn trả trễ 14 ngày (giữ nguyên 4,035 tỷ) với toàn bộ khoản thu trễ 14 ngày (tăng lên 8,001 tỷ) trong mục Giả định.",
        "SME1091 shows a VND 4.035bn need (trough week 4, recovery week 11). Compare 1 late invoice (+14d: VND 4.035bn) vs all receipts late (+14d: VND 8.001bn) in What-if.",
      ),
    };
    if (/giả định|kịch bản|what.?if|trễ|delay|scenario/i.test(ql)) {
      return tr(
        "Mở tab Giả định (What-if) ngay thanh dưới điện thoại để thử dời ngày thu hoặc bổ sung vốn chủ và xem đường số dư 26 tuần thay đổi ngay lập tức.",
        "Open the What-if tab at the bottom of the phone to delay receipts or add owner funds and preview the 26-week balance immediately.",
      );
    }
    if (/quyền|đồng ý|consent|rút|files|hồ sơ/i.test(ql)) {
      return tr(
        "Vào tab Hồ sơ để tự bật hoặc tắt tách bạch 2 quyền: Dữ liệu dòng tiền và Tra cứu CIC. Rút quyền sẽ khóa ngay tư vấn.",
        "Open the Files tab to independently toggle Cash-flow data and CIC inquiry permissions. Withdrawing consent locks advice immediately.",
      );
    }
    return map[smeId] || map.SME1091;
  };

  const renderPhoneAiText = (phone) => {
    const btn = phone.querySelector(".cc-owner-ai-btn span");
    if (btn) btn.textContent = tr("Trợ lý AI", "AI Help");
    const sheet = phone.querySelector(".cc-owner-ai-sheet");
    if (!sheet) return;
    const headB = sheet.querySelector(".cc-owner-ai-head b");
    const headSmall = sheet.querySelector(".cc-owner-ai-head small");
    const closeBtn = sheet.querySelector(".cc-owner-ai-close");
    const input = sheet.querySelector("input");
    const submitBtn = sheet.querySelector('button[type="submit"]');
    if (headB) headB.textContent = tr("Trợ lý SME CashCompass", "CashCompass SME Assistant");
    if (headSmall) headSmall.textContent = tr("Chỉ dành cho chủ DN · Bảo mật thông tin", "Owner-safe · PII protected");
    if (closeBtn) closeBtn.setAttribute("aria-label", tr("Đóng trợ lý", "Close assistant"));
    if (input) input.placeholder = tr("Hỏi về dòng tiền của bạn…", "Ask about your cash flow…");
    if (submitBtn) submitBtn.textContent = tr("Gửi", "Send");
    const chipsBox = sheet.querySelector(".cc-owner-ai-chips");
    if (chipsBox) {
      const chipLabels = isEn()
        ? ["Explain shortfall", "What-if tip", "Data consent", "Contact support"]
        : ["Giải thích thiếu hụt", "Gợi ý kịch bản", "Quyền dữ liệu", "Liên hệ CSKH"];
      [...chipsBox.querySelectorAll("button")].forEach((b, i) => {
        if (chipLabels[i]) b.textContent = chipLabels[i];
      });
    }
  };

  const mountPhoneAi = () => {
    document.querySelectorAll(".owner.cc-mobile").forEach((phone) => {
      if (phone.dataset.ccOwnerAiMounted === "1") {
        renderPhoneAiText(phone);
        return;
      }
      const badges = phone.querySelector(".cc-mobile-badges");
      if (!badges) return;
      phone.dataset.ccOwnerAiMounted = "1";

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cc-owner-ai-btn";
      btn.setAttribute("aria-expanded", "false");
      btn.innerHTML =
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/></svg>' +
        "<span>" + esc(tr("Trợ lý AI", "AI Help")) + "</span>";
      badges.prepend(btn);

      const sheet = document.createElement("div");
      sheet.className = "cc-owner-ai-sheet";
      sheet.setAttribute("role", "dialog");
      sheet.hidden = true;
      sheet.innerHTML =
        '<div class="cc-owner-ai-head">' +
          '<div><b></b><small></small></div>' +
          '<button type="button" class="cc-owner-ai-close">✕</button>' +
        "</div>" +
        '<div class="cc-owner-ai-body"></div>' +
        '<div class="cc-owner-ai-chips">' +
          '<button type="button" class="cc-owner-ai-chip" data-q="shortfall"></button>' +
          '<button type="button" class="cc-owner-ai-chip" data-q="whatif"></button>' +
          '<button type="button" class="cc-owner-ai-chip" data-q="consent"></button>' +
          '<button type="button" class="cc-owner-ai-chip" data-q="support"></button>' +
        "</div>" +
        '<form class="cc-owner-ai-form">' +
          '<input type="text" maxlength="220" autocomplete="off">' +
          '<button type="submit"></button>' +
        "</form>";
      phone.appendChild(sheet);

      const body = sheet.querySelector(".cc-owner-ai-body");
      const form = sheet.querySelector("form");
      const input = sheet.querySelector("input");
      const closeBtn = sheet.querySelector(".cc-owner-ai-close");

      const appendMsg = (cls, text) => {
        const d = document.createElement("div");
        d.className = "cc-owner-ai-msg " + cls;
        d.textContent = text;
        body.appendChild(d);
        body.scrollTop = body.scrollHeight;
      };

      const ensureWelcome = () => {
        if (body.children.length) return;
        const smeId = getCaseIdFromRoute();
        appendMsg(
          "bot",
          tr(
            "Xin chào! Tôi là trợ lý AI dành riêng cho chủ doanh nghiệp (" + smeId + "). Bạn có thể hỏi về dòng tiền 26 tuần, kịch bản thử nghiệm hoặc quyền dữ liệu.",
            "Hello! I am your owner-safe AI assistant (" + smeId + "). Ask about your 26-week cash flow, what-if scenarios, or data consent.",
          ),
        );
      };

      const ask = async (raw) => {
        const q = String(raw || "").trim();
        if (!q) return;
        input.value = "";
        const smeId = getCaseIdFromRoute();
        appendMsg("user", maskPii(q));
        const waitNode = document.createElement("div");
        waitNode.className = "cc-owner-ai-msg bot";
        waitNode.textContent = tr("Đang phân tích…", "Analyzing…");
        body.appendChild(waitNode);
        body.scrollTop = body.scrollHeight;
        try {
          let reply = "";
          if (window.__ccLive && typeof window.__ccLive.chat === "function") {
            const res = await window.__ccLive.chat(
              smeId,
              q,
              "hkd_owner",
              "sme",
              () => ({ blocked: false, answer: safeSmeReply(smeId, q) }),
            );
            reply = String((res && res.answer) || safeSmeReply(smeId, q));
          } else {
            reply = safeSmeReply(smeId, q);
          }
          // SME client-side safety guard: never display RM-only break-even pricing
          if (/9[.,]77\\s*%/.test(reply)) reply = safeSmeReply(smeId, q);
          waitNode.textContent = reply.replace(/\\*\\*/g, "");
        } catch {
          waitNode.textContent = safeSmeReply(smeId, q);
        }
        body.scrollTop = body.scrollHeight;
      };

      const toggle = (force) => {
        const next = typeof force === "boolean" ? force : sheet.hidden;
        sheet.hidden = !next;
        btn.setAttribute("aria-expanded", String(next));
        if (next) {
          ensureWelcome();
          setTimeout(() => input.focus(), 50);
        }
      };

      btn.addEventListener("click", () => toggle());
      closeBtn.addEventListener("click", () => toggle(false));
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        void ask(input.value);
      });
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) {
          e.preventDefault();
          void ask(input.value);
        }
      });
      sheet.querySelectorAll(".cc-owner-ai-chip").forEach((c) => {
        c.addEventListener("click", () => {
          const kind = c.dataset.q;
          const qMap = isEn()
            ? { shortfall: "Explain my cash shortfall", whatif: "How do I test a what-if scenario?", consent: "How do data consent permissions work?", support: "I need VPBank SME support" }
            : { shortfall: "Giải thích mức thiếu hụt dòng tiền của tôi", whatif: "Cách thử kịch bản giả định?", consent: "Quyền đồng ý dữ liệu hoạt động thế nào?", support: "Tôi cần liên hệ CSKH VPBank SME" };
          void ask(qMap[kind] || c.textContent);
        });
      });

      renderPhoneAiText(phone);
    });
  };

  let timer = 0;
  const runSync = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      syncSupportBotI18n();
      mountPhoneAi();
    }, 60);
  };

  new MutationObserver(runSync).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  new MutationObserver((muts) => {
    for (const m of muts) {
      const t = m.target;
      if (t && t.closest && (t.closest(".cc-owner-ai-sheet") || t.closest("#cc-support-bot"))) continue;
      runSync();
      break;
    }
  }).observe(document.documentElement, { childList: true, subtree: true });
  window.addEventListener("load", runSync);
  window.addEventListener("hashchange", runSync);
  if (document.readyState !== "loading") runSync();
})();
</script>`;

// =========================================================================
// R100 Unconditional Fixes (runs on BOTH fresh and pre-patched R95+ HTML):
//   1. Responsive walkthrough Play cadence + animated active progress bar
//   2. Full EN localization for dialog.assistant (subtitle + live lang param)
//   3. Owner phone unclipped bottom nav + 3-column What-if metrics
//   4. Owner phone Advice locked card polish + remove CIC C1 jargon
//   5. Owner phone Files tab cleanup (remove S7, customer_data, cic_app_c1, C1)
// =========================================================================
const mustReplace = (label, target, replacement, { all = false } = {}) => {
  if (!html.includes(target)) {
    throw new Error(`[inject_live_r_app] R100 missing target: ${label}`);
  }
  html = all ? html.split(target).join(replacement) : html.replace(target, replacement);
};

// 1) Walkthrough Play cadence (-1.5s/step: 3.5s/4.0s -> 2.0s/2.5s) + active playing progress indicator
mustReplace("durationMs 1e4", "durationMs:1e4", "durationMs:2000", { all: true });
mustReplace("durationMs 12e3", "durationMs:12e3", "durationMs:2500", { all: true });
mustReplace("Gp timeout cap", "C.durationMs??4500", "Math.min(C.durationMs??2000,2300)");
mustReplace(
  "Gp progress bar playing attr",
  't.jsx("div",{className:"ct-progress","aria-hidden":"true",children:[1,2,3,4,5,6].map(W=>t.jsx("i",{"data-lit":W<=S},W))})',
  't.jsx("div",{className:"ct-progress","aria-hidden":"true",children:[1,2,3,4,5,6].map(W=>t.jsx("i",{"data-lit":W<=S,"data-playing":E&&W===S?"true":void 0,style:{"--cc-step-ms":`${Math.min(C.durationMs??2000,2300)}ms`}},W))})',
);

// 2) EN dialog.assistant header subtitle + live lang payload + inline fallback text
mustReplace(
  "dialog.assistant subtitle",
  '," · Bảo mật thông tin & đối chiếu số liệu ·",',
  ',p(" · Bảo mật thông tin & đối chiếu số liệu ·"," · Privacy & numeric verification ·"),',
);
if (html.includes("body: JSON.stringify({ role: safeRole, persona, message })")) {
  html = html
    .split("body: JSON.stringify({ role: safeRole, persona, message })")
    .join('body: JSON.stringify({ role: safeRole, persona, message, lang: isEn() ? "en" : "vi" })');
} else if (!html.includes('body: JSON.stringify({ role: safeRole, persona, message, lang: isEn() ? "en" : "vi" })')) {
  throw new Error("[inject_live_r_app] R100 missing target: __ccLive.chat lang body");
}
mustReplace(
  "dialog.assistant inline fallback",
  '(((k=m.summary)==null?void 0:k.label)??"Không đề xuất vay")+((ue=m.permission)!=null&&ue.shortageVnd?" · Còn thiếu "+m.permission.shortageVnd.toLocaleString("vi-VN")+" VND":"")',
  '(((k=m.summary)==null?void 0:k.label)??p("Không đề xuất vay","No financing recommended"))+((ue=m.permission)!=null&&ue.shortageVnd?p(" · Còn thiếu "," · Remaining gap ")+m.permission.shortageVnd.toLocaleString(p("vi-VN","en-US"))+" VND":"")',
);

// 4) Remove raw CIC C1 jargon across user-facing VI & EN copy
const cicC1Map = [
  [
    "Both consents (cash flow and CIC C1) and a reviewed version are required.",
    "Both consents (cash flow and credit check) and a reviewed version are required.",
  ],
  [
    "Cần quyền sử dụng dữ liệu (cả dòng tiền và CIC C1) và một phiên bản đã được kiểm tra.",
    "Cần quyền sử dụng dữ liệu (dữ liệu dòng tiền và tra cứu tín dụng) và một phiên bản đã được kiểm tra.",
  ],
  [
    "Manually enable both permissions (cash flow and CIC C1).",
    "Manually enable both permissions (cash flow and credit check).",
  ],
  [
    "Bạn chủ động bật cả hai quyền (dòng tiền và CIC C1).",
    "Bạn chủ động bật cả hai quyền (dòng tiền và tra cứu tín dụng).",
  ],
  [
    "manually enable both permissions (cash flow and CIC C1)",
    "manually enable both permissions (cash flow and credit check)",
  ],
  [
    "tự bật đủ cả hai quyền (dòng tiền và CIC C1)",
    "tự bật đủ cả hai quyền (dòng tiền và tra cứu tín dụng)",
  ],
  [
    "Attach order confirmation & CIC C1 consent before review submission",
    "Attach order confirmation & credit check consent before review submission",
  ],
  [
    "Bổ sung biên bản xác nhận đơn hàng & hồ sơ CIC C1 trước bước trình duyệt",
    "Bổ sung biên bản xác nhận đơn hàng & xác nhận tra cứu tín dụng trước bước trình duyệt",
  ],
];
for (const [oldStr, newStr] of cicC1Map) {
  if (html.includes(oldStr)) html = html.split(oldStr).join(newStr);
}
mustReplace(
  "Advice missing 1 raw key",
  'In.length===1?k(`Còn thiếu 1 quyền bắt buộc (${In[0]}). Hãy bật đủ hai quyền ở mục Hồ sơ.`,`Missing 1 required permission (${In[0]}). Enable both permissions in Files.`)',
  'In.length===1?k(`Còn thiếu 1 quyền bắt buộc (${In[0]==="customer_data"?"dữ liệu dòng tiền":"tra cứu tín dụng"}). Hãy bật đủ hai quyền ở mục Hồ sơ.`,`Missing 1 required permission (${In[0]==="customer_data"?"cash-flow data":"credit check"}). Enable both permissions in Files.`)',
);

// 5) Owner Phone Files tab cleanup (remove S7, raw snake_case keys, C1 tag; preserve G state & zero "C2")
mustReplace(
  "Data consent (S7)",
  'k("Quyền dữ liệu","Data consent (S7)")',
  'k("Quyền dữ liệu","Data permissions")',
);
mustReplace(
  "Files raw permission key",
  't.jsx("b",{className:"cc-mono",style:{fontSize:12},children:G}),t.jsxs("small",{children:[Se," · ",Ie]})',
  't.jsx("b",{style:{fontSize:13.5,fontWeight:700,color:"var(--ink)",display:"block",marginBottom:2},children:Se}),t.jsx("small",{style:{color:"var(--muted)",lineHeight:1.4,display:"block"},children:Ie})',
);
mustReplace("CIC inquiry (C1)", "CIC inquiry (C1)", "Credit check (CIC)", { all: true });
mustReplace("Tra cứu CIC (C1)", "Tra cứu CIC (C1)", "Tra cứu tín dụng (CIC)", { all: true });

// 6) Tighten R89 header Back-pill hover zone (prevent oversized 478x225 box overlapping Danh mục RM)
mustReplace(
  "R89 back zone pointer hit-box",
  `    const left = Math.max(0, (brand?.getBoundingClientRect().left ?? 0) - 103);
    const inside = desktop.matches && point && point.x >= left && point.x < left + 478 &&
      point.y >= 0 && point.y < 225;`,
  `    const br = brand?.getBoundingClientRect();
    const backBtn = brand?.querySelector(".r81-menu-back");
    const bkr = backBtn && root.dataset.ccBackZone === "1" ? backBtn.getBoundingClientRect() : null;
    const nav = brand?.closest("header")?.querySelector("nav");
    const navLeft = nav ? nav.getBoundingClientRect().left : Infinity;
    const minX = 0;
    const rawMaxX = br ? Math.max(br.right + 145, bkr ? bkr.right + 28 : br.right + 145) : 0;
    const maxX = Number.isFinite(navLeft) && navLeft > (br?.right ?? 0) + 40 ? Math.min(rawMaxX, navLeft - 8) : rawMaxX;
    const maxY = br ? Math.max(br.bottom + 170, 240) : 0;
    const inside = Boolean(desktop.matches && br && backBtn && point && point.x >= minX && point.x <= maxX && point.y >= 0 && point.y <= maxY);`,
);

const r100PolishLayer = `
<style id="cashcompass-r100-polish">
/* --- 1. Animated active progress segment during Walkthrough Play --- */
.ct-stage .ct-progress i {
  position: relative;
  overflow: hidden;
}
.ct-stage .ct-progress i[data-playing="true"]::before {
  transform: scaleX(0) !important;
  transition: none !important;
}
.ct-stage .ct-progress i[data-playing="true"]::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(90deg, #17603a, #34c76a);
  transform-origin: left center;
  animation: cc-r100-step-fill var(--cc-step-ms, 2000ms) linear forwards;
}
@keyframes cc-r100-step-fill {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
}

/* --- 2. Owner Phone: unclipped bottom nav & zero overscroll past footer/nav --- */
html, body {
  overscroll-behavior-y: none !important;
  margin: 0 !important;
  padding: 0 !important;
}
:root #root .owner.cc-mobile:not(.cc-embedded) {
  overflow: visible !important;
  min-height: calc(100dvh - var(--cc-hdr-h, 76px)) !important;
  padding-bottom: 0 !important;
  margin-bottom: 0 !important;
}
:root #root .owner.cc-mobile:not(.cc-embedded) > .cc-content {
  flex: 1 0 auto !important;
}
:root #root .owner.cc-mobile.cc-embedded {
  overflow: hidden !important;
}
:root #root .owner.cc-mobile > nav {
  display: grid !important;
  grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
  height: auto !important;
  min-height: 62px !important;
  padding: 6px 6px max(8px, env(safe-area-inset-bottom)) !important;
  overflow: visible !important;
  align-items: stretch !important;
  gap: 2px !important;
  flex: none !important;
}
:root #root .owner.cc-mobile > nav :is(a, button),
:root #root .ct-device > * > nav :is(a, button) {
  height: auto !important;
  min-height: 48px !important;
  padding: 5px 4px !important;
  gap: 3px !important;
  font-size: 11px !important;
  line-height: 1.2 !important;
  overflow: visible !important;
  white-space: nowrap !important;
  justify-content: center !important;
  align-items: center !important;
  border-radius: 12px !important;
}
:root #root .owner.cc-mobile > nav :is(a, button) svg,
:root #root .ct-device > * > nav :is(a, button) svg {
  width: 18px !important;
  height: 18px !important;
  flex: none !important;
}
:root #root .ct-device .cc-embedded .cc-content {
  padding: 12px 12px 14px !important;
}

/* --- 3. Owner Phone What-if: sleek 3-column summary metrics --- */
:root #root .owner.cc-mobile .sim-result {
  border-radius: 18px !important;
  padding: 14px !important;
  border: 1px solid rgba(23, 96, 58, .14) !important;
  box-shadow: 0 10px 24px -18px rgba(15, 64, 38, .32) !important;
}
:root #root .owner.cc-mobile .sim-metrics {
  display: grid !important;
  grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
  gap: 6px !important;
  margin-top: 0 !important;
  margin-bottom: 12px !important;
}
:root #root .owner.cc-mobile .sim-metrics > div {
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-start !important;
  justify-content: space-between !important;
  gap: 4px !important;
  min-width: 0 !important;
  padding: 8px 8px !important;
  border-radius: 11px !important;
  background: rgba(23, 96, 58, .05) !important;
  border: 1px solid rgba(23, 96, 58, .13) !important;
  font-size: 10.5px !important;
  line-height: 1.25 !important;
  color: var(--muted) !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .sim-metrics > div {
  background: rgba(120, 209, 142, .08) !important;
  border-color: rgba(120, 209, 142, .22) !important;
}
:root #root .owner.cc-mobile .sim-metrics strong {
  font-size: 13.5px !important;
  font-weight: 760 !important;
  letter-spacing: -0.02em !important;
  color: var(--ink) !important;
  font-variant-numeric: tabular-nums !important;
  white-space: nowrap !important;
}
:root #root .owner.cc-mobile .sim-metrics > div:nth-child(2) strong {
  color: #17603a !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .sim-metrics > div:nth-child(2) strong {
  color: #7ee39b !important;
}
:root #root .owner.cc-mobile .sim-result p {
  font-size: 12px !important;
  line-height: 1.45 !important;
  margin-top: 8px !important;
  color: var(--muted) !important;
}
:root #root .owner.cc-mobile .sim-result details {
  margin-top: 10px !important;
  padding-top: 10px !important;
  border-top: 1px solid rgba(23, 96, 58, .12) !important;
}
:root #root .owner.cc-mobile .sim-result details summary {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  font-size: 12.5px !important;
  font-weight: 700 !important;
  color: #17603a !important;
  cursor: pointer !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .sim-result details summary {
  color: #7ee39b !important;
}

/* --- 4. Owner Phone Advice Locked Card polish --- */
:root #root .owner.cc-mobile .card.owner-report {
  border-radius: 20px !important;
  padding: 22px 18px !important;
  border: 1px solid rgba(23, 96, 58, .15) !important;
  box-shadow: 0 14px 32px -20px rgba(15, 64, 38, .35) !important;
  background: linear-gradient(180deg, #ffffff 0%, #f7fcf8 100%) !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .card.owner-report {
  background: linear-gradient(180deg, #132d1f 0%, #102519 100%) !important;
  border-color: rgba(120, 209, 142, .22) !important;
}
:root #root .owner.cc-mobile .card.owner-report > svg {
  width: 44px !important;
  height: 44px !important;
  padding: 10px !important;
  border-radius: 14px !important;
  background: rgba(23, 96, 58, .09) !important;
  color: #17603a !important;
  margin: 0 0 12px !important;
}
:root[data-theme=dark] #root .owner.cc-mobile .card.owner-report > svg {
  background: rgba(120, 209, 142, .14) !important;
  color: #7ee39b !important;
}
:root #root .owner.cc-mobile .card.owner-report > h2 {
  font-size: 17px !important;
  margin: 0 0 6px !important;
}
:root #root .owner.cc-mobile .card.owner-report > p {
  font-size: 13px !important;
  line-height: 1.5 !important;
  color: var(--muted) !important;
  margin: 0 0 16px !important;
}
:root #root .owner.cc-mobile .card.owner-report > button {
  background: linear-gradient(135deg, #17603a, #24804a) !important;
  color: #fff !important;
  border: 0 !important;
  border-radius: 12px !important;
  padding: 10px 18px !important;
  font-weight: 700 !important;
  font-size: 13px !important;
  box-shadow: 0 8px 18px -10px rgba(15, 64, 38, .6) !important;
}
:root #root .owner.cc-mobile .card.owner-report > button:hover {
  filter: brightness(1.06) !important;
}

/* --- 5. Owner Phone Files Tab: consistent Off/On toggle buttons --- */
:root #root .owner.cc-mobile .owner-doc button[aria-pressed="false"],
:root #root .owner.cc-mobile .owner-doc:nth-child(2) button[aria-pressed="false"] {
  --glass-top: #f4f7f5 !important;
  --glass-base: #e7eeea !important;
  --glass-edge: #c3d1c9 !important;
  --glass-ink: #344a3d !important;
  background: #f1f5f3 !important;
  border: 1px solid #cbd7d0 !important;
  color: #364d40 !important;
  box-shadow: none !important;
  min-width: 64px !important;
  min-height: 36px !important;
  border-radius: 999px !important;
  font-size: 12px !important;
  font-weight: 700 !important;
}
:root #root .owner.cc-mobile .owner-doc button[aria-pressed="true"],
:root #root .owner.cc-mobile .owner-doc:nth-child(2) button[aria-pressed="true"] {
  --glass-top: #24804a !important;
  --glass-base: #17603a !important;
  --glass-edge: #17603a !important;
  --glass-ink: #ffffff !important;
  background: linear-gradient(135deg, #17603a, #24804a) !important;
  border: 1px solid #17603a !important;
  color: #ffffff !important;
  box-shadow: 0 6px 14px -8px rgba(15, 64, 38, .6) !important;
  min-width: 64px !important;
  min-height: 36px !important;
  border-radius: 999px !important;
  font-size: 12px !important;
  font-weight: 700 !important;
}

/* --- 6. Fix header Quay lại (.r81-menu-back) overlapping Danh mục RM --- */
:root #root header .r81-menu-back {
  min-height: 30px !important;
  padding: 5px 11px !important;
  font-size: 12px !important;
  font-weight: 650 !important;
  line-height: 1.3 !important;
  border-radius: 999px !important;
  color: #17603a !important;
  background: linear-gradient(145deg, rgba(255, 255, 255, .92), rgba(227, 245, 227, .85)) !important;
  border: 1px solid rgba(23, 96, 58, .22) !important;
  box-shadow: 0 6px 16px -10px rgba(15, 64, 38, .35) !important;
  backdrop-filter: blur(10px) !important;
  -webkit-backdrop-filter: blur(10px) !important;
}
:root[data-theme=dark] #root header .r81-menu-back {
  color: #e1f8e8 !important;
  background: linear-gradient(145deg, rgba(25, 68, 46, .9), rgba(17, 50, 33, .85)) !important;
  border-color: rgba(162, 244, 185, .32) !important;
}
@media (hover: hover) and (pointer: fine) {
  :root #root header:not(.cpTop) .r81-menu-back {
    left: calc(100% + 10px) !important;
    right: auto !important;
    top: 50% !important;
    translate: 0 -50% !important;
  }
  :root #root header:not(.cpTop) .r81-brand-wrap:has(.r81-menu-back):is(:hover,:focus-within)::before {
    content: "";
    position: absolute;
    left: 100% !important;
    right: auto !important;
    top: 0 !important;
    width: 14px !important;
    height: 100% !important;
    z-index: 19;
  }
}
@media (min-width: 1001px) {
  :root #root header:not(.cpTop) .wrap.bar {
    width: min(1160px, 92%) !important;
    margin-inline: auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: clamp(12px, 1.6vw, 24px) !important;
    flex-wrap: nowrap !important;
  }
  :root #root header:not(.cpTop) nav#links {
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: clamp(14px, 1.8vw, 28px) !important;
    flex-wrap: nowrap !important;
    flex: 1 1 auto !important;
    min-width: 0 !important;
  }
  :root #root header:not(.cpTop) nav#links > a,
  :root #root header:not(.cpTop) .actions > a.button,
  :root #root header.cpTop nav > a,
  :root #root header.cpTop .cpTools > a {
    white-space: nowrap !important;
    flex-shrink: 0 !important;
  }
  :root #root header:not(.cpTop) .actions,
  :root #root header.cpTop .cpTools {
    flex-shrink: 0 !important;
    flex-wrap: nowrap !important;
  }
}
@media (min-width: 1001px) and (hover: hover) and (pointer: fine) {
  :root #root header:not(.cpTop) .r81-brand-wrap:has(.r81-menu-back) {
    margin-right: 0 !important;
  }
}
</style>`;

const r103IntroLayer = `
<style id="cashcompass-r103-intro">
  :root[data-cc-intro="active"] #root header .brand {
    opacity: 0 !important;
    transition: none !important;
  }
  #cc-r103-intro {
    position: fixed;
    inset: 0;
    z-index: 9999;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    isolation: isolate;
    user-select: none;
    -webkit-user-select: none;
    -webkit-tap-highlight-color: transparent;
    cursor: pointer;
  }
  #cc-r103-intro.cc-r103-docking {
    pointer-events: none;
  }
  #cc-r103-intro .cc-r103-glass {
    position: absolute;
    inset: 0;
    z-index: 0;
    overflow: hidden;
    background: radial-gradient(
      circle at 50% 42%,
      rgba(255,255,255,0.62),
      rgba(232,247,237,0.52) 58%,
      rgba(210,236,220,0.60)
    );
    backdrop-filter: blur(34px) saturate(1.55);
    -webkit-backdrop-filter: blur(34px) saturate(1.55);
    opacity: 1;
    will-change: opacity, backdrop-filter;
    pointer-events: none;
  }
  :root[data-theme="dark"] #cc-r103-intro .cc-r103-glass {
    background: radial-gradient(
      circle at 50% 42%,
      rgba(16,44,29,0.74),
      rgba(9,26,17,0.70) 70%
    );
    backdrop-filter: blur(34px) saturate(1.4);
    -webkit-backdrop-filter: blur(34px) saturate(1.4);
  }
  #cc-r103-intro .cc-r103-glass::before {
    content: "";
    position: absolute;
    inset: 0;
    background:
      linear-gradient(
        125deg,
        rgba(255,255,255,0.22) 0%,
        rgba(255,255,255,0.06) 24%,
        rgba(255,255,255,0.15) 37%,
        rgba(255,255,255,0) 56%
      ),
      radial-gradient(
        ellipse at 50% 0%,
        rgba(255,255,255,0.22),
        transparent 68%
      );
    box-shadow:
      inset 0 1px 0 rgba(255,255,255,0.45),
      inset 0 0 80px rgba(255,255,255,0.12);
    pointer-events: none;
  }
  :root[data-theme="dark"] #cc-r103-intro .cc-r103-glass::before {
    opacity: 0.34;
  }
  #cc-r103-intro .cc-r103-lockup {
    position: relative;
    z-index: 2;
    display: inline-flex;
    flex: 0 0 auto;
    align-items: center;
    justify-content: center;
    width: max-content;
    margin: 0;
    padding: 0;
    border: 0;
    gap: 10px;
    color: var(--ink, #17603a);
    font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
    font-size: 23px;
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: -1.1px;
    white-space: nowrap;
    transform-origin: center center;
    will-change: transform;
    visibility: hidden;
    pointer-events: none;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }
  :root[data-theme="dark"] #cc-r103-intro .cc-r103-lockup {
    color: var(--ink, #f0f7eb);
  }
  #cc-r103-intro .cc-r103-logo {
    position: relative;
    display: inline-flex;
    flex: 0 0 auto;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    margin: 0;
    padding: 0;
    transform-origin: center center;
    will-change: transform;
  }
  #cc-r103-intro .cc-r103-logo > svg {
    display: block;
    flex: 0 0 auto;
    width: 100%;
    height: 100%;
    margin: 0;
    color: var(--accent, #17603a);
    overflow: visible;
    shape-rendering: geometricPrecision;
  }
  :root[data-theme="dark"] #cc-r103-intro .cc-r103-logo > svg {
    color: var(--accent, #c7e9a5);
  }
  #cc-r103-intro .cc-r103-word {
    display: inline-block;
    flex: 0 0 auto;
    margin: 0;
    padding: 0;
    white-space: nowrap;
    opacity: 0;
    clip-path: inset(0 100% 0 0);
    -webkit-clip-path: inset(0 100% 0 0);
    transform: translateX(-12px);
    will-change: transform, opacity, clip-path;
  }
  #cc-r103-intro.cc-r103-docking .cc-r103-lockup {
    transition: transform 860ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  #cc-r103-intro.cc-r103-docking .cc-r103-glass {
    transition:
      opacity 820ms cubic-bezier(0.22, 1, 0.36, 1),
      backdrop-filter 820ms ease,
      -webkit-backdrop-filter 820ms ease;
    opacity: 0;
    backdrop-filter: blur(0px) saturate(1);
    -webkit-backdrop-filter: blur(0px) saturate(1);
  }
  :root[data-theme="dark"] #cc-r103-intro.cc-r103-docking .cc-r103-glass {
    backdrop-filter: blur(0px) saturate(1);
    -webkit-backdrop-filter: blur(0px) saturate(1);
  }
</style>
<script id="cashcompass-r103-intro-script">
(function () {
  "use strict";
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (window.__ccR103IntroStarted) return;
  window.__ccR103IntroStarted = true;

  const root = document.documentElement;
  try {
    if (!root.dataset.theme && window.localStorage.getItem("cc.theme") === "dark") {
      root.dataset.theme = "dark";
    }
  } catch {}
  const ease = "cubic-bezier(0.22, 1, 0.36, 1)";
  const selector = "#root header .brand";
  const overlay = document.createElement("div");
  const glass = document.createElement("div");
  const lockup = document.createElement("div");
  const logo = document.createElement("span");
  const word = document.createElement("span");

  let docking = false;
  let mounted = false;
  let frameId = 0;
  let dockTimer = 0;
  let cleanupTimer = 0;
  let shift = 0;
  let animations = [];

  overlay.id = "cc-r103-intro";
  overlay.setAttribute("aria-hidden", "true");
  glass.className = "cc-r103-glass";
  lockup.className = "cc-r103-lockup";
  logo.className = "cc-r103-logo";
  word.className = "cc-r103-word";
  word.textContent = "CashCompass";

  lockup.append(logo, word);
  overlay.append(glass, lockup);

  root.dataset.ccIntro = "active";
  (document.body || root).appendChild(overlay);

  const waitStarted = performance.now();

  function getBrand() {
    const brand = document.querySelector(selector);
    if (!brand) return null;
    const svg = brand.querySelector("svg");
    if (!svg) return null;
    const brandRect = brand.getBoundingClientRect();
    const svgRect = svg.getBoundingClientRect();
    return brandRect.width > 0 && svgRect.width > 0 ? brand : null;
  }

  function fallbackCompass() {
    const holder = document.createElement("div");
    holder.innerHTML =
      '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
        '<circle cx="12" cy="12" r="11.28" stroke-width="0.44"></circle>' +
        '<circle cx="12" cy="12" r="9.96" stroke-width="0.96"></circle>' +
        '<path d="M12 4.08 14.04 9.96 19.92 12 14.04 14.04 12 19.92 9.96 14.04 4.08 12 9.96 9.96Z" stroke-width="0.6" stroke-linejoin="miter"></path>' +
        '<path d="M12 4.08V12L9.96 9.96ZM19.92 12H12L14.04 9.96ZM12 19.92V12L14.04 14.04ZM4.08 12H12L9.96 14.04Z" fill="currentColor" stroke="none"></path>' +
      "</svg>";
    return holder.firstElementChild;
  }

  function cloneCompass(source) {
    const clone = source.cloneNode(true);
    const originals = [source].concat(Array.from(source.querySelectorAll("*")));
    const copies = [clone].concat(Array.from(clone.querySelectorAll("*")));
    const properties = [
      "fill-opacity", "fill-rule",
      "stroke-width", "stroke-opacity",
      "stroke-linecap", "stroke-linejoin", "stroke-dasharray",
      "stroke-dashoffset", "paint-order", "vector-effect",
      "stop-color", "stop-opacity"
    ];
    originals.forEach(function (element, index) {
      const computed = window.getComputedStyle(element);
      const copy = copies[index];
      properties.forEach(function (property) {
        const value = computed.getPropertyValue(property);
        if (value) copy.style.setProperty(property, value);
      });
    });
    clone.setAttribute("aria-hidden", "true");
    clone.setAttribute("focusable", "false");
    clone.style.width = "100%";
    clone.style.height = "100%";
    clone.style.margin = "0";
    return clone;
  }

  function applyBrand(brandEl) {
    if (!brandEl) {
      logo.replaceChildren(fallbackCompass());
      return;
    }
    const source = brandEl.querySelector("svg");
    const svgRect = source.getBoundingClientRect();
    const style = window.getComputedStyle(brandEl);
    const properties = [
      "font-family", "font-size", "font-weight", "font-style",
      "font-stretch", "font-kerning", "font-feature-settings",
      "font-variation-settings", "letter-spacing", "line-height",
      "text-transform", "word-spacing"
    ];
    properties.forEach(function (property) {
      lockup.style.setProperty(property, style.getPropertyValue(property));
    });
    lockup.style.gap = style.columnGap !== "normal" ? style.columnGap : "10px";
    logo.style.width = (svgRect.width || 30) + "px";
    logo.style.height = (svgRect.height || 30) + "px";
    logo.replaceChildren(cloneCompass(source));
  }

  function mount(brandEl) {
    if (mounted) return;
    mounted = true;
    applyBrand(brandEl);

    const naturalRect = lockup.getBoundingClientRect();
    const logoRect = logo.getBoundingClientRect();
    const baseRect = brandEl ? brandEl.getBoundingClientRect() : naturalRect;
    const baseW = baseRect.width > 40 ? baseRect.width : 191;
    const targetHeroW = Math.min(window.innerWidth * 0.544, 784, window.innerWidth - 40);
    const S = Math.max(1.2, targetHeroW / baseW);

    shift = (naturalRect.width - logoRect.width) / 2;

    lockup.style.transform = "translate3d(0,0,0) scale(" + S + ")";
    logo.style.transform = "translateX(" + shift + "px) scale(0.86) rotate(-18deg)";
    lockup.style.visibility = "visible";
  }

  function playIntro() {
    const centered = "translateX(" + shift + "px) scale(1) rotate(0deg)";
    const settled = "translateX(0px) scale(1) rotate(0deg)";

    animations.push(
      logo.animate(
        [
          { transform: "translateX(" + shift + "px) scale(0.86) rotate(-18deg)", offset: 0, easing: ease },
          { transform: centered, offset: 520 / 1380, easing: ease },
          { transform: settled, offset: 1 }
        ],
        { duration: 1380, fill: "both" }
      )
    );

    const wordAnim = word.animate(
        [
          { opacity: 0, clipPath: "inset(-16% 100% -16% -8px)", transform: "translateX(-12px)" },
          { opacity: 1, clipPath: "inset(-16% -16px -16% -8px)", transform: "translateX(0px)" }
        ],
        { delay: 520, duration: 860, easing: ease, fill: "both" }
      );
    wordAnim.onfinish = function () {
      word.style.opacity = "1";
      word.style.transform = "translateX(0px)";
      word.style.clipPath = "none";
      word.style.webkitClipPath = "none";
      window.clearTimeout(dockTimer);
      dockTimer = window.setTimeout(dock, 1000);
    };
    animations.push(wordAnim);

    dockTimer = window.setTimeout(dock, 1380 + 1000);
  }

  function settleChildren() {
    const logoStyle = window.getComputedStyle(logo);
    const wordStyle = window.getComputedStyle(word);
    const logoTransform = logoStyle.transform;
    const wordTransform = wordStyle.transform;
    const wordOpacity = wordStyle.opacity;
    const wordClip = wordStyle.clipPath;

    animations.forEach(function (animation) {
      animation.cancel();
    });
    animations = [];

    logo.style.transform = logoTransform;
    word.style.transform = wordTransform;
    word.style.opacity = wordOpacity;
    word.style.clipPath = wordClip;
    word.style.webkitClipPath = wordClip;

    void lockup.offsetWidth;

    logo.style.transition = "transform 500ms " + ease;
    word.style.transition =
      "transform 500ms " + ease +
      ", opacity 440ms " + ease +
      ", clip-path 500ms " + ease +
      ", -webkit-clip-path 500ms " + ease;

    logo.style.transform = "translateX(0px) scale(1) rotate(0deg)";
    word.style.transform = "translateX(0px)";
    word.style.opacity = "1";
    word.style.clipPath = "inset(-16% -16px -16% -8px)";
    word.style.webkitClipPath = "inset(-16% -16px -16% -8px)";
  }

  function cleanup() {
    window.cancelAnimationFrame(frameId);
    window.clearTimeout(dockTimer);
    window.clearTimeout(cleanupTimer);
    document.removeEventListener("keydown", handleKey, true);
    overlay.removeEventListener("click", dock);
    delete root.dataset.ccIntro;
    overlay.remove();
  }

  function dock() {
    if (docking) return;
    docking = true;
    window.cancelAnimationFrame(frameId);
    window.clearTimeout(dockTimer);

    const brandEl = getBrand();
    if (!mounted) mount(brandEl);
    settleChildren();

    const lockupRect = lockup.getBoundingClientRect();
    const lockupCenterX = lockupRect.left + lockupRect.width / 2;
    const lockupCenterY = lockupRect.top + lockupRect.height / 2;

    let dx = 0;
    let dy = 0;
    if (brandEl) {
      const brandRect = brandEl.getBoundingClientRect();
      dx = (brandRect.left + brandRect.width / 2) - lockupCenterX;
      dy = (brandRect.top + brandRect.height / 2) - lockupCenterY;
    }

    void lockup.offsetWidth;
    overlay.classList.add("cc-r103-docking");

    if (!brandEl) {
      lockup.style.transition = "transform 860ms " + ease + ", opacity 820ms " + ease;
      lockup.style.opacity = "0";
    }
    lockup.style.transform = "translate3d(" + dx + "px," + dy + "px,0) scale(1)";
    cleanupTimer = window.setTimeout(cleanup, 880);
  }

  function handleKey(event) {
    if (event.key === "Escape") dock();
  }

  function waitForBrand() {
    if (docking) return;
    const brandEl = getBrand();
    if (!brandEl && performance.now() - waitStarted < 700) {
      frameId = window.requestAnimationFrame(waitForBrand);
      return;
    }
    mount(brandEl);
    playIntro();
  }

  overlay.addEventListener("click", dock);
  document.addEventListener("keydown", handleKey, true);
  frameId = window.requestAnimationFrame(waitForBrand);
})();
</script>`;

html = html
  .replace(/<style id="cashcompass-r103-intro">[\s\S]*?<\/style>/g, "")
  .replace(/<script id="cashcompass-r103-intro-script">[\s\S]*?<\/script>/g, "");

// =========================================================================
// R101 MVP v2 Unconditional Layer (strictly 4 cases: SME0009, SME1091,
// SME0007, SME1338 — NO SME1011, NO BF-11c):
//   1. Preserves main's R102 tightened Back-pill hit-box & R103 intro/wave
//   2. Strict 2-track decoupling (hide Linked Demo, redirect #/linked/* -> #/demo)
//   3. Unlock SME0009 (remove fake 18/12/2026 conflict -> canonical 25/12/2026 P-MB-WC)
//   4. Accurate SME1338 copy (AR-0054 gap + missing docs + Sat 05/12, drop false R-19b)
//   5. Stateless SME AI chat extraBody (sme_self_service_consent: true) + Inline AI card
//      inside unlocked Owner Advice tab + instant wipe on consent withdrawal
//   6. Symmetric Not now (with optional reason chips) & Mark plan reviewed (SME0007)
//   7. 1-step What-If auto-populate (+ Mint highlight & Undo extraction)
//   8. Beginner-friendly 1-line Step Guide + ? plain-language tooltips (RM/Checker)
//   9. Crimson R-19 override banner on SME0007 Compare + Gate C2 notice + Genesis audit
//      + mandatory GEMINI.md footer on ALL views + Theme Kit v1.0 tokens & JetBrains Mono
// =========================================================================

// Strip prior R101 tags before re-injecting (idempotent; keep R89/R102 back-zone!)
html = html
  .replace(/<link id="cashcompass-r101-jetbrains-mono"[^>]*>/g, "")
  .replace(/<style id="cashcompass-r101-style">[\s\S]*?<\/style>/g, "")
  .replace(/<script id="cashcompass-r101-script">[\s\S]*?<\/script>/g, "");

// Helper: idempotent exact replacement
function r101Replace(label, from, to) {
  if (html.includes(from)) {
    html = html.split(from).join(to);
  } else if (!html.includes(to)) {
    console.warn(`[inject_live_r_app] R101 optional target skipped: ${label}`);
  }
}

// --- A. Unlock SME0009 (remove fake 18/12/2026 conflict across bundle) ---
r101Replace(
  "SME0009 demoGrants",
  'gp={SME1091:{"P-VPB-FACT":{release:"eligible",requestLoan:!0,shortageVnd:0}',
  'gp={SME0009:{"P-MB-WC":{release:"eligible",requestLoan:!0,shortageVnd:0},"P-VPB-REV":{release:"eligible",requestLoan:!0,shortageVnd:0}},SME1091:{"P-VPB-FACT":{release:"eligible",requestLoan:!0,shortageVnd:0}',
);
r101Replace(
  "SME0009 checkSlaLock flag",
  'A=!Number.isFinite(h)||l==="SME0009"||f<0;',
  'A=!Number.isFinite(h)||f<0;',
);
r101Replace(
  "SME0009 checkSlaLock msgVi",
  'l==="SME0009"?"Khóa phát hành: ngày 25/12/2026 trong dữ liệu xung đột ngày 18/12/2026 của quy tắc cũ.":',
  "",
);
r101Replace(
  "SME0009 checkSlaLock msgEn",
  'l==="SME0009"?"Release blocked: dataset date Dec 25 conflicts with legacy Dec 18 rule.":',
  "",
);
r101Replace(
  "SME0009 blockers",
  'blockers:l==="SME0009"?[o.warning[0],"Xung đột ngày cần vốn: dữ liệu 25/12/2026, quy tắc cũ 18/12/2026. Chờ hệ thống quy tắc xác nhận."]:',
  'blockers:l==="SME0009"?[o.warning[0]]:',
);
r101Replace(
  "SME0009 Staff checker hold",
  'l.caseId==="SME0009"||l.caseId==="SME1338"',
  'l.caseId==="SME1338"',
);
// --- Option 2: Allow SME1338 RM -> Checker submission while locking Checker Approve (A10 gap) ---
r101Replace(
  "SME1338 demoGrants",
  'SME0007:{noncredit:{release:"eligible",requestLoan:!1,shortageVnd:null}}}',
  'SME0007:{noncredit:{release:"eligible",requestLoan:!1,shortageVnd:null}},SME1338:{"P-VPB-OD-HDDT":{release:"conditional",requestLoan:!1,shortageVnd:320744564}}}',
);
r101Replace(
  "SME1338 costs map",
  'z={"P-MB-WC":[229195941,124],"P-VPB-REV":[26216e4,124],"P-VPB-FACT":[97923370,54]}',
  'z={"P-MB-WC":[229195941,124],"P-VPB-REV":[26216e4,124],"P-VPB-FACT":[97923370,54],"P-VPB-OD-HDDT":[4730564,23]}',
);
r101Replace(
  "SME1338 samples repaymentBlocked",
  'SME1338:{scope:"vpbank",repaymentBlocked:!0,',
  'SME1338:{scope:"vpbank",repaymentBlocked:!1,',
);
r101Replace(
  "SME1338 initial blockers",
  'blockers:l==="SME0009"?[o.warning[0]]:l==="SME1091"?[o.warning[0]]:o.repaymentBlocked?[o.warning[0]]:[],',
  'blockers:l==="SME0009"||l==="SME1091"||l==="SME1338"?[o.warning[0]]:o.repaymentBlocked?[o.warning[0]]:[],',
);
r101Replace(
  "SME1338 Staff checker DRAFT message",
  'children:l.caseId==="SME1338"?h("Hồ sơ này đang bị khóa tại bước xác minh RM nên chưa thể gửi sang hàng đợi Checker.","This case is locked at RM verification and cannot enter the Checker queue."):h("Chưa có bản trình duyệt. RM cần hoàn tất xác minh và gửi trước.","Waiting for the RM to verify and submit.")',
  'children:h("Chưa có bản trình duyệt. RM cần hoàn tất xác minh và gửi trước.","Waiting for the RM to verify and submit.")',
);
r101Replace(
  "SME1338 Checker approve lock H",
  ',H=D?q.blocked?h(q.messageVi,q.messageEn):Wn(l.advice)?R?null:h("Cần tích xác nhận kiểm tra độc lập trước khi duyệt.","Confirm independent check before approving."):h("Phương án chưa có quyền phát hành.","Release permission unavailable."):h("Cần chọn ngày kiểm tra.","Select a review date.");',
  ',H=D?q.blocked?h(q.messageVi,q.messageEn):l.caseId==="SME1338"?h("Khóa duyệt phát hành (A10): còn thiếu 320.744.564 đ nguồn trả chưa xác minh — Checker chỉ có thể Yêu cầu chỉnh sửa hoặc Từ chối.","Release approval locked (A10): VND 320,744,564 repayment gap unverified — Checker may only Request changes or Reject."):Wn(l.advice)?R?null:h("Cần tích xác nhận kiểm tra độc lập trước khi duyệt.","Confirm independent check before approving."):h("Phương án chưa có quyền phát hành.","Release permission unavailable."):h("Cần chọn ngày kiểm tra.","Select a review date.");',
);
r101Replace(
  "SME1338 Checker approve disabled",
  'disabled:!R||q.blocked||!D||!Wn(l.advice),className:"wf-primary",onClick:()=>c({type:"APPROVE",comment:z,reviewDate:D})',
  'disabled:!R||q.blocked||!D||!Wn(l.advice)||l.caseId==="SME1338",className:"wf-primary",onClick:()=>c({type:"APPROVE",comment:z,reviewDate:D})',
);
r101Replace(
  "SME1338 Checker jump button guard",
  '!R&&!q.blocked&&t.jsx("button",{type:"button",className:"wf-jump-btn",onClick:()=>ne("checker-verify"),children:h("Đi tới ô xác nhận","Jump to checkbox")})',
  '!R&&!q.blocked&&l.caseId!=="SME1338"&&t.jsx("button",{type:"button",className:"wf-jump-btn",onClick:()=>ne("checker-verify"),children:h("Đi tới ô xác nhận","Jump to checkbox")})',
);
r101Replace(
  "SME1338 taskGuidance",
  'SME1338:{taskVi:"Đối chiếu nguồn trả nợ với nghĩa vụ trả gốc + lãi 372.730.564 đ và hạn thứ Bảy 05/12/2026.",taskEn:"Verify repayment source against VND 372,730,564 obligation due Saturday 05 Dec 2026.",whyVi:"Từ ngày 03/12 chỉ còn vừa đủ 2 ngày lịch; khoản thu AR-SME1338-0054 (51,986 triệu) chưa xác nhận nên vẫn thiếu 320.744.564 đ.",whyEn:"From 03 Dec only 2 calendar days remain; unconfirmed AR-SME1338-0054 (VND 51.986m) leaves VND 320,744,564 uncovered.",evidenceVi:"AP-SME1338-0037 (383,94 triệu), AR-SME1338-0054, giấy ĐK HKD và ủy quyền CIC.",evidenceEn:"AP-SME1338-0037 (VND 383.94m), AR-SME1338-0054, business registration and CIC auth.",actionVi:"Mở đối chiếu nguồn trả; ghi nhận căn cứ nếu có. Gia hạn 15 ngày chỉ là kịch bản mô phỏng, không phải quyền gỡ khóa.",actionEn:"Inspect uncovered repayment; record evidence locally. A 15-day extension is only a scenario, never an unlock.",validChoicesVi:"Chỉ xem ứng viên OD (368 triệu, 20,4%) và chờ chứng cứ bổ sung. Không cho tự xác nhận đủ nguồn trả.",validChoicesEn:"Candidate OD (VND 368m, 20.4%) read-only while awaiting evidence. Self-certification disabled.",outcomeVi:"Tiếp tục khóa gửi Checker và phát hành tư vấn vay kể cả khi RM có ghi chú.",outcomeEn:"Remains locked from Checker submission and release even with RM notes.",missingHintVi:"Đang tạm khóa trình duyệt vì thiếu nguồn trả 320.744.564 đ và chứng từ bắt buộc.",missingHintEn:"Submission held pending verification of the VND 320,744,564 repayment gap and required documents."}',
  'SME1338:{taskVi:"Đối chiếu nguồn trả nợ với nghĩa vụ trả gốc + lãi 372.730.564 đ và hạn thứ Bảy 05/12/2026.",taskEn:"Verify repayment source against VND 372,730,564 obligation due Saturday 05 Dec 2026.",whyVi:"Từ ngày 03/12 chỉ còn vừa đủ 2 ngày lịch; khoản thu AR-SME1338-0054 (51,986 triệu) chưa xác nhận nên vẫn thiếu 320.744.564 đ.",whyEn:"From 03 Dec only 2 calendar days remain; unconfirmed AR-SME1338-0054 (VND 51.986m) leaves VND 320,744,564 uncovered.",evidenceVi:"AP-SME1338-0037 (383,94 triệu), AR-SME1338-0054, giấy ĐK HKD và ủy quyền CIC.",evidenceEn:"AP-SME1338-0037 (VND 383.94m), AR-SME1338-0054, business registration and CIC auth.",actionVi:"Nhập căn cứ nguồn trả, bấm Gửi đánh giá lại, tích đủ 3/3 chứng từ rồi trình Checker xem xét (gia hạn 15 ngày chỉ là kịch bản mô phỏng).",actionEn:"Record repayment evidence, click Request reassessment, complete 3/3 docs, then submit to Checker (a 15-day extension is scenario-only).",validChoicesVi:"Ứng viên OD (368 triệu, 20,4%) ở chế độ có điều kiện. Cho phép trình Checker để xem xét trả sửa hoặc từ chối.",validChoicesEn:"Candidate OD (VND 368m, 20.4%) in conditional mode. Can be submitted to Checker for Request changes or Reject.",outcomeVi:"Checker có thể Yêu cầu chỉnh sửa hoặc Từ chối; nút Duyệt và phát hành vẫn khóa cứng cho đến khi nguồn trả 320.744.564 đ được xác minh.",outcomeEn:"Checker may Request changes or Reject; Approve and release stays hard-locked until the VND 320,744,564 repayment gap is verified.",missingHintVi:"Cần nhập căn cứ và bấm Gửi đánh giá lại, tích đủ 3/3 chứng từ trước khi trình Checker (khoảng hở 320,745 triệu vẫn khóa duyệt phát hành).",missingHintEn:"Enter evidence, click Request reassessment, and complete 3/3 docs to submit to Checker (VND 320.745m gap still locks final approval)."}',
);
r101Replace(
  "SME0009 taskGuidance",
  'SME0009:{taskVi:"Đối chiếu xung đột ngày cần vốn 25/12/2026 (dữ liệu) và 18/12/2026 (quy tắc cũ).",taskEn:"Reconcile conflicting capital-need dates: 25 Dec 2026 (data) vs 18 Dec 2026 (legacy rule).",whyVi:"Cần xác định chính xác hạn chi và nguồn hoàn trả để tính khả năng giải ngân kịp hạn. Số dư phục hồi tuần 21 chưa tự chứng minh nguồn trả.",whyEn:"Accurate due date and repayment source are required to confirm SLA feasibility. Week 21 recovery alone is insufficient.",evidenceVi:"AP-SME0009-0037, lịch thanh toán nhà cung cấp và chứng từ nguồn trả cụ thể.",evidenceEn:"AP-SME0009-0037, supplier schedule and specific repayment evidence.",actionVi:"Xem so sánh hai phương án (MB WC 10 ngày / VPB REV 8 ngày), ghi nhận căn cứ nếu cần và dừng chờ nguồn dữ liệu thống nhất.",actionEn:"Review options (MB WC 10d / VPB REV 8d), record notes if needed, and wait for aligned source data.",validChoicesVi:"Chỉ xem so sánh và chờ xác nhận. Không có nút bỏ qua khóa hay sửa ngày nguồn từ giao diện.",validChoicesEn:"Read-only comparison while held. No UI bypass or source date override allowed.",outcomeVi:"Giữ trạng thái khóa phát hành; hiển thị ngày dữ liệu 25/12/2026; chưa đến hàng đợi Checker.",outcomeEn:"Stays locked; displays dataset date 25 Dec 2026; cannot enter Checker queue.",missingHintVi:"Bị khóa bởi xung đột ngày giữa dữ liệu và quy tắc cũ, ghi chú hay đổi gói không gỡ được khóa.",missingHintEn:"Locked by date conflict, notes or switching products cannot clear this block."}',
  'SME0009:{taskVi:"Xác nhận hạn chi 25/12/2026 (AP-SME0009-0037) và đối chiếu chứng từ nguồn trả.",taskEn:"Confirm the 25 Dec 2026 due date (AP-SME0009-0037) and verify repayment evidence.",whyVi:"Hồ sơ thị trường cần vốn mùa vụ 5,306 tỷ đồng; giải ngân MB WC 10 ngày hoặc VPBank REV 8 ngày đều kịp hạn 25/12/2026.",whyEn:"Seasonal market case needs VND 5.306bn; both MB WC (10d) and VPBank REV (8d) meet the 25 Dec 2026 deadline.",evidenceVi:"AP-SME0009-0037, lịch thanh toán nhà cung cấp và chứng từ nguồn trả cụ thể.",evidenceEn:"AP-SME0009-0037, supplier schedule and specific repayment evidence.",actionVi:"So sánh MB WC (10 ngày) và VPBank REV (8 ngày), hoàn tất kiểm tra hồ sơ rồi trình Kiểm soát viên duyệt.",actionEn:"Compare MB WC (10d) vs VPBank REV (8d), verify documents, then submit for Reviewer approval.",validChoicesVi:"MB WC (P-MB-WC, 100%) hoặc VPBank REV (P-VPB-REV, 100%). Đổi phương án cần ghi rõ lý do.",validChoicesEn:"MB WC (P-MB-WC, 100%) or VPBank REV (P-VPB-REV, 100%). Changing plan requires a written reason.",outcomeVi:"Sau khi Checker quyết định (Duyệt / Yêu cầu sửa / Từ chối), hồ sơ hoàn tất quy trình 4 mắt.",outcomeEn:"After Checker decision (Approve / Request changes / Reject), the 4-eyes review completes.",missingHintVi:"Cần tích đủ mục kiểm tra chứng từ và xác nhận nguồn trả trước khi gửi Checker.",missingHintEn:"Complete document checks and confirm repayment evidence before submitting to Checker."}',
);
r101Replace(
  "SME0009 samples repaymentBlocked",
  'SME0009:{scope:"market",repaymentBlocked:!0,',
  'SME0009:{scope:"market",repaymentBlocked:!1,',
);
r101Replace(
  "SME0009 Tour",
  '{tab:"report",durationMs:2500,headline:c("Dữ liệu ghi 25/12, quy tắc cũ kiểm tra 18/12","Data says 25 Dec; rule checks 18 Dec"),body:c("Hai mốc thời hạn chưa thống nhất nên chưa thể phát hành tư vấn phương án kịp hạn.","The two need dates conflict, so timely funding advice cannot be released yet."),metricLabel:c("Cần đối chiếu ngày","Date conflict"),metricValue:"25/12/2026 ↔ 18/12/2026",metricTone:"loss"},{tab:"report",durationMs:null,headline:c("Đối chiếu lịch trả và nguồn hoàn trả","Verify schedule and repayment source"),body:c("Làm rõ ngày trả AP-SME0009-0037 và chứng từ nguồn trả cụ thể trước khi cân nhắc vay. Hiện không có hành động gửi vay.","Clarify AP-SME0009-0037 dates and repayment evidence before borrowing. No loan request is available."),metricLabel:c("Hành động tiếp theo","Next step"),metricValue:c("Chưa phát hành · Đang khóa","Held · Locked")}',
  '{tab:"report",durationMs:2500,headline:c("Phương án đề xuất cho mùa cao điểm","Recommended seasonal option"),body:c("Hạn thanh toán theo dữ liệu là thứ Sáu 25/12/2026. Phương án MB WC (10 ngày giải ngân, 10,36%/năm) đáp ứng 100% nhu cầu kịp hạn.","Supplier payment is due Friday 25 Dec 2026. MB WC (10-day disbursement, 10.36%/yr) covers 100% of the gap on time."),metricLabel:c("Hạn cần vốn","Need date"),metricValue:"25/12/2026 · P-MB-WC"},{tab:"report",durationMs:null,headline:c("Xem giải thích AI và quyết định","Read AI summary and decide"),body:c("Đọc phần giải thích ngắn gọn từ AI, sau đó chọn Gửi nhu cầu vay mô phỏng hoặc Để sau.","Read the plain-language AI explanation, then choose Request financing or Not now."),metricLabel:c("Hành động tiếp theo","Next step"),metricValue:c("Sẵn sàng tham khảo · Không tự duyệt","Ready · Advisory only")}',
);
r101Replace(
  "SME0009 verifiedAdvice record",
  'em={status:"BLOCKED",caseId:"SME0009",planId:null,traceId:"SME0009/BLOCKED_DATE_CONFLICT",dataFingerprint:"7cc977d82ab13278567845a0",reviewVersion:null,approvedVersion:null,reviewDate:null,release:"blocked",requestLoan:!1,shortageVnd:null,makerId:null,checkerId:null,blockerReasonVi:"Hai mốc ngày cần vốn chưa thống nhất: dữ liệu ghi 25/12/2026 nhưng quy tắc cũ đang kiểm tra 18/12/2026. Chưa thể xác nhận phương án kịp hạn.",blockerReasonEn:"Capital-need dates conflict: data lists 25 Dec 2026 while legacy rule checks 18 Dec 2026. Cannot confirm timely disbursement.",nextStepsVi:"Đối chiếu lại lịch trả tiền hàng AP-SME0009-0037 và xác định chứng từ nguồn trả cụ thể (không chỉ dựa vào tuần 21 phục hồi).",nextStepsEn:"Reconcile supplier schedule AP-SME0009-0037 and confirm a specific repayment source (week 21 recovery alone is insufficient).",conflictDates:{data:"25/12/2026",legacyRule:"18/12/2026"}}',
  'em={status:"APPROVED",caseId:"SME0009",planId:"P-MB-WC",traceId:"SME0009/P-MB-WC",dataFingerprint:"7cc977d82ab13278567845a0",reviewVersion:2,approvedVersion:3,reviewDate:"2026-12-03",release:"eligible",requestLoan:!0,shortageVnd:0,makerId:"RM-01",checkerId:"Checker-02",fields:{optionLabelVi:"Vốn lưu động mùa vụ (MB WC) · Đề xuất chính",optionLabelEn:"Seasonal working capital (MB WC) · Primary option",reasonVi:"Hạn thanh toán nhà cung cấp AP-SME0009-0037 rơi vào thứ Sáu 25/12/2026. Phương án MB WC giải ngân dự kiến 10 ngày, đáp ứng 100% nhu cầu vốn mùa vụ 5,306 tỷ đồng.",reasonEn:"Supplier bill AP-SME0009-0037 is due Friday 25 Dec 2026. MB WC disburses in ~10 days and covers 100% of the VND 5.306bn seasonal need on time.",needVnd:5306e6,coverageVnd:5306e6,coveragePct:100,shortageVnd:0,ratePct:10.36,disbursementDays:10,costVnd:229195941,usageDays:124,repaymentSourceVi:"Dòng tiền bán hàng sau nhập hàng mùa vụ; số dư phục hồi mạnh từ tuần 21.",repaymentSourceEn:"Sales cash inflows after seasonal restocking; balance recovers strongly from week 21.",riskVi:"Cần xác nhận tiến độ tiêu thụ hàng tồn kho và lịch trả tiền hàng cụ thể trước khi ký hợp đồng vay.",riskEn:"Confirm inventory sell-through pace and supplier payment timing before finalizing any loan agreement.",conditionsVi:"Bổ sung tờ khai thuế và sao kê ngân hàng theo yêu cầu hồ sơ vay.",conditionsEn:"Provide tax filings and bank statements required for credit intake.",aiExplanationVi:"Bạn cần 5,306 tỷ đồng trước ngày 25/12/2026 để nhập hàng mùa cao điểm. Phương án vay vốn lưu động 10 ngày giúp bù đủ thiếu hụt với chi phí dự kiến 229,196 triệu đồng trong 124 ngày (chỉ là tư vấn tham khảo, không phải cam kết duyệt vay).",aiExplanationEn:"You need VND 5.306bn before 25 Dec 2026 for peak-season inventory. This 10-day working-capital option covers the full gap with an estimated cost of VND 229.196m over 124 days (advisory only, not a loan approval).",nextActionVi:"Xem giải thích AI, sau đó chọn Gửi nhu cầu vay mô phỏng hoặc Để sau.",nextActionEn:"Review the AI explanation, then choose Request financing or Not now."}}',
);
// Remove leftover string in ccR22English lookup map (post-R99 text)
r101Replace(
  "SME0009 ccR22English",
  '"Xung đột ngày cần vốn: dữ liệu 25/12/2026, quy tắc cũ 18/12/2026. Chờ hệ thống quy tắc xác nhận.":"Funding date conflict: dataset 25/12/2026, legacy rule 18/12/2026. Pending rule confirmation."',
  '"Hạn thanh toán nhà cung cấp AP-SME0009-0037: 25/12/2026 (thứ Sáu).":"Supplier bill AP-SME0009-0037 due date: 25 Dec 2026 (Friday)."',
);

// --- A2. Keep RM/Checker workflow stepper at 4 advisory steps across all 4 cases (drop steps 5-6) ---
r101Replace(
  "RM/Checker 4-step advisory track",
  '[g("Phân tích & AI","Analysis & AI"),g("RM xác minh","RM verification"),g("Kiểm duyệt","Review"),g("Phát hành","Release"),g("Gửi nhu cầu","Request"),g("Thẩm định","Appraisal")]',
  '[g("Phân tích & AI","Analysis & AI"),g("RM xác minh","RM verification"),g("Kiểm duyệt","Review"),g("Phát hành","Release")]',
);
// --- A3. Update Overview Hero copy to Option B (Fintech "Ngầu", Quyền lực) ---
r101Replace(
  "Overview Hero Phương án B",
  't.jsxs("h1",{children:[l("Khi nào cần vốn?","See cash gaps early.")," ",t.jsx("span",{children:l("Có nên vay thêm?","Know when not to borrow.")})]}),t.jsx("p",{children:l("CashCompass giúp doanh nghiệp nhỏ, hộ kinh doanh và chuyên viên ngân hàng cùng nhìn rõ dòng tiền 26 tuần, mô phỏng rủi ro, đối chiếu phương án không vay và kiểm soát tư vấn trước khi hành động.","CashCompass helps small businesses and banking teams share a clear 26-week forecast, test scenarios, weigh non-credit actions and govern advice before acting.")})',
  't.jsxs("h1",{children:[l("Đọc vị dòng tiền.","Decode your cashflow.")," ",t.jsx("span",{children:l("Làm chủ quyết định vốn.","Own every capital decision.")})]}),t.jsx("p",{children:l("Từ bức tranh dòng tiền 26 tuần đến phương án tài trợ tối ưu, CashCompass giúp doanh nghiệp và ngân hàng thấy trước rủi ro, đối chiếu chi phí thực và hành động có kiểm soát.","From a 26-week liquidity radar to optimal financing paths, CashCompass empowers SMEs and bankers to foresee gaps, compare true costs, and act with human-verified control.")})',
);
// --- A3b. Remove slash in "Chủ doanh nghiệp / HKD" ---
r101Replace(
  "Remove slash in Chủ doanh nghiệp / HKD",
  'l("Chủ doanh nghiệp / HKD","Business owners / HKD")',
  'l("Chủ doanh nghiệp HKD","Business owners / HKD")',
);
// --- A4. Remove (7 parts)/(7 ý) suffix from Verification guide title ---
r101Replace(
  "Verification guide title without (7 parts)",
  'h("Hướng dẫn & căn cứ xác minh (7 ý)","Verification guide & evidence (7 parts)")',
  'h("Hướng dẫn & căn cứ xác minh","Verification guide & evidence")',
);
// --- A5. Try page QR (thick dark-green border, 2-button height) beside stacked Open mobile view + Reset ---
r101Replace(
  "Try page QR & remove sample-data note",
  't.jsxs("div",{className:"sim-actions",children:[t.jsxs("a",{className:"button",href:"#/owner/SME1091?tab=try&delay="+(u?(c?0:3)+u:0),children:[l("Mở trên điện thoại","Open mobile view"),t.jsx(Yt,{})]}),t.jsxs("button",{className:"clear",onClick:()=>{o(!1),m(0)},children:[t.jsx(Pt,{}),l("Đặt lại","Reset")]})]}),t.jsx("small",{children:l("Dữ liệu giả lập ngày 03/12/2026. Mở giao diện điện thoại để thử bổ sung vốn.","Sample data · 3 Dec 2026. Try adding owner funds in the mobile view.")})',
  `t.jsxs("div",{className:"sim-actions cc-try-actions",children:[t.jsxs("div",{className:"cc-try-btn-stack",children:[t.jsxs("a",{className:"button",href:"#/owner/SME1091?tab=try&delay="+(u?(c?0:3)+u:0),children:[l("Mở trên điện thoại","Open mobile view"),t.jsx(Yt,{})]}),t.jsxs("button",{className:"clear",onClick:()=>{o(!1),m(0)},children:[t.jsx(Pt,{}),l("Đặt lại","Reset")]})]}),t.jsx("div",{className:"cc-try-qr",children:t.jsx("img",{src:${JSON.stringify(MOBILE_QR_DATA_URI)},alt:l("Mã QR mở bản di động","QR code for mobile view")})})]})`,
);
// --- A6. Forecast SME switch: synchronous mock fallback, keep section mounted, content-only fade ---
r101Replace(
  "Forecast synchronous mock fallback (no unmount flash)",
  "L.useEffect(()=>{if(q(null),J(null),!!U){q(Du(U,O));return}},[U,O,w,ee]);const B=(de==null?void 0:de.role)===O&&de.sme_id===U?de:null,",
  "L.useEffect(()=>{if(J(null),!!U){q(Du(U,O));return}},[U,O,w,ee]);const B=(de==null?void 0:de.role)===O&&de.sme_id===U?de:(U?Du(U,O):null),",
);
r101Replace(
  "Forecast keep section mounted across SME switch",
  '(",f(H.anomalyDisclaimerVi,H.anomalyDisclaimerEn),")"]})]})]})]})]},E)]})},U+O+S)]})}',
  '(",f(H.anomalyDisclaimerVi,H.anomalyDisclaimerEn),")"]})]})]})]})]},E)]})},O+S)]})}',
);
r101Replace(
  "Forecast SME switch content-only fade",
  "if(same&&main.classList.contains('forecast-page')&&old.hash.split('/').slice(0,3).join('/')===hash.split('/').slice(0,3).join('/')){",
  "if(same&&main.classList.contains('forecast-page')&&old.hash.split('/').slice(0,3).join('/')===hash.split('/').slice(0,3).join('/')){if(old.hash!==hash){main.classList.remove('cc-r101-cell-fade');void main.offsetWidth;main.classList.add('cc-r101-cell-fade');return;}",
);
// --- A7. Forecast page: move View options / Rank and verify CTA onto the SME tabs row ---
r101Replace(
  "Forecast CTA aligned with SME tabs row",
  't.jsx("h1",{children:f("Dự báo dòng tiền","Cash flow forecast")})]}),t.jsxs("div",{className:"row",style:{gap:10,flexWrap:"wrap",alignItems:"flex-end"},children:[!E&&O==="rm"?t.jsxs("button",{type:"button",className:"button",onClick:()=>te("/compare"),children:[f("Xem phương án","View options")," →"]}):t.jsxs("a",{className:"button",href:"#"+m+"/advice/"+U,children:[f("Xếp hạng và xác minh","Rank and verify")," ↗"]})]})]}),y?t.jsx(Ep,{id:U,data:B,sim:E==="/sim",exit:()=>{A(!1),te(E,!1)},reset:()=>{C(oe=>oe+1),te("")}}):t.jsx("div",{className:"tabs","aria-label":f("Hồ sơ mẫu","Sample cases"),children:ae.map(oe=>t.jsx("button",{"aria-pressed":oe.sme_id===U,onClick:()=>{window.history.replaceState(null,"","#"+m+"/forecast/"+oe.sme_id+E),Y(oe.sme_id)},children:oe.sme_id},oe.sme_id))})',
  't.jsx("h1",{children:f("Dự báo dòng tiền","Cash flow forecast")})]})]}),y?t.jsx(Ep,{id:U,data:B,sim:E==="/sim",exit:()=>{A(!1),te(E,!1)},reset:()=>{C(oe=>oe+1),te("")}}):t.jsxs("div",{className:"cc-forecast-tabs-bar",children:[t.jsx("div",{className:"tabs","aria-label":f("Hồ sơ mẫu","Sample cases"),children:ae.map(oe=>t.jsx("button",{"aria-pressed":oe.sme_id===U,onClick:()=>{window.history.replaceState(null,"","#"+m+"/forecast/"+oe.sme_id+E),Y(oe.sme_id)},children:oe.sme_id},oe.sme_id))}),t.jsx("div",{className:"cc-forecast-tabs-cta",children:!E&&O==="rm"?t.jsxs("button",{type:"button",className:"button",onClick:()=>te("/compare"),children:[f("Xem phương án","View options")," →"]}):t.jsxs("a",{className:"button",href:"#"+m+"/advice/"+U,children:[f("Xếp hạng và xác minh","Rank and verify")," ↗"]})})]})',
);
// --- A8. Smooth Funding options / Review SME switch (no scroll jump, no card bounce) ---
r101Replace(
  "RM case switch keep scroll position",
  'const sameLinked=old!==f&&/^#\\/linked\\/(advice|review)\\/SME\\d+$/.test(f)&&old.split("/").slice(0,3).join("/")===f.split("/").slice(0,3).join("/")',
  'const sameLinked=old!==f&&/^#\\/(?:linked\\/)?(advice|review)\\/SME\\d+$/i.test(f)&&/^#\\/(?:linked\\/)?(advice|review)\\/SME\\d+$/i.test(old)&&old.replace(/\\/SME\\d+$/i,"")===f.replace(/\\/SME\\d+$/i,"")',
);
r101Replace(
  "RM case switch content-only fade",
  "if(old&&old.hash!==hash&&main.classList.contains('rm-case')&&/^#\\/linked\\/(advice|review)\\/SME\\d+$/.test(hash)&&old.hash.split('/').slice(0,3).join('/')===hash.split('/').slice(0,3).join('/'))return;",
  "if(old&&old.hash!==hash&&main.classList.contains('rm-case')&&/^#\\/(?:linked\\/)?(advice|review)\\/SME\\d+$/i.test(hash)&&/^#\\/(?:linked\\/)?(advice|review)\\/SME\\d+$/i.test(old.hash)){main.classList.remove('cc-r101-rm-fade');void main.offsetWidth;main.classList.add('cc-r101-rm-fade');return;}",
);
r101Replace(
  "RM switch tabs no click scale bounce",
  "main.rm-case:has(>.wf-session-linked) .rm-switch, main.rm-case .wf-roles",
  "main.rm-case .rm-switch, main.rm-case .wf-roles",
);

// --- B. Stateless SME AI extraBody support in __ccLive.chat ---
r101Replace(
  "__ccLive.chat signature",
  "const chat = async (smeId, message, persona, role, fallbackFn) => {",
  "const chat = async (smeId, message, persona, role, fallbackFn, extraBody) => {",
);
r101Replace(
  "__ccLive.chat body extraBody",
  'body: JSON.stringify({ role: safeRole, persona, message, lang: isEn() ? "en" : "vi" })',
  'body: JSON.stringify(Object.assign({ role: safeRole, persona, message, lang: isEn() ? "en" : "vi" }, extraBody && typeof extraBody === "object" ? extraBody : {}))',
);

// --- D. JetBrains Mono + R101 CSS & JS (R89/R102 back-zone kept from main) ---
const r101HeadFont = `<link id="cashcompass-r101-jetbrains-mono" rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap">`;
if (html.includes("</head>")) {
  html = html.replace("</head>", `${r101HeadFont}</head>`);
}

const r101Layer = `<style id="cashcompass-r101-style">
/* Theme Kit v1.0 token alignment */
:root {
  --red: #C8102E;
  --gold: #C99A2E;
  --border: #DCE5E0;
  --soft: #F2FAF6;
  --wash: #E3F5EC;
  --muted: #64748B;
}
.cc-mono, code, pre {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace !important;
}
/* Strict 2-track decoupling: hide Linked Demo row & links */
.rg-linked-row,
a[href*="#/linked/"] {
  display: none !important;
}
/* Flush footer & clean RM/Checker layout (no extra scroll band below footer) */
:root #root > main#overview {
  padding-bottom: 0 !important;
}
:root #root > main.rm-case {
  padding-bottom: 28px !important;
}
:root #root > footer.wrap.r55-footer {
  margin-bottom: 0 !important;
}
/* Hide removed step guide, top Forecast/RM links bar, audit/ledger, Gate C2, tier notes, status pill & sidebar Portfolio link */
#cc-r101-step-guide,
#cc-r101-footer,
:root #root main.rm-case .rm-links,
:root #root .wf-heading > span[role="status"],
:root #root .wf-heading span[role="status"],
:root #root .forecast-page .mode-switch .rail-links > a[href="#/rm"],
#cc-live-audit-card,
#root main.rm-case .ledger,
#cc-r101-c2-note,
#cc-r101-tier-note {
  display: none !important;
}
/* Forecast SME switch: keep frames completely still, fade only inner cell content */
@keyframes cc-cell-content-fade {
  from { opacity: 0.22; }
  to { opacity: 1; }
}
.forecast-page.cc-r101-cell-fade .case-panel > h2,
.forecast-page.cc-r101-cell-fade .metrics > * > *,
.forecast-page.cc-r101-cell-fade .card > *,
.forecast-page.cc-r101-cell-fade .rail-id strong {
  animation: cc-cell-content-fade 240ms ease-out both;
}
.forecast-page .case-panel {
  animation: none !important;
}
/* Compare hero: keep product code inline on 1 line and center advice CTA below */
:root #root .forecast-page .r37-compare .r37-hero-title {
  display: flex !important;
  flex-direction: column !important;
  align-items: stretch !important;
  gap: 14px !important;
}
:root #root .forecast-page .r37-compare .r37-hero-title h2 {
  flex: none !important;
  width: 100% !important;
  max-width: none !important;
  text-align: left !important;
  font-size: clamp(19px, 1.9vw, 26px) !important;
  line-height: 1.28 !important;
}
:root #root .forecast-page .r37-compare .r38-headline-text,
:root #root .forecast-page .r37-compare .r38-product-code {
  display: inline !important;
  margin-top: 0 !important;
  line-height: inherit !important;
  font-size: inherit !important;
}
:root #root .forecast-page .r37-compare .r38-product-code {
  white-space: nowrap !important;
}
:root #root .forecast-page .r37-compare .r37-hero-title > .r37-advice-link {
  align-self: center !important;
  justify-self: center !important;
  margin-inline: auto !important;
  width: fit-content !important;
}
/* Forecast page: align View options / Rank and verify CTA on same row as SME tabs */
:root #root .forecast-page .cc-forecast-tabs-bar {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  gap: 12px !important;
  flex-wrap: wrap !important;
  margin-bottom: 16px !important;
}
:root #root .forecast-page .cc-forecast-tabs-bar > .tabs {
  margin: 0 !important;
}
:root #root .forecast-page .cc-forecast-tabs-cta {
  display: flex !important;
  align-items: center !important;
  flex: none !important;
}
/* Overview dark story card: center Start guided tour & View cash flow buttons */
:root #root .cpStoryActions {
  justify-content: center !important;
  width: 100% !important;
}
/* Support AI Assistant light-mode liquid glass background + crisp pure white chat bubbles */
:root:not([data-theme=dark]) #cc-support-bot #cc-bot-panel {
  background: linear-gradient(155deg, rgba(224, 245, 233, 0.78), rgba(238, 250, 243, 0.70)) !important;
  backdrop-filter: blur(26px) saturate(1.5) !important;
  -webkit-backdrop-filter: blur(26px) saturate(1.5) !important;
  border: 1px solid rgba(255, 255, 255, 0.72) !important;
  box-shadow: 0 22px 50px -16px rgba(13, 52, 32, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.78) !important;
}
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-body,
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-quick,
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-form {
  background: transparent !important;
}
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-msg.bot {
  background: #ffffff !important;
  border: 1px solid rgba(23, 96, 58, 0.14) !important;
  box-shadow: 0 4px 14px -10px rgba(13, 52, 32, 0.22) !important;
}
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-chip,
:root:not([data-theme=dark]) #cc-support-bot .cc-bot-form input {
  background: rgba(255, 255, 255, 0.92) !important;
}
/* Tidy spacing on RM/Checker case view after removing ledger/audit blocks */
:root #root main.rm-case .wf {
  margin-bottom: 0 !important;
}
/* Funding options / Review: keep card frames completely steady on SME switch; smooth content-only fade */
:root #root main.rm-case .wf-box,
:root #root main.rm-case .card,
:root #root main.rm-case .r34-release-details,
:root #root main.rm-case .wf-guide-box {
  animation: none !important;
}
.rm-case.cc-r101-rm-fade .rm-id > *,
.rm-case.cc-r101-rm-fade .wf-box > *,
.rm-case.cc-r101-rm-fade .advice-grid .card > * {
  animation: cc-cell-content-fade 220ms ease-out both !important;
}
/* Align the 3 lines above Funding options (kicker, title, SME switcher) optically flush with Funding options h1 */
:root #root main.rm-case .rm-id,
:root #root main.rm-case .rm-id small,
:root #root main.rm-case .wf-heading {
  margin-left: 0 !important;
  padding-left: 0 !important;
}
:root #root main.rm-case .rm-id h2 {
  margin-left: -0.04em !important;
  padding-left: 0 !important;
}
:root #root main.rm-case .wf-heading h1 {
  margin-left: -0.06em !important;
  padding-left: 0 !important;
}
:root #root main.rm-case .rm-switch {
  padding: 12px 0 8px !important;
  margin-top: 2px !important;
  margin-bottom: 10px !important;
}
@media (min-width: 761px) {
  :root #root main.rm-case .rm-switch {
    margin-left: -15px !important;
  }
}
@media (max-width: 760px) {
  :root #root main.rm-case .rm-switch {
    margin-left: 0 !important;
  }
}
:root #root main.rm-case .wf-heading {
  margin-top: 8px !important;
}
:root #root main.rm-case #case-checks {
  margin-top: 24px !important;
}
/* Larger, cleaner Verification guide title (no "(7 parts)") */
:root #root main.rm-case .wf .wf-guide-sum {
  font-size: clamp(20px, 2vw, 24px) !important;
  font-weight: 800 !important;
  letter-spacing: -0.025em !important;
  line-height: 1.3 !important;
}
/* Try page balanced vertical alignment & mobile QR next to Open mobile view */
:root #root > main.cc-try {
  padding-bottom: 32px !important;
}
:root #root > main.cc-try > #try {
  padding-bottom: clamp(24px, 3vw, 48px) !important;
  margin-bottom: 0 !important;
}
:root #root main.cc-try #try > .kicker {
  padding-inline: 0 !important;
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  margin-left: 0 !important;
}
:root #root main.cc-try #try > h1,
:root #root main.cc-try #try .sim-controls,
:root #root main.cc-try #try .sim-controls > p:not(.sim-hint),
:root #root main.cc-try #try .sim-controls fieldset,
:root #root main.cc-try #try .sim-controls legend {
  margin-left: 0 !important;
  padding-left: 0 !important;
}
:root #root .try h1 {
  margin: 10px 0 20px !important;
}
:root #root .try .sim-layout {
  align-items: start !important;
}
:root #root .try .sim-controls {
  padding-top: 2px !important;
}
:root #root .try .sim-actions {
  display: flex !important;
  align-items: stretch !important;
  justify-content: center !important;
  width: 100% !important;
  gap: 14px !important;
  flex-wrap: nowrap !important;
}
.cc-try-btn-stack {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
  min-width: 196px;
}
.cc-try-btn-stack > .button,
.cc-try-btn-stack > .clear {
  width: 100% !important;
  height: 46px !important;
  justify-content: center !important;
  margin: 0 !important;
  box-sizing: border-box !important;
}
:root:not([data-theme=dark]) .cc-try-btn-stack > .clear,
.cc-try-btn-stack > .clear {
  background: #daf3e5 !important;
  border: 1px solid #96d1b1 !important;
  color: #145333 !important;
  border-radius: 999px !important;
  text-decoration: none !important;
}
:root:not([data-theme=dark]) .cc-try-btn-stack > .clear:hover,
.cc-try-btn-stack > .clear:hover {
  background: #c6ebd7 !important;
  border-color: #6bb98d !important;
  text-decoration: none !important;
}
:root[data-theme=dark] .cc-try-btn-stack > .clear {
  background: rgba(116, 226, 171, 0.16) !important;
  border: 1px solid rgba(116, 226, 171, 0.42) !important;
  color: #c5f6dc !important;
  border-radius: 999px !important;
  text-decoration: none !important;
}
:root[data-theme=dark] .cc-try-btn-stack > .clear:hover {
  background: rgba(116, 226, 171, 0.24) !important;
}
.cc-try-qr {
  width: 102px;
  height: 102px;
  padding: 6px;
  background: #ffffff;
  border-radius: 16px;
  border: 4px solid #17603a;
  box-shadow: 0 10px 24px -12px rgba(15, 64, 38, .42);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  box-sizing: border-box;
}
.cc-try-qr img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  border-radius: 6px;
}
/* Polished bottom "Back to review ↑" / "Back to verification ↑" button spacing & pill style */
:root #root main.rm-case a.back[data-cc-bottom-back="1"] {
  display: inline-flex !important;
  align-items: center !important;
  gap: 8px !important;
  margin-top: 28px !important;
  margin-bottom: 8px !important;
  padding: 10px 18px !important;
  border-radius: 999px !important;
  font-size: 13.5px !important;
  font-weight: 700 !important;
  line-height: 1.2 !important;
  background: rgba(23, 96, 58, .08) !important;
  border: 1px solid rgba(23, 96, 58, .24) !important;
  color: #17603a !important;
  text-decoration: none !important;
  box-shadow: 0 6px 18px -12px rgba(15, 64, 38, .35) !important;
  transition: transform .2s ease, background-color .2s ease, border-color .2s ease !important;
}
:root #root main.rm-case a.back[data-cc-bottom-back="1"]:hover {
  background: rgba(23, 96, 58, .14) !important;
  transform: translateY(-1px) !important;
}
:root[data-theme=dark] #root main.rm-case a.back[data-cc-bottom-back="1"] {
  background: rgba(120, 209, 142, .12) !important;
  border-color: rgba(120, 209, 142, .32) !important;
  color: #a6f0ba !important;
}
:root[data-theme=dark] #root main.rm-case a.back[data-cc-bottom-back="1"]:hover {
  background: rgba(120, 209, 142, .20) !important;
}
/* Inline SME AI Explanation Card (unlocked Advice tab only) */
#cc-r101-sme-ai {
  margin-top: 14px;
  padding: 13px 14px;
  border-radius: 14px;
  border: 1px solid #009B4D;
  background: linear-gradient(180deg, #F2FAF6 0%, #FFFFFF 100%);
  color: #0F172A;
}
:root[data-theme=dark] #cc-r101-sme-ai {
  background: linear-gradient(180deg, rgba(20,54,37,.95) 0%, rgba(15,38,26,.95) 100%);
  color: #ecf8f1;
}
#cc-r101-sme-ai .cc-sai-head {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 8px;
}
#cc-r101-sme-ai .cc-sai-head b { font-size: 13px; color: #063729; }
:root[data-theme=dark] #cc-r101-sme-ai .cc-sai-head b { color: #8de6a6; }
#cc-r101-sme-ai .cc-sai-safety {
  display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 8px;
}
#cc-r101-sme-ai .cc-sai-pill {
  font-size: 10.5px; font-weight: 600; padding: 2px 7px; border-radius: 999px;
  background: #E3F5EC; color: #063729; border: 1px solid #CBE7D8;
}
#cc-r101-sme-ai .cc-sai-chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0; }
#cc-r101-sme-ai .cc-sai-chips button {
  border: 1px solid #009B4D; background: #FFFFFF; color: #063729; border-radius: 999px;
  padding: 5px 10px; font-size: 11.5px; font-weight: 600; cursor: pointer;
}
#cc-r101-sme-ai .cc-sai-chips button:hover { background: #E3F5EC; }
#cc-r101-sme-ai .cc-sai-answer {
  font-size: 12.5px; line-height: 1.5; padding: 9px 11px; border-radius: 10px;
  background: #FFFFFF; border: 1px solid #DCE5E0; white-space: pre-wrap; color: #0F172A;
}
:root[data-theme=dark] #cc-r101-sme-ai .cc-sai-answer { background: #0f261a; border-color: rgba(120,209,142,.24); color: #e8f5ee; }
/* Symmetric Not now & Mark plan reviewed buttons */
.cc-r101-alt-actions {
  display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px;
}
.cc-r101-not-now-btn {
  border: 1px solid #DCE5E0 !important; background: #FFFFFF !important; color: #0F172A !important;
  border-radius: 10px !important; padding: 8px 14px !important; font-size: 13px !important; font-weight: 600 !important;
}
.cc-r101-review-btn {
  border: 0 !important; background: #063729 !important; color: #FFFFFF !important;
  border-radius: 10px !important; padding: 9px 16px !important; font-size: 13px !important; font-weight: 700 !important;
}
.cc-r101-reasons {
  display: flex; gap: 5px; flex-wrap: wrap; margin-top: 8px; width: 100%;
}
.cc-r101-reasons button {
  font-size: 11.5px; padding: 4px 9px; border-radius: 999px;
  border: 1px solid #DCE5E0; background: #F2FAF6; color: #063729; cursor: pointer;
}
/* Crimson R-19 Override Banner on SME0007 Compare */
#cc-r101-r19-banner {
  background: #FEF2F4;
  border: 1px solid #F7C7CF;
  border-left: 4px solid #C8102E;
  border-radius: 12px;
  padding: 12px 14px;
  margin-bottom: 12px;
  color: #0F172A;
}
#cc-r101-r19-banner b { color: #C8102E; font-size: 12.5px; display: block; margin-bottom: 4px; }
#cc-r101-r19-banner p { margin: 0; font-size: 13px; line-height: 1.45; }
/* Mint highlight after 1-step What-If auto-populate */
.cc-r101-autofilled {
  border: 1.5px solid #009B4D !important;
  background: #F2FAF6 !important;
  transition: background .25s ease, border-color .25s ease;
}
#cc-r101-undo-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  margin-top: 8px; padding: 6px 10px; border-radius: 9px;
  background: #E3F5EC; border: 1px solid #B5DEC7; color: #063729; font-size: 12px;
}
#cc-r101-undo-bar button {
  border: 1px solid #063729; background: #FFFFFF; color: #063729; border-radius: 8px;
  padding: 3px 9px; font-size: 11.5px; font-weight: 700; cursor: pointer;
}
/* Gate C2 note hidden by cleanup */
/* Inline Checker decision summary badge inside .wf-review */
#cc-r101-checker-inline-result {
  margin: 8px 0 12px;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.45;
  border: 1px solid #DCE5E0;
}
#cc-r101-checker-inline-result.ok { background: #E3F5EC; border-left: 4px solid #009B4D; color: #063729; }
#cc-r101-checker-inline-result.warn { background: #FDF8EC; border-left: 4px solid #C99A2E; color: #5C4308; }
#cc-r101-checker-inline-result.red { background: #FEF2F4; border-left: 4px solid #C8102E; color: #7A0B1D; }
#cc-r101-checker-inline-result strong { display: block; margin-bottom: 3px; }
</style>
<script id="cashcompass-r101-script">
(() => {
  const isEn = () => document.documentElement.lang === "en";
  const tr = (vi, en) => (isEn() ? en : vi);
  const caseIdFromHash = () => {
    const m = /(SME\\d{4})/i.exec(location.hash || "");
    return m ? m[1].toUpperCase() : "SME1091";
  };

  // 1) Strict 2-track decoupling: redirect any #/linked/* URL cleanly to #/demo (MUST fire hashchange!)
  const enforceDecoupledRoute = () => {
    if (/^#\\/linked\\//i.test(location.hash || "")) {
      location.hash = "#/demo";
    }
  };

  // 2) Cleanup removed overlay bars (step guide & bottom footer bar)
  const cleanupRemovedChrome = () => {
    document.getElementById("cc-r101-step-guide")?.remove();
    document.getElementById("cc-r101-footer")?.remove();
    document.getElementById("cc-r101-c2-note")?.remove();
    document.getElementById("cc-r101-tier-note")?.remove();
    document.getElementById("cc-live-audit-card")?.remove();
  };

  // 4) Crimson R-19 Override Banner on SME0007 Compare tab
  const ensureR19Banner = () => {
    const h = (location.hash || "").split("?")[0];
    const old = document.getElementById("cc-r101-r19-banner");
    if (!/^#\\/forecast\\/SME0007\\/compare/i.test(h)) {
      old?.remove();
      return;
    }
    const headings = [...document.querySelectorAll("#root main h2")];
    const eligH2 = headings.find((el) => /Eligible products|Sản phẩm đáp ứng điều kiện/i.test(el.textContent || ""));
    if (!eligH2) return;
    const card = eligH2.closest("article, section");
    if (!card) return;
    if (old && old.parentElement === card) return;
    const banner = document.createElement("div");
    banner.id = "cc-r101-r19-banner";
    banner.setAttribute("role", "alert");
    banner.innerHTML =
      "<b>" + tr("R-19 ÁP DỤNG · KHÔNG NÊN VAY", "R-19 OVERRIDE · NON-CREDIT PLAN") + "</b>" +
      "<p>" + tr(
        "Doanh nghiệp đang lỗ vận hành kéo dài (biên gộp 15,24% < chi phí vận hành 25,14%). Các sản phẩm đủ điều kiện lý thuyết bên dưới KHÔNG được đề xuất — ưu tiên thu nợ quá hạn và rà soát chi phí.",
        "Operating losses persist (gross margin 15.24% < OpEx 25.14%). Theoretically eligible products below are suppressed — prioritize overdue collections and cost review.",
      ) + "</p>";
    card.prepend(banner);
    if (!eligH2.dataset.ccR19Renamed) {
      eligH2.dataset.ccR19Renamed = "1";
      eligH2.textContent = tr("Đủ điều kiện lý thuyết (không đề xuất theo R-19)", "Theoretical eligibility only (Not recommended under R-19)");
    }
  };

  // 5) SME Inline AI Explanation Card + instant clear on withdrawal + Not now / Mark plan reviewed
  const lastSmeAdviceState = new Map();
  const clearSmePhoneAi = (phone) => {
    phone.querySelectorAll(".cc-owner-ai-body").forEach((b) => { b.innerHTML = ""; });
    const sheet = phone.querySelector(".cc-owner-ai-sheet");
    if (sheet) sheet.hidden = true;
  };
  const fallbackSmeExplain = (smeId, kind) => {
    const map = {
      SME0009: {
        short: tr("Bạn cần 5,306 tỷ đồng trước thứ Sáu 25/12/2026 để nhập hàng mùa cao điểm. Phương án vay vốn lưu động 10 ngày giúp bù đủ thiếu hụt (chỉ tư vấn tham khảo, không phải cam kết duyệt vay).", "You need VND 5.306bn before Friday 25 Dec 2026 for peak-season stock. This 10-day working-capital option covers the full gap (advisory only, not a loan approval)."),
        cost: tr("Chi phí dự kiến khoảng 229,196 triệu đồng trong 124 ngày (10,36%/năm). Nguồn trả dự kiến từ dòng tiền bán hàng sau mùa vụ, hồi phục rõ từ tuần 21.", "Estimated cost is ~VND 229.196m over 124 days (10.36%/yr). Repaid from seasonal sales inflows recovering strongly from week 21."),
        alt: tr("Bạn có thể thương lượng kéo giãn hạn trả nhà cung cấp AP-SME0009-0037 hoặc thu hồi sớm công nợ phải thu để giảm số tiền cần vay.", "You can negotiate an extension on supplier bill AP-SME0009-0037 or accelerate receivables to reduce the borrowing amount."),
      },
      SME1091: {
        short: tr("Bạn cần 4,035 tỷ đồng (đáy tuần 4, hạn 19/12/2026). Bao thanh toán giúp ứng vốn sớm trên hóa đơn AR-SME1091-0061 (5,519 tỷ đồng).", "You need VND 4.035bn (week 4 trough, due 19 Dec 2026). Factoring advances cash against invoice AR-SME1091-0061 (VND 5.519bn)."),
        cost: tr("Chi phí bao thanh toán dự kiến 97,923 triệu đồng trong 54 ngày. Nguồn trả là khoản thu AR-SME1091-0061 khi bên mua thanh toán ngày 11/02/2027.", "Estimated factoring cost is VND 97.923m over 54 days, repaid when buyer settles AR-SME1091-0061 on 11 Feb 2027."),
        alt: tr("Nếu bên mua đồng ý trả sớm với chiết khấu 1,5%, chi phí chỉ 82,785 triệu đồng — tiết kiệm khoảng 15,138 triệu đồng so với bao thanh toán. Không dùng cả hai cách cho cùng một hóa đơn.", "If the buyer agrees to a 1.5% early-payment discount, cost is VND 82.785m — saving ~VND 15.138m vs factoring. Never combine both on the same invoice."),
      },
      SME0007: {
        short: tr("Khuyến nghị KHÔNG VAY vì biên lợi nhuận gộp (15,24%) thấp hơn chi phí vận hành (25,14%). Vay thêm sẽ làm áp lực tiền mặt nặng hơn ở tuần 26.", "Recommendation: DO NOT BORROW because gross margin (15.24%) trails operating costs (25.14%). Borrowing worsens week 26 cash flow."),
        cost: tr("Nếu vay giả định 3,349 tỷ đồng, chi phí lãi dự kiến thêm khoảng 173,203 triệu đồng nhưng không giải quyết được lỗ vận hành.", "A hypothetical VND 3.349bn loan adds ~VND 173.203m in interest without fixing operating losses."),
        alt: tr("Tập trung đôn đốc 192,864 triệu đồng công nợ quá hạn, rà soát lại giá bán/cước và cắt giảm chi phí cố định trước khi đánh giá lại.", "Focus on collecting VND 192.864m overdue receivables, reviewing pricing, and cutting fixed costs before reassessing."),
      },
      SME1338: {
        short: tr("Hóa đơn 383,94 triệu đồng đến hạn thứ Bảy 05/12/2026 (chỉ còn 1 ngày làm việc). Chưa đủ căn cứ nguồn trả (hở 320,745 triệu đồng) và còn thiếu hồ sơ HKD/CIC.", "Bill of VND 383.94m is due Saturday 05 Dec 2026 (only 1 business day left). Repayment remains uncovered (VND 320.745m gap) and HKD/CIC paperwork is missing."),
        cost: tr("Ứng viên thấu chi 368 triệu đồng có lãi tham khảo 20,4%/năm (~4,731 triệu đồng trong 23 ngày) nhưng chưa thể đề xuất vay khi chưa xác minh nguồn trả.", "Candidate overdraft (VND 368m) is 20.4%/yr (~VND 4.731m for 23 days), but borrowing cannot be recommended without verified repayment."),
        alt: tr("Hãy thử kịch bản gia hạn nhà cung cấp thêm 15 ngày (trong tab Giả định) — nhu cầu giảm từ 368 xuống 352 triệu đồng và lùi đáy thiếu hụt từ tuần 1 sang tuần 3.", "Test a 15-day supplier extension in What-if — need drops from VND 368m to VND 352m and shortfall shifts from week 1 to week 3."),
      },
    };
    return (map[smeId] || map.SME1091)[kind] || (map[smeId] || map.SME1091).short;
  };

  const ensureOwnerEnhancements = () => {
    const phone = document.querySelector("#root .owner.cc-mobile");
    if (!phone) return;
    const smeId = caseIdFromHash();
    const reportCard = phone.querySelector(".card.owner-report");
    if (!reportCard) return;
    const isUnlocked = Boolean(
      reportCard.querySelector(".cc-advice-tags, .cc-advice-grid, .cc-ai-summary, .cc-next-action"),
    );
    const isLocked = !isUnlocked;
    const prevUnlocked = lastSmeAdviceState.get(smeId);
    lastSmeAdviceState.set(smeId, isUnlocked);

    if (isLocked) {
      document.getElementById("cc-r101-sme-ai")?.remove();
      document.getElementById("cc-r101-alt-wrap")?.remove();
      if (prevUnlocked === true) clearSmePhoneAi(phone);
      return;
    }

    // Mount Inline CashCompass AI Explanation Card inside unlocked Advice tab
    let aiCard = document.getElementById("cc-r101-sme-ai");
    if (!aiCard || !reportCard.contains(aiCard)) {
      aiCard?.remove();
      aiCard = document.createElement("section");
      aiCard.id = "cc-r101-sme-ai";
      aiCard.setAttribute("aria-label", tr("Giải thích AI", "AI Explanation"));
      const anchor = reportCard.querySelector(".owner-doc");
      if (anchor) anchor.insertAdjacentElement("beforebegin", aiCard);
      else reportCard.insertAdjacentElement("beforeend", aiCard);
    }
    const langTag = isEn() ? "en" : "vi";
    if (aiCard.dataset.ccCase !== smeId || aiCard.dataset.ccLang !== langTag) {
      aiCard.dataset.ccCase = smeId;
      aiCard.dataset.ccLang = langTag;
      aiCard.innerHTML =
        '<div class="cc-sai-head"><b>✦ ' + tr("CashCompass AI · Giải thích dễ hiểu", "CashCompass AI · Plain-language explanation") + '</b></div>' +
        '<div class="cc-sai-safety">' +
          '<span class="cc-sai-pill">' + tr("✓ Che PII", "✓ PII masked") + '</span>' +
          '<span class="cc-sai-pill">' + tr("✓ Số liệu đối chiếu tất định", "✓ Numbers verified") + '</span>' +
          '<span class="cc-sai-pill">' + tr("✓ Có trích dẫn", "✓ Citations") + '</span>' +
          '<span class="cc-sai-pill">' + tr("Sandbox tham khảo · Tách biệt tư vấn phát hành (§6.4)", "Stateless sandbox · Separate from released advice (§6.4)") + '</span>' +
        '</div>' +
        '<div class="cc-sai-chips">' +
          '<button type="button" data-kind="short">' + tr("Giải thích ngắn gọn phương án này", "Explain this option simply") + '</button>' +
          '<button type="button" data-kind="cost">' + tr("Chi phí & nguồn trả nợ ra sao?", "Cost & repayment source?") + '</button>' +
          '<button type="button" data-kind="alt">' + tr("Có cách nào không cần vay?", "Any non-credit alternative?") + '</button>' +
        '</div>' +
        '<div class="cc-sai-answer">' + fallbackSmeExplain(smeId, "short") + '</div>';
      const ansEl = aiCard.querySelector(".cc-sai-answer");
      aiCard.querySelectorAll(".cc-sai-chips button").forEach((chip) => {
        chip.addEventListener("click", async () => {
          const kind = chip.dataset.kind || "short";
          const q = chip.textContent || "";
          ansEl.textContent = tr("Đang phân tích dữ liệu đã đối chiếu…", "Analyzing verified figures…");
          const fb = fallbackSmeExplain(smeId, kind);
          try {
            if (window.__ccLive && typeof window.__ccLive.chat === "function") {
              const res = await window.__ccLive.chat(
                smeId,
                q,
                "hkd_owner",
                "sme",
                () => ({ blocked: false, answer: fb }),
                { sme_self_service_consent: true },
              );
              let reply = String((res && res.answer) || fb).replace(/\\*\\*/g, "");
              if (/9[.,]77\\s*%/.test(reply) || /raroc/i.test(reply)) reply = fb;
              ansEl.textContent = reply;
            } else {
              ansEl.textContent = fb;
            }
          } catch {
            ansEl.textContent = fb;
          }
        });
      });
    }

    // Add symmetric Not now button (credit cases) or Mark plan reviewed (SME0007)
    let oldAlt = document.getElementById("cc-r101-alt-wrap");
    if (oldAlt && !reportCard.contains(oldAlt)) {
      oldAlt.remove();
      oldAlt = null;
    }
    const langNow = isEn() ? "en" : "vi";
    if (oldAlt && oldAlt.dataset.ccLang !== langNow) {
      oldAlt.remove();
      oldAlt = null;
    }
    if (!oldAlt) {
      const reqBtn = [...reportCard.querySelectorAll("button")].find((b) =>
        /Request financing|Gửi nhu cầu vay/i.test(b.textContent || ""),
      );
      if (reqBtn && (smeId === "SME0009" || smeId === "SME1091")) {
        const wrap = document.createElement("div");
        wrap.id = "cc-r101-alt-wrap";
        wrap.className = "cc-r101-alt-actions";
        wrap.dataset.ccLang = langNow;
        const notNow = document.createElement("button");
        notNow.type = "button";
        notNow.className = "cc-r101-not-now-btn";
        notNow.textContent = tr("Để sau", "Not now");
        notNow.addEventListener("click", () => {
          if (wrap.querySelector(".cc-r101-reasons")) return;
          const r = document.createElement("div");
          r.className = "cc-r101-reasons";
          const opts = isEn()
            ? ["Self-fund", "Negotiate supplier", "Collect AR", "Defer", "Other"]
            : ["Tự cân đối", "Đàm phán NCC", "Thu nợ", "Hoãn chi", "Khác"];
          opts.forEach((lbl) => {
            const c = document.createElement("button");
            c.type = "button";
            c.textContent = lbl;
            c.addEventListener("click", () => {
              r.innerHTML = '<span class="cc-sai-pill">✓ ' + tr("Đã ghi nhận lựa chọn: ", "Saved preference: ") + lbl + '</span>';
            });
            r.appendChild(c);
          });
          wrap.appendChild(r);
        });
        wrap.appendChild(notNow);
        reqBtn.insertAdjacentElement("afterend", wrap);
      } else if (smeId === "SME0007") {
        const wrap = document.createElement("div");
        wrap.id = "cc-r101-alt-wrap";
        wrap.className = "cc-r101-alt-actions";
        wrap.dataset.ccLang = langNow;
        const markBtn = document.createElement("button");
        markBtn.type = "button";
        markBtn.className = "cc-r101-review-btn";
        markBtn.textContent = tr("Đánh dấu đã xem kế hoạch", "Mark plan reviewed");
        markBtn.addEventListener("click", () => {
          wrap.innerHTML = '<span class="cc-sai-pill">✓ ' + tr("Đã xác nhận xem kế hoạch · Không phát sinh vay", "Plan reviewed · No financing requested") + '</span>';
        });
        wrap.appendChild(markBtn);
        aiCard.insertAdjacentElement("beforebegin", wrap);
      }
    }
  };

  // 6) 1-step What-If auto-populate (+ Mint highlight & Undo extraction)
  let lastAutoLoadedSig = "";
  const ensureOneStepWhatIf = () => {
    if (!/\\/sim$/i.test((location.hash || "").split("?")[0])) {
      lastAutoLoadedSig = "";
      return;
    }
    const loadBtn = [...document.querySelectorAll("#root main button")].find((b) =>
      /Nạp vào biểu mẫu giả định|Load into scenario form/i.test(b.textContent || ""),
    );
    if (!loadBtn) return;
    const panel = loadBtn.closest("div");
    const sig = (panel ? panel.textContent : loadBtn.textContent || "").slice(0, 140);
    if (lastAutoLoadedSig === sig || loadBtn.dataset.ccAutoDone === "1") return;
    lastAutoLoadedSig = sig;
    loadBtn.dataset.ccAutoDone = "1";
    loadBtn.click();
    document.querySelectorAll("#root main .sim-controls input, #root main .sim-controls select").forEach((el) => {
      el.classList.add("cc-r101-autofilled");
    });
    if (!document.getElementById("cc-r101-undo-bar") && loadBtn.parentElement) {
      const bar = document.createElement("div");
      bar.id = "cc-r101-undo-bar";
      bar.innerHTML =
        '<span>✓ ' + tr("Đã tự động điền từ Call-Note (giữ nguyên gốc). Bấm Tính kịch bản để xem biểu đồ.", "Auto-loaded from Call-Note (baseline untouched). Click Run scenario to preview.") + '</span>' +
        '<button type="button">' + tr("Hoàn tác", "Undo extraction") + '</button>';
      bar.querySelector("button").addEventListener("click", () => {
        document.querySelectorAll(".cc-r101-autofilled").forEach((el) => el.classList.remove("cc-r101-autofilled"));
        const resetBtn = [...document.querySelectorAll("#root main .sim-controls button")].find((b) =>
          /Đặt lại|Reset/i.test(b.textContent || ""),
        );
        if (resetBtn) resetBtn.click();
        bar.remove();
      });
      loadBtn.insertAdjacentElement("afterend", bar);
    }
  };

  // 7) Style bottom "Back to review ↑" / "Back to verification ↑", Checker inline result & auto-scroll, and remove clutter nodes
  let lastResultBannerSig = "";
  const polishReviewAndAudit = () => {
    const h = (location.hash || "").split("?")[0];
    cleanupRemovedChrome();
    if (/^#\\/(review|advice)\\//i.test(h)) {
      const revId = caseIdFromHash();
      const isReview = /^#\\/review\\//i.test(h);
      if (isReview) {
        // Sync inline Checker decision box & auto-scroll top result banner into view
        const topBanner = document.querySelector("#root main .wf-result-banner");
        const reviewPanel = document.querySelector("#root main .wf-review");
        const oldInline = document.getElementById("cc-r101-checker-inline-result");
        if (topBanner) {
          const bannerText = (topBanner.textContent || "").trim();
          const sig = h + "::" + bannerText;
          if (lastResultBannerSig !== sig) {
            lastResultBannerSig = sig;
            requestAnimationFrame(() => {
              topBanner.scrollIntoView({ behavior: "smooth", block: "center" });
            });
          }
          if (reviewPanel) {
            const cls = topBanner.classList.contains("wf-result-ok")
              ? "ok"
              : topBanner.classList.contains("wf-result-warn")
                ? "warn"
                : "red";
            const titleEl = topBanner.querySelector("strong");
            const bodyEl = topBanner.querySelector("p");
            const box = oldInline || document.createElement("div");
            box.id = "cc-r101-checker-inline-result";
            box.className = cls;
            box.setAttribute("role", "status");
            const titleTxt = titleEl ? titleEl.textContent || "" : "";
            const bodyTxt = bodyEl ? bodyEl.textContent || "" : "";
            if (box.dataset.ccSig !== sig) {
              box.dataset.ccSig = sig;
              box.innerHTML = "";
              const st = document.createElement("strong");
              st.textContent = titleTxt;
              box.appendChild(st);
              if (bodyTxt) {
                const p = document.createElement("div");
                p.textContent = bodyTxt;
                box.appendChild(p);
              }
            }
            if (box.parentElement !== reviewPanel) {
              const cap = reviewPanel.querySelector(".wf-cap");
              if (cap) cap.insertAdjacentElement("afterend", box);
              else reviewPanel.prepend(box);
            }
          }
        } else {
          lastResultBannerSig = "";
          oldInline?.remove();
        }
      }
      document.querySelectorAll("#root main a.back").forEach((a) => {
        if (
          a.dataset.ccBottomBack === "1" ||
          a.dataset.ccReviewAnchor === "1" ||
          /Go to verification|Quay lại xác minh|Back to verification|Đến mục xác minh|Quay lại kiểm duyệt|Back to review/i.test(a.textContent || "")
        ) {
          a.dataset.ccBottomBack = "1";
          if (isReview) {
            a.dataset.ccReviewAnchor = "1";
            const desiredText = tr("Quay lại kiểm duyệt ↑", "Back to review ↑");
            if (a.textContent !== desiredText) a.textContent = desiredText;
            const desiredHref = "#/review/" + revId;
            if (a.getAttribute("href") !== desiredHref) a.setAttribute("href", desiredHref);
          }
        }
      });
    }
  };

  let t = 0;
  const safeRun = (name, fn) => {
    try { fn(); } catch (err) { console.warn("[R101]", name, err); }
  };
  const runAll = () => {
    clearTimeout(t);
    t = setTimeout(() => {
      safeRun("route", enforceDecoupledRoute);
      safeRun("cleanup", cleanupRemovedChrome);
      safeRun("r19", ensureR19Banner);
      safeRun("owner", ensureOwnerEnhancements);
      safeRun("whatif", ensureOneStepWhatIf);
      safeRun("review", polishReviewAndAudit);
    }, 60);
  };
  document.addEventListener("click", (e) => {
    const target = e.target;
    if (!(target instanceof Element)) return;
    const sw = target.closest(".forecast-page .tabs button, .forecast-page .case-tabs button, .forecast-page .rm-switch button, .forecast-page .rm-switch a");
    if (!sw) return;
    const main = sw.closest(".forecast-page");
    if (!main) return;
    main.classList.remove("cc-r101-cell-fade");
    void main.offsetWidth;
    main.classList.add("cc-r101-cell-fade");
  }, true);
  window.addEventListener("hashchange", runAll);
  window.addEventListener("load", runAll);
  new MutationObserver(runAll).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  new MutationObserver((muts) => {
    for (const m of muts) {
      const el = m.target;
      if (el && el.closest && (el.closest("#cc-r101-sme-ai") || el.closest("#cc-r103-intro"))) continue;
      runAll();
      break;
    }
  }).observe(document.documentElement, { childList: true, subtree: true });
  runAll();
})();
</script>`;

const finalBodyCloseIdx = html.lastIndexOf("</body>");
if (finalBodyCloseIdx === -1) {
  throw new Error("Could not find closing </body> tag inside demo HTML.");
}
html =
  html.slice(0, finalBodyCloseIdx) +
  r96ChromeLayer +
  r99Layer +
  r100PolishLayer +
  r103IntroLayer +
  r101Layer +
  html.slice(finalBodyCloseIdx);

fs.mkdirSync(path.dirname(OUT_HTML), { recursive: true });
fs.writeFileSync(OUT_HTML, html, "utf8");
console.log(
  `[inject_live_r_app] Unified R95+ + Live API + Tri-Agent UX -> ${OUT_HTML} (${(html.length / 1024).toFixed(1)} KB, API_BASE=${API_BASE})`,
);
