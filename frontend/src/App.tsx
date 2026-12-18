import { useEffect, useState } from "react";
import {
  cashcompassApi,
  type AnalyzeResponse,
  type CaseListItem,
  type HealthResponse,
  type Role,
} from "./api/cashcompassApi";

function formatVnd(amount: number): string {
  if (amount >= 1_000_000_000) {
    return `${(amount / 1_000_000_000).toFixed(3)} tỷ VND`;
  }
  return `${Math.round(amount / 1_000_000).toLocaleString("vi-VN")} triệu VND`;
}

export default function App() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [role, setRole] = useState<Role>("rm");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<CaseListItem[]>([]);
  const [selectedId, setSelectedId] = useState<string>("SME0009");
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  // Sandbox only. The selected demo case represents the simulated owner.
  const ownerId = role === "sme" ? selectedId : undefined;
  useEffect(() => {
    let current = true;
    setCases([]);
    setListError(null);
    if (role === "sme" && !ownerId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    Promise.all([cashcompassApi.getHealth(), cashcompassApi.listCases(true, role, opts)])
      .then(([h, c]) => {
        if (!current) return;
        setHealth(h);
        setCases(ownerId ? c.cases.filter(item => item.sme_id === ownerId) : c.cases);
      })
      .catch((err: Error) => { if (current) setListError(err.message); });
    return () => { current = false; };
  }, [role, ownerId]);

  useEffect(() => {
    let current = true;
    setAnalysis(null);
    setError(null);
    if (!selectedId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    cashcompassApi.analyzeCase(selectedId, role, undefined, opts)
      .then((res) => {
        if (!current) return;
        if (res.role !== role || res.sme_id !== selectedId) {
          setError("Phản hồi không khớp hồ sơ hoặc vai trò.");
          return;
        }
        setAnalysis(res);
      })
      .catch((err: Error) => { if (current) setError(err.message); });
    return () => { current = false; };
  }, [selectedId, role, ownerId]);

  return (
    <main className="cc-shell">
      <header className="cc-header">
        <div>
          <h1 className="cc-brand-title">CashCompass — Team VINfinity</h1>
          <p className="cc-brand-sub">
            Mô phỏng vai trò · Dữ liệu giả lập · Backend:{" "}
            {health ? `${health.version} (${health.contract_mode})` : "Chưa kết nối"}
          </p>
        </div>

        <div className="cc-controls">
          <select
            className="cc-select"
            value={role}
            onChange={(e) => {
              setCases([]);
              setAnalysis(null);
              setRole(e.target.value as Role);
            }}
            aria-label="Chọn vai trò xem"
          >
            <option value="rm">Vai trò: RM (Maker)</option>
            <option value="sme">Vai trò: Chủ DN / HKD (SME)</option>
            <option value="credit_checker">Vai trò: Credit Checker</option>
          </select>

          <button
            type="button"
            className="cc-btn"
            onClick={() => setTheme((prev) => (prev === "light" ? "dark" : "light"))}
          >
            {theme === "light" ? "Dark Mode" : "Light Mode"}
          </button>

          <a
            className="cc-btn cc-btn-primary"
            href={`${cashcompassApi.baseUrl}/docs`}
            target="_blank"
            rel="noreferrer"
            style={{ textDecoration: "none" }}
          >
            Mở Swagger /docs
          </a>
        </div>
      </header>

      {(error || listError) && (
        <div className="cc-card" style={{ marginTop: 16, borderColor: "var(--cc-crimson)" }}>
          <strong style={{ color: "var(--cc-crimson)" }}>Không kết nối được Backend:</strong>{" "}
          {error || listError}. Hãy chạy{" "}
          <code>uv run uvicorn backend.main:app --reload --port 8000</code> ở thư mục gốc.
        </div>
      )}

      <section className="cc-grid">
        {cases.map((item) => {
          const isActive = item.sme_id === selectedId;
          return (
            <button
              key={item.sme_id}
              type="button"
              className="cc-card"
              onClick={() => setSelectedId(item.sme_id)}
              style={{
                textAlign: "left",
                cursor: "pointer",
                borderColor: isActive ? "var(--cc-emerald)" : "var(--cc-border)",
                borderWidth: isActive ? 2 : 1,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <strong>{item.sme_id}</strong>
                <span className="cc-badge cc-badge-gold">{item.pham_vi_tu_van}</span>
              </div>
              <div style={{ fontWeight: 600, marginTop: 6 }}>{item.display_name}</div>
              <div style={{ fontSize: "0.84rem", color: "var(--cc-text-muted)", marginTop: 4 }}>
                {item.loai_hinh} · {item.nganh}
              </div>
              <div style={{ marginTop: 10, fontWeight: 700, color: "var(--cc-emerald)" }}>
                Nhu cầu kèm đệm: {formatVnd(item.need_with_buffer_26w_vnd)}
              </div>
            </button>
          );
        })}
      </section>

      {analysis && analysis.role === role && analysis.sme_id === selectedId && (
        <section className="cc-card" style={{ marginTop: 20 }}>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
              Xem nhanh /analyze ({analysis.sme_id} · role={analysis.role})
            </h2>
            <span
              className={`cc-badge ${
                analysis.governance.advice_visible ? "cc-badge-emerald" : "cc-badge-crimson"
              }`}
            >
              advice_visible: {String(analysis.governance.advice_visible)}
            </span>
            <span className="cc-badge">
              ML model_status: {analysis.ml_signals.model_status}
            </span>
          </div>

          <p style={{ marginTop: 10 }}>
            <strong>Thiếu hụt thực tế:</strong>{" "}
            {formatVnd(analysis.gap_metrics.factual_deficit_26w_vnd)} (Tuần{" "}
            {analysis.gap_metrics.min_26w_week}) · <strong>Đệm an toàn:</strong>{" "}
            {formatVnd(analysis.gap_metrics.safety_buffer_vnd)}
          </p>

          {analysis.decision ? (
            <div style={{ padding: 12, borderRadius: 8, background: "var(--cc-surface-muted)" }}>
              <div>
                <strong>{analysis.decision.recommendation_type}:</strong>{" "}
                {analysis.decision.headline_vi}
              </div>
              <div style={{ fontSize: "0.88rem", color: "var(--cc-text-muted)", marginTop: 4 }}>
                {analysis.decision.rationale_vi}
              </div>
            </div>
          ) : (
            <div style={{ padding: 12, borderRadius: 8, background: "var(--cc-surface-muted)" }}>
              <strong>Hard Pre-Approval Firewall đang bật:</strong> Tư vấn sản phẩm được khóa cho
              tới khi Credit Checker phê duyệt hồ sơ.
            </div>
          )}
        </section>
      )}
    </main>
  );
}
