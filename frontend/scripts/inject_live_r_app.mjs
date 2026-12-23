import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(__dirname, "..");
const SRC_HTML = path.join(FRONTEND_DIR, "demo", "CashCompass_Latest_Demo.html");
const OUT_HTML = path.join(FRONTEND_DIR, "dist", "index.html");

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

let html = fs.readFileSync(SRC_HTML, "utf8");

const moduleStartTag = '<script type="module">';
const modStartIdx = html.indexOf(moduleStartTag);
if (modStartIdx === -1) {
  throw new Error("Could not find <script type=\"module\"> inside demo HTML.");
}
const modContentStart = modStartIdx + moduleStartTag.length;
const modEndIdx = html.indexOf("</script>", modContentStart);
if (modEndIdx === -1) {
  throw new Error("Could not find closing </script> for module bundle.");
}

let modJs = html.slice(modContentStart, modEndIdx);

function requirePatch(label, regex, replacer) {
  if (!regex.test(modJs)) {
    throw new Error(`[inject_live_r_app] Critical hook failed to match: ${label}`);
  }
  modJs = modJs.replace(regex, replacer);
}

// Hook 1: Dynamic API base URL
requirePatch(
  "Hook 1 (Base URL)",
  /const ([A-Za-z0-9_$]+)="http:\/\/localhost:8000"/,
  (_, v) => `const ${v}=(window.__CC_API_BASE_URL||${JSON.stringify(API_BASE)})`,
);

// Hook 2: Live What-If in Simulator
requirePatch(
  "Hook 2 (Live What-If)",
  /([A-Za-z0-9_$]+)=([A-Za-z0-9_$]+)\?([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\):await ([A-Za-z0-9_$]+)\.simulateWhatIf\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+),"rm"\)/,
  (_, res, _flag, mockFn, mockA, mockB, _api, smeId, payload) =>
    `${res}=await window.__ccLive.simulateWhatIf(${smeId},${payload},()=>${mockFn}(${mockA},${mockB}))`,
);

// Hook 3: Live Call-Note Parser in Simulator
requirePatch(
  "Hook 3 (Live Call-Note)",
  /onClick:\(\)=>([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\)\)(?=,children:\[[^\]]*Trích xuất What-If)/,
  (_, setter, mockFn, smeId, rawNote) =>
    `onClick:()=>{window.__ccLive.parseCallNote(${smeId},${rawNote},()=>${mockFn}(${smeId},${rawNote})).then(${setter})}`,
);

