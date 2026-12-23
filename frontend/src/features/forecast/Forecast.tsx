import {
  ChartLine,
  Columns2,
  FilePenLine,
  RefreshCw,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  TriangleAlert,
  UserRound,
} from "lucide-react";
import {
  DEMO_CASE_IDS,
  ML_META,
  SF03_EVIDENCE,
  USE_MOCK,
  computeCfarPoints,
  getMockAnalysis,
  type DemoCaseId,
} from "../demo/mockAdapter";
import { Options } from "./Options";
import { Guide } from "../demo/Demo";
import { Simulator } from "../simulation/Simulator";
import { useCopy } from "../../lib/language";
import { useEffect, useState } from "react";
import {
  cashcompassApi,
  type AnalyzeResponse,
  type CaseListItem,
  type HealthResponse,
  type NextStepPlaybook,
  type Role,
} from "../../api/cashcompassApi";
import { isLiveProbeAllowed, probeBackend, useBackendStatus } from "../../api/liveBridge";

import { CashChart } from "./CashChart";
import { Metric } from "../../components/UI";
import { useMoney } from "../../lib/money";

export function Forecast({
  initialId,
  guided,
  initialMode,
  allowed = [],
  basePrefix = "",
  samplePreSeeded = false,
}: {
  initialId: string;
  allowed?: string[];
  guided: boolean;
  initialMode: "" | "/compare" | "/sim";
  basePrefix?: string;
  samplePreSeeded?: boolean;
}) {
  const { amount, short } = useMoney();
  const t = useCopy();
  const [tour, guide] = useState(guided);
  const [reset, clear] = useState(0);
  const [view, setView] = useState(initialMode);
  const [seasonalOn, setSeasonalOn] = useState(false);
  const [cfarOn, setCfarOn] = useState(false);
  const [sf03Checked, setSf03Checked] = useState<Record<string, boolean>>({});

  function mode(active: typeof view, keepTour = tour) {
    setView(active);
    window.history.replaceState(
      null,
      "",
      keepTour ? "#/demo/" + selectedId + "/step/1" : "#" + basePrefix + "/forecast/" + selectedId + active,
    );
  }
  const [retry, reload] = useState(0);
  const [role] = useState<Role>("rm");
  const [selectedId, setSelectedId] = useState(initialId);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<Pick<CaseListItem, "sme_id" | "nganh">[]>(
    [],
  );
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLiveData, setIsLiveData] = useState(false);
  const backend = useBackendStatus();

  const ownerId = role === "sme" ? selectedId : undefined;
  useEffect(() => {
    let current = true;
    const offlineList = DEMO_CASE_IDS.filter((id) => allowed.includes(id)).map((id) => {
      const a = getMockAnalysis(id, role);
      return {
        sme_id: id,
        nganh: String(a?.case_summary.nganh ?? "Demo"),
      };
    });
    if (USE_MOCK) {
      setCases(offlineList);
      if (isLiveProbeAllowed()) {
        const opts = ownerId ? { actorSmeId: ownerId } : undefined;
        void (async () => {
          const h = await probeBackend();
          if (!current || !h) return;
          setHealth(h);
          try {
            const c = await cashcompassApi.listCases(true, role, opts);
            if (!current) return;
            setCases(
              ownerId
                ? c.cases.filter((item) => item.sme_id === ownerId)
                : c.cases.filter((item) => allowed.length === 0 || allowed.includes(item.sme_id)),
            );
          } catch {
            // Keep offline cases cleanly if live list fetch fails
          }
        })();
      }
      return () => {
        current = false;
      };
    }
    setCases([]);
    setListError(null);
    if (role === "sme" && !ownerId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    queueMicrotask(() => {
      if (!current) return;
      Promise.all([
        cashcompassApi.getHealth(),
        cashcompassApi.listCases(true, role, opts),
      ])
        .then(([h, c]) => {
          if (!current) return;
          setHealth(h);
          setCases(
            ownerId
              ? c.cases.filter((item) => item.sme_id === ownerId)
              : c.cases,
          );
        })
        .catch((err: Error) => {
          if (current) setListError(err.message);
        });
    });
    return () => {
      current = false;
    };
  }, [role, ownerId, retry]);

  useEffect(() => {
    let current = true;
    setError(null);
    setIsLiveData(false);
    if (!USE_MOCK) setAnalysis(null);
    if (!selectedId) return;
    if (USE_MOCK) {
      setAnalysis(getMockAnalysis(selectedId, role));
      if (isLiveProbeAllowed()) {
        const opts = ownerId ? { actorSmeId: ownerId } : undefined;
        void (async () => {
          const h = await probeBackend();
          if (!current || !h) return;
          setHealth(h);
          try {
            const res = await cashcompassApi.analyzeCase(selectedId, role, undefined, opts);
            if (!current) return;
            if (res.role === role && res.sme_id === selectedId) {
              setAnalysis(res);
              setIsLiveData(true);
            }
          } catch {
            // Keep verified offline fixture cleanly
          }
        })();
      }
      return () => {
        current = false;
      };
    }
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    queueMicrotask(() => {
      if (!current) return;
      cashcompassApi
        .analyzeCase(selectedId, role, undefined, opts)
        .then((res) => {
          if (!current) return;
          if (res.role !== role || res.sme_id !== selectedId) {
            setError("Phản hồi không khớp hồ sơ hoặc vai trò.");
            return;
          }
          setAnalysis(res);
          setIsLiveData(true);
        })
        .catch((err: Error) => {
          if (current) setError(err.message);
        });
    });
    return () => {
      current = false;
    };
  }, [selectedId, role, ownerId, retry]);

  const current =
    analysis?.role === role && analysis.sme_id === selectedId
      ? analysis
      : USE_MOCK && selectedId
        ? getMockAnalysis(selectedId, role)
        : null;
  const gap = current?.gap_metrics;
  const mlMeta = ML_META[selectedId as DemoCaseId];
  const sf03 = SF03_EVIDENCE[selectedId as DemoCaseId];
  const rechecked = !!sf03Checked[selectedId];
  const rawPlaybook = current?.trace?.next_step_playbook;
  const playbook =
    rawPlaybook &&
    typeof rawPlaybook === "object" &&
    typeof (rawPlaybook as Partial<NextStepPlaybook>).status_summary_vi === "string" &&
    Array.isArray((rawPlaybook as Partial<NextStepPlaybook>).priority_actions_vi)
      ? (rawPlaybook as NextStepPlaybook)
      : null;

  const cfarSeries =
    current && current.cashflow_26w.length === 26
      ? computeCfarPoints(
          current.cashflow_26w,
          seasonalOn && mlMeta ? mlMeta.seasonalShockPct : 0,
        )
      : [];

  return (
    <main className="wrap workspace forecast-page">
      <div className="row title">
        <div>
          <div className="kicker">
            {t("Hồ sơ giả lập", "Demo case")} ·{" "}
            {isLiveData
              ? `Live API · ${(health ?? backend.health)?.sqlite_available ? "SQLite" : t("Fallback 4 ca", "4-case fallback")}`
              : USE_MOCK
                ? t("Ngoại tuyến · Dữ liệu đồng bộ", "Offline · Synced data")
                : health?.sqlite_available
                  ? "SQLite"
                  : health
                    ? t("Dữ liệu dự phòng", "Fallback data")
                    : t("Kết nối API", "Connecting")}
          </div>
          <h1>{t("Dự báo dòng tiền", "Cash flow forecast")}</h1>
        </div>
        {samplePreSeeded && (
          <div className="row" style={{ gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
            <span className="cc-chip cc-chip-sme">
              {t(
                "Dữ liệu mẫu · Doanh nghiệp đã chia sẻ từ trước",
                "Sample data · Shared by business beforehand",
              )}
            </span>
          </div>
        )}
      </div>

      {tour ? (
        <Guide
          id={selectedId}
          data={current}
          sim={view === "/sim"}
          exit={() => {
            guide(false);
            mode(view, false);
          }}
          reset={() => {
            clear((v) => v + 1);
            mode("");
          }}
        />
      ) : (
        <div
          className="cc-forecast-tabs-bar"
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 16,
          }}
        >
          <div className="tabs" style={{ margin: 0 }} aria-label={t("Hồ sơ mẫu", "Sample cases")}>
            {cases.map((c) => (
              <button
                key={c.sme_id}
                aria-pressed={c.sme_id === selectedId}
                onClick={() => {
                  window.history.replaceState(
                    null,
                    "",
                    "#" + basePrefix + "/forecast/" + c.sme_id + view,
                  );
                  setSelectedId(c.sme_id);
                }}
              >
                {c.sme_id}
              </button>
            ))}
          </div>
          <div className="cc-forecast-tabs-cta" style={{ display: "flex", alignItems: "center" }}>
            {!view && role === "rm" ? (
              <button type="button" className="button" onClick={() => mode("/compare")}>
                {t("Xem phương án", "View options")} →
              </button>
            ) : (
              <a className="button" href={"#" + basePrefix + "/advice/" + selectedId}>
                {t("Xếp hạng và xác minh", "Rank and verify")} ↗
              </a>
            )}
          </div>
        </div>
      )}

      {/* SF-03 Check Evidence Hold Banner */}
      {sf03?.hasHold && (
        <div
          className="card"
          style={{
            marginBottom: 16,
            borderColor: rechecked ? "var(--line)" : "var(--gold)",
            background: rechecked ? "var(--soft)" : "var(--gold-soft)",
            padding: "14px 18px",
          }}
        >
          <div className="row" style={{ flexWrap: "wrap", gap: 10 }}>
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <ShieldAlert
                aria-hidden="true"
                style={{ color: rechecked ? "var(--accent)" : "var(--gold)" }}
              />
              <div>
                <b style={{ fontSize: 14 }}>
                  {rechecked
                    ? t("SF-03 · Đã rà soát lại BF-02–06 (giữ nguyên các điều kiện chờ xác nhận)", "SF-03 · Rechecked BF-02–06 (open items retained)")
                    : t(sf03.headlineVi, sf03.headlineEn)}
                </b>
                <small style={{ marginTop: 2 }}>
                  {(t("vi", "en") === "vi" ? sf03.itemsVi : sf03.itemsEn).join(" · ")}
                </small>
              </div>
            </div>
            <button
              type="button"
              onClick={() =>
                setSf03Checked((prev) => ({ ...prev, [selectedId]: !prev[selectedId] }))
              }
            >
              <RefreshCw aria-hidden="true" />
              {t("Kiểm tra lại BF-02–06", "Recheck BF-02–06")}
            </button>
          </div>
        </div>
      )}

      {(error || listError) && (
        <div role="alert" className="card">
          {t("Không tải được dữ liệu.", "Unable to load data.")}{" "}
          {error || listError}{" "}
          <button onClick={() => reload(retry + 1)}>
            {t("Thử lại", "Retry")}
          </button>
        </div>
      )}
      {!error && !listError && !current && (
        <p className="loading-flow" role="status">
          {t("Đang tải dòng tiền…", "Loading cash flow…")}
        </p>
      )}
      {current && gap && (
        <section key={role + reset}>
          <div className="case-layout">
            {role === "rm" && (
              <div
                className="mode-switch"
                role="group"
                aria-label={t("Chế độ dự báo", "Forecast view")}
              >
                <div className="rail-id">
                  <small>{t("Hồ sơ đang xem", "Active case")}</small>
                  <strong>{selectedId}</strong>
                </div>
                <button aria-pressed={!view} onClick={() => mode("")}>
                  <ChartLine />
                  {t("Dự báo", "Forecast")}
                </button>
                <button
                  aria-pressed={view === "/compare"}
                  onClick={() => mode("/compare")}
                >
                  <Columns2 />
                  {t("So sánh", "Compare")}
                </button>
                <button
                  aria-pressed={view === "/sim"}
                  onClick={() => mode("/sim")}
                >
                  <SlidersHorizontal />
                  {t("Mô phỏng", "What-if")}
                </button>
                <div className="rail-links">
                  <a href={"#" + basePrefix + "/advice/" + selectedId}>
                    <FilePenLine />
                    {t("Xếp hạng và xác minh", "Rank and verify")}
                  </a>
                  {basePrefix && (
                    <a href={"#" + basePrefix + "/owner/" + selectedId}>
                      <UserRound />
                      {t("Chủ doanh nghiệp", "Owner portal")}
                    </a>
                  )}
                </div>
              </div>
            )}
            <div className="case-panel" key={view}>
              <h2>
                {selectedId} ·{" "}
                {cases.find((c) => c.sme_id === selectedId)?.nganh ||
                  t("Dữ liệu mẫu", "Sample data")}
              </h2>
              {view === "/compare" && role === "rm" ? (
                <Options data={current} />
              ) : view === "/sim" && role === "rm" ? (
                <Simulator guided={tour} analysis={current} />
              ) : (
                <>
                  <div className="metrics">
                    <Metric
                      label={t("Thiếu hụt lớn nhất", "Peak shortfall")}
                      value={gap.factual_deficit_26w_vnd}
                      tone="loss"
                    />
                    <Metric
                      label={t("Dự phòng an toàn", "Safety buffer")}
                      value={gap.safety_buffer_vnd}
                    />
                    <Metric
                      label={t("Nhu cầu vốn 26 tuần", "26-week funding need")}
                      value={gap.need_with_buffer_26w_vnd}
                    />
                  </div>
                  <div className="columns">
                    <div className="card">
                      {current.cashflow_26w.length === 26 ? (
                        <>
                          <div className="row" style={{ flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
                            <span className="cc-chip cc-chip-ai cc-mono">
                              <Sparkles aria-hidden="true" />
                              {t("Lớp tham khảo (không ghi đè B(k))", "Reference overlay (never alters B(k))")}
                            </span>
                            <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                              <button
                                type="button"
                                aria-pressed={seasonalOn}
                                onClick={() => setSeasonalOn((v) => !v)}
                                style={{ fontSize: 12, padding: "6px 12px" }}
                              >
                                {t("Preset mùa vụ", "Seasonal preset")}{" "}
                                {mlMeta ? `(${mlMeta.seasonalShockPct}%)` : ""}
                              </button>
                              <button
                                type="button"
                                aria-pressed={cfarOn}
                                onClick={() => setCfarOn((v) => !v)}
                                style={{ fontSize: 12, padding: "6px 12px" }}
                              >
                                {t("Dải bất định CFaR", "CFaR P50/P90/P95")}
                              </button>
                            </div>
                          </div>
                          <CashChart
                            points={
                              seasonalOn
                                ? cfarSeries.map((p) => ({
                                    ...p,
                                    so_du_cuoi_vnd: p.ml_seasonal_overlay_vnd,
                                  }))
                                : current.cashflow_26w
                            }
                            buffer={gap.safety_buffer_vnd}
                          />
                          {cfarOn && cfarSeries.length > 0 && (
                            <div
                              style={{
                                marginTop: 12,
                                padding: "12px 14px",
                                borderRadius: 14,
                                border: "1px solid var(--border)",
                                background: "var(--ai-soft)",
                                fontSize: 13,
                              }}
                            >
                              <b className="cc-mono">
                                {t("Dải bất định CFaR tại Tuần đáy (tổng hợp)", "CFaR uncertainty band at trough (synthetic)")}
                              </b>
                              <div className="figures" style={{ marginTop: 8 }}>
                                <div>
                                  P50 (Trung vị)
                                  <b>{short(cfarSeries[gap.min_26w_week - 1]?.cfar_p50_vnd ?? gap.min_26w_bal_vnd)}</b>
                                </div>
                                <div>
                                  P90 (Thận trọng)
                                  <b className="loss">{short(cfarSeries[gap.min_26w_week - 1]?.cfar_p90_vnd ?? gap.min_26w_bal_vnd)}</b>
                                </div>
                                <div>
                                  P95 (Căng thẳng)
                                  <b className="loss">{short(cfarSeries[gap.min_26w_week - 1]?.cfar_p95_vnd ?? gap.min_26w_bal_vnd)}</b>
                                </div>
                              </div>
                            </div>
                          )}
                        </>
                      ) : (
                        <p>
                          {t(
                            "Chưa đủ dữ liệu 26 tuần.",
                            "Incomplete 26-week series.",
                          )}
                        </p>
                      )}
                    </div>
                    <aside className="card">
                      <h2>{t("Mốc trong 26 tuần", "26-week milestones")}</h2>
                      <dl>
                        {[
                          [
                            t("Lần đầu âm", "First negative balance"),
                            gap.first_neg_week,
                          ],
                          [
                            t("Số dư thấp nhất", "Lowest balance"),
                            gap.min_26w_week,
                          ],
                          [
                            t("Đủ lại dự phòng", "Buffer restored"),
                            gap.recovery_week,
                          ],
                        ].map(([k, w]) => (
                          <div key={k} className="row">
                            <dt>{k}</dt>
                            <dd>
                              {w
                                ? t("Tuần ", "Week ") + w
                                : t("Không có", "None")}
                            </dd>
                          </div>
                        ))}
                      </dl>
                      <details>
                        <summary>
                          {t("Nguồn và cách tính", "Sources and calculations")}
                        </summary>
                        <p>
                          {t("Dữ liệu giả lập", "Synthetic data")} ·{" "}
                          {USE_MOCK
                            ? t("Ngoại tuyến · Mock Adapter", "Offline · Mock Adapter")
                            : health?.sqlite_available
                              ? "weekly_cashflow_forecast"
                              : t("Bộ dữ liệu demo", "Demo dataset")}{" "}
                          · {selectedId}.{" "}
                          {t("Số dư thấp nhất là", "Lowest balance")}{" "}
                          {amount(gap.min_26w_bal_vnd)}.
                        </p>
                      </details>
                      <div className="note">
                        <b>
                          {role === "sme"
                            ? t("Thông tin tư vấn", "Advisory")
                            : t("Góc nhìn nội bộ", "Staff view")}
                        </b>
                        <p>
                          {current.decision &&
                          (role !== "sme" ||
                            current.governance.advice_visible) ? (
                            <span lang="vi">
                              {t("", "VI · ")}
                              {current.decision.headline_vi}
                            </span>
                          ) : (
                            t(
                              "Chưa có nội dung tư vấn được phép hiển thị.",
                              "No advice available to display.",
                            )
                          )}
                        </p>
                        <small>
                          {t(
                            "Nhu cầu vốn không phải số tiền được duyệt vay.",
                            "Funding need is not an approved loan amount.",
                          )}
                        </small>
                      </div>
                    </aside>
                  </div>

                  {/* D-13 Cold-Start ML Panel (clearly separated from deterministic B(k)) */}
                  {mlMeta && (
                    <article className="card" style={{ marginTop: 18 }}>
                      <div className="row" style={{ flexWrap: "wrap", gap: 10 }}>
                        <div>
                          <span className="cc-chip cc-chip-ai cc-mono">
                            <Sparkles aria-hidden="true" />
                            {t("D-13 · Chế độ 1 Cold-Start ML (không dùng CIC/BCTC, không PD)", "D-13 · Cold-Start ML Mode (no CIC/FS, no PD claim)")}
                          </span>
                          <h2 style={{ marginTop: 8 }}>
                            {t("Cashflow Health Score", "Cashflow Health Score")}:{" "}
                            <span className="cc-mono">{mlMeta.healthScore}/100</span>{" "}
                            <small style={{ display: "inline", color: "var(--muted)" }}>
                              ({t(mlMeta.healthTier, mlMeta.healthTierEn)})
                            </small>
                          </h2>
                        </div>
                        <span
                          className={`cc-chip ${mlMeta.anomalyFlag ? "cc-chip-ai" : "cc-chip-det"}`}
                        >
                          {mlMeta.anomalyFlag && <TriangleAlert aria-hidden="true" />}
                          {mlMeta.anomalyFlag
                            ? t("Cờ bất thường quá khứ (exploratory)", "Past-only anomaly (exploratory)")
                            : t("Sao kê quá khứ ổn định", "Past statements steady")}
                        </span>
                      </div>
                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                          gap: 12,
                          marginTop: 14,
                        }}
                      >
                        {mlMeta.factors.map((f) => (
                          <div
                            key={f.code}
                            style={{
                              padding: 12,
                              borderRadius: 14,
                              border: "1px solid var(--border)",
                              background: "var(--bg)",
                            }}
                          >
                            <div className="row" style={{ fontSize: 13, alignItems: "flex-start" }}>
                              <b>{t(f.labelVi, f.labelEn)}</b>
                              <span className="cc-mono" style={{ whiteSpace: "nowrap" }}>{f.score} ({f.weightPct}%)</span>
                            </div>
                            <div
                              style={{
                                height: 6,
                                borderRadius: 99,
                                background: "var(--border)",
                                overflow: "hidden",
                                marginBlock: 8,
                              }}
                            >
                              <div
                                style={{
                                  width: `${f.score}%`,
                                  height: "100%",
                                  background: f.score >= 70 ? "var(--line)" : f.score >= 50 ? "var(--gold)" : "var(--red)",
                                }}
                              />
                            </div>
                            <small>{t(f.noteVi, f.noteEn)}</small>
                          </div>
                        ))}
                      </div>
                      <p style={{ fontSize: 13, marginTop: 12 }}>
                        <b>{t("Mùa vụ 12 tháng:", "12m Seasonal:")}</b>{" "}
                        {t(mlMeta.seasonalSummaryVi, mlMeta.seasonalSummaryEn)}
                      </p>
                      <p style={{ fontSize: 13, marginTop: 6 }}>
                        <b>{t("Anomaly quá khứ (median/MAD):", "Past-only anomaly (median/MAD):")}</b>{" "}
                        {t(mlMeta.anomalySummaryVi, mlMeta.anomalySummaryEn)}{" "}
                        <em style={{ color: "var(--muted)" }}>
                          ({t(mlMeta.anomalyDisclaimerVi, mlMeta.anomalyDisclaimerEn)})
                        </em>
                      </p>
                    </article>
                  )}

                  {playbook && (
                    <article className="card" style={{ marginTop: 18 }}>
                      <span className="cc-chip cc-chip-det cc-mono">
                        D-14 · Next-Step Playbook · Live API
                      </span>
                      <h2 style={{ marginTop: 8 }}>{playbook.status_summary_vi}</h2>
                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                          gap: 12,
                          marginTop: 12,
                          fontSize: 13,
                        }}
                      >
                        <div>
                          <b>{t("Hành động ưu tiên", "Priority actions")}</b>
                          <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                            {playbook.priority_actions_vi.map((item, i) => (
                              <li key={i}>{item}</li>
                            ))}
                          </ul>
                        </div>
                        {playbook.fallback_options_vi.length > 0 && (
                          <div>
                            <b>{t("Phương án dự phòng", "Fallback options")}</b>
                            <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                              {playbook.fallback_options_vi.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {playbook.recheck_triggers_vi.length > 0 && (
                          <div>
                            <b>{t("Điều kiện đánh giá lại", "Recheck triggers")}</b>
                            <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                              {playbook.recheck_triggers_vi.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </article>
                  )}
                </>
              )}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}