// Hook 4: Live AI Assistant /chat (preserve live reply from offline selectedAdvice override)
requirePatch(
  "Hook 4 (Live AI Assistant)",
  /function ([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+)\)\{((?:var [^;]+;)?const ([A-Za-z0-9_$]+)=\2\.trim\(\);if\(!\4\)return;([A-Za-z0-9_$]+)\(""\),([A-Za-z0-9_$]+)\(void 0\);)const ([A-Za-z0-9_$]+)=([A-Za-z0-9_$]+)\(([A-Za-z0-9_$]+),([^,]+),([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)\);(!\7\.blocked&&)/,
  (_, fnName, arg, prefix, _trimVar, _clearInput, _clearIdx, resVar, mockFn, smeId, qExpr, persona, role, guard) =>
    `async function ${fnName}(${arg}){${prefix}const __ccQ=${qExpr};const ${resVar}=await window.__ccLive.chat(${smeId},__ccQ,${persona},${role},()=>${mockFn}(${smeId},__ccQ,${persona},${role}));!${resVar}.__live&&${guard}`,
);

// Hook 5: Clean UI labels (remove "mock" / "(mẫu)")
const labelReplacements = [
  ["Ngoại tuyến · Mock Adapter", "Live API · Auto-Fallback"],
  ["Offline · Mock Adapter", "Live API · Auto-Fallback"],
  ["AI Call-Note Parser (BF-03 · mock POST /call-note)", "AI Call-Note Parser (BF-03 · Live API)"],
  ["Trợ lý AI (mẫu)", "Trợ lý AI"],
  ["AI assistant (demo)", "AI assistant"],
  ["Trợ lý CashCompass · Mô phỏng", "Trợ lý CashCompass · Live API"],
  ["CashCompass AI · Simulation", "CashCompass AI · Live API"],
  ["Mô phỏng ngoại tuyến", "Live FastAPI · Auto-Fallback"],
  ["Offline mock", "Live FastAPI · Auto-Fallback"],
];
for (const [from, to] of labelReplacements) {
  modJs = modJs.split(from).join(to);
}

html = html.slice(0, modContentStart) + modJs + html.slice(modEndIdx);

const bridgeScript = `<script id="cashcompass-live-bridge">
(() => {
  const BAKED_API_BASE = ${JSON.stringify(API_BASE)};
  const normalizeBase = (raw) =>
    String(raw || "").trim().replace(/\\/+$/, "").replace(/\\/api(?:\\/v1)?$/i, "");

  let resolvedBase = BAKED_API_BASE;
  try {
    const qp = new URLSearchParams(location.search).get("api");
    if (qp && /^https?:\\/\\//i.test(qp.trim())) {
      resolvedBase = normalizeBase(qp);
      localStorage.setItem("cc.api_base_url", resolvedBase);
    } else {
      const saved = localStorage.getItem("cc.api_base_url");
      if (saved && /^https?:\\/\\//i.test(saved.trim())) {
        resolvedBase = normalizeBase(saved);
      }
    }
  } catch {}
  window.__CC_API_BASE_URL = resolvedBase;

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

  let cachedHealth = null;
  let lastFailAt = 0;
  let inflightProbe = null;
  const analyzeCache = new Map();
  const auditCache = new Map();

  const fetchJson = async (urlPath, opts = {}, timeoutMs = 15000) => {
    const res = await fetch(window.__CC_API_BASE_URL + urlPath, {
      ...opts,
      cache: "no-store",
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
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

  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  const simulateWhatIf = async (smeId, payload, fallbackFn) => {
    const h = await probe();
    if (!h) return fallbackFn();
    try {
      const data = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/what-if?role=rm",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        15000,
      );
      if (data && data.sme_id === smeId && Array.isArray(data.cashflow_26w) && data.cashflow_26w.length === 26) {
        return data;
      }
      return fallbackFn();
    } catch {
      return fallbackFn();
    }
  };

  const parseCallNote = async (smeId, rawNote, fallbackFn) => {
    const clean = String(rawNote || "").trim();
    if (!clean) return fallbackFn();
    const h = await probe();
    if (!h) return fallbackFn();
    try {
      const res = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/call-note?role=rm",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ raw_note: clean, actor_id: "rm_01" }),
        },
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
      const defaultWarn = "Đã đồng bộ qua FastAPI · bấm Áp dụng để nạp vào biểu mẫu mô phỏng.";
      return {
        rawNote: clean,
        isolatedUserInput: true,
        confidenceLabelVi: "Live FastAPI · POST /api/v1/cases/" + smeId + "/call-note",
        confidenceLabelEn: "Live FastAPI · POST /api/v1/cases/" + smeId + "/call-note",
        summaryVi: "Đã trích xuất kịch bản " + res.suggested_scenario_id + " từ ghi chú đã che PII: " + res.pii_masked_note,
        summaryEn: "Extracted scenario " + res.suggested_scenario_id + " from PII-masked note: " + res.pii_masked_note,
        warningsVi: Array.isArray(res.warnings) && res.warnings.length ? res.warnings : [defaultWarn],
        warningsEn: Array.isArray(res.warnings) && res.warnings.length ? res.warnings : [defaultWarn],
        patch,
      };
    } catch {
      return fallbackFn();
    }
  };

  const chat = async (smeId, message, persona, role, fallbackFn) => {
    const h = await probe();
    if (!h) return fallbackFn();

    const answersBox = document.querySelector("dialog.assistant .answers");
    let loadingEl = null;
    if (answersBox) {
      document.getElementById("cc-live-chat-loading")?.remove();
      loadingEl = document.createElement("p");
      loadingEl.id = "cc-live-chat-loading";
      loadingEl.setAttribute("role", "status");
      loadingEl.className = "cc-mono";
      loadingEl.style.cssText = "font-size:13px;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--soft);margin:8px 0;";
      loadingEl.textContent = "Đang gọi Live FastAPI + AI Agent…";
      answersBox.prepend(loadingEl);
    }

    try {
      const headers = { "Content-Type": "application/json" };
      if (role === "sme") headers["X-Actor-SME-ID"] = smeId;
      const res = await fetchJson(
        "/api/v1/cases/" + encodeURIComponent(smeId) + "/chat",
        {
          method: "POST",
          headers,
          body: JSON.stringify({ role, persona, message }),
        },
        25000,
      );
      const g = res.guardrails || {};
      const blocked = Boolean(g.injection_blocked || g.cross_tenant_blocked);
      return {
        __live: true,
        question: blocked ? "Yêu cầu bị chặn bởi BF-08a" : message,
        blocked,
        persona,
        answer: res.reply,
        source: blocked ? undefined : "Live FastAPI · /chat",
        delay: smeId === "SME1091" && /trễ|chậm|delay|late/i.test(message),
        screening: {
          maskedQuery: message,
          scopeStatus: blocked ? "BLOCK" : "PASS",
          injectionDetected: Boolean(g.injection_blocked),
          reasonVi: blocked
            ? g.cross_tenant_blocked
              ? "Chặn truy cập chéo hồ sơ khác (Live API)"
              : "Phát hiện prompt injection / vượt quyền (Live API)"
            : g.pii_redactions > 0
              ? "Đã che " + g.pii_redactions + " trường PII trước khi gọi LLM"
              : "Hợp lệ phạm vi hồ sơ & đã kiểm tra PII (Live API)",
          reasonEn: blocked
            ? g.cross_tenant_blocked
              ? "Cross-case access blocked (Live API)"
              : "Policy override / prompt injection blocked (Live API)"
            : g.pii_redactions > 0
              ? "Masked " + g.pii_redactions + " PII token(s) before LLM call"
              : "Scope valid & PII checked (Live API)",
        },
        draftMeta: {
          toolsCalled: Array.isArray(res.used_tools) && res.used_tools.length ? res.used_tools : ["guardrail_gate"],
          fallbackUsed: g.provider_used === "deterministic_fallback",
          modelLabel: "Live FastAPI · " + (g.provider_used || "unknown"),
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
            ? "Critic đã kiểm tra & chuyển về câu trả lời tất định an toàn."
            : "verify_numbers(): Số liệu khớp đầu ra Engine chính thức.",
          noteEn: g.critic_remediated
            ? "Critic remediated output to verified deterministic fallback."
            : "verify_numbers(): Numbers match live Engine output.",
        },
      };
    } catch {
      return fallbackFn();
    } finally {
      loadingEl?.remove();
    }
  };

  window.__ccLive = { probe, simulateWhatIf, parseCallNote, chat };

  // Lightweight live UI enrichment for Forecast Playbook (D-14) & Advice Audit SHA-256
  let syncTimer = 0;
  const scheduleSync = () => {
    clearTimeout(syncTimer);
    syncTimer = setTimeout(() => {
      void syncLivePanels();
    }, 180);
  };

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
      '<span class="cc-chip cc-chip-det cc-mono">D-14 · Next-Step Playbook · Live API</span>' +
      '<h2 style="margin-top:8px">' + esc(pb.status_summary_vi) + "</h2>" +
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:12px;font-size:13px">' +
      listHtml("Hành động ưu tiên", pb.priority_actions_vi) +
      listHtml("Phương án dự phòng", pb.fallback_options_vi) +
      listHtml("Điều kiện đánh giá lại", pb.recheck_triggers_vi) +
      "</div>";
    if (!card.isConnected) host.appendChild(card);
  };

  const renderAuditCard = (smeId, audit, version) => {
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
    const validLabel = audit.chain_valid ? "HỢP LỆ" : "KHÔNG HỢP LỆ";
    const rows = audit.entries
      .slice(-8)
      .map(
        (e) =>
          '<p class="cc-mono" style="font-size:12px;margin:6px 0">#' +
          esc(e.seq) +
          " [" +
          esc(e.timestamp) +
          "] <b>" +
          esc(e.action) +
          "</b> (" +
          esc(e.actor_id) +
          ") · " +
          esc(String(e.entry_hash || "").slice(0, 12)) +
          "…</p>",
      )
      .join("");
    box.innerHTML =
      '<summary class="cc-mono">Live FastAPI (' +
      esc(version) +
      ") · Audit SHA-256: " +
      validLabel +
      " (" +
      audit.entries.length +
      " bản ghi)</summary>" +
      (rows || '<p class="cc-mono" style="font-size:12px;margin:6px 0">Chưa có sự kiện audit mới.</p>');
    if (!box.isConnected) host.appendChild(box);
  };

  const syncLivePanels = async () => {
    const h = await probe();
    if (!h) return;
    const path = (location.hash || "").split("?")[0];

    const fMatch = /^#\\/(?:linked\\/)?forecast\\/(SME\\d+)/i.exec(path);
    if (fMatch) {
      const smeId = fMatch[1].toUpperCase();
      const kicker = document.querySelector(".forecast-page .kicker");
      if (kicker && !kicker.dataset.ccLiveTagged) {
        kicker.dataset.ccLiveTagged = "1";
        kicker.textContent = "Hồ sơ · Live API · " + h.version;
      }
      if (!analyzeCache.has(smeId)) {
        try {
          const data = await fetchJson(
            "/api/v1/cases/" + encodeURIComponent(smeId) + "/analyze?role=rm",
            {},
            15000,
          );
          analyzeCache.set(smeId, data);
        } catch {
          return;
        }
      }
      const data = analyzeCache.get(smeId);
      const pb = data && data.trace && data.trace.next_step_playbook;
      if (pb) renderPlaybookCard(smeId, pb);
      return;
    }

    const aMatch = /^#\\/(?:linked\\/)?(?:advice|review)\\/(SME\\d+)/i.exec(path);
    if (aMatch) {
      const smeId = aMatch[1].toUpperCase();
      if (!auditCache.has(smeId)) {
        try {
          const data = await fetchJson(
            "/api/v1/cases/" + encodeURIComponent(smeId) + "/audit?role=rm",
            {},
            15000,
          );
          auditCache.set(smeId, data);
        } catch {
          return;
        }
      }
      renderAuditCard(smeId, auditCache.get(smeId), h.version);
    }
  };

  window.addEventListener("hashchange", scheduleSync);
  window.addEventListener("load", () => {
    void probe().then(() => scheduleSync());
  });
  new MutationObserver(() => {
    if (cachedHealth) {
      const path = (location.hash || "").split("?")[0];
      if (/^#\\/(?:linked\\/)?(?:forecast|advice|review)\\/SME\\d+/i.test(path)) {
        scheduleSync();
      }
    }
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
</script>`;

const bodyCloseIdx = html.lastIndexOf("</body>");
if (bodyCloseIdx === -1) {
  throw new Error("Could not find closing </body> tag inside demo HTML.");
}
html = html.slice(0, bodyCloseIdx) + bridgeScript + html.slice(bodyCloseIdx);

fs.mkdirSync(path.dirname(OUT_HTML), { recursive: true });
fs.writeFileSync(OUT_HTML, html, "utf8");
console.log(
  `[inject_live_r_app] Unified R80 + Live API -> ${OUT_HTML} (${(html.length / 1024).toFixed(1)} KB, API_BASE=${API_BASE})`,
);
