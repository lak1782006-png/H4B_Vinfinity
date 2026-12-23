import { project, type Scenario } from "../demo/offline";
import {
  CALL_NOTE_SAMPLES,
  USE_MOCK,
  parseMockCallNote,
  type DemoCaseId,
  type ParsedCallNote,
} from "../demo/mockAdapter";
import { useState, useRef, type FormEvent } from "react";
import { ChartNoAxesCombined, RotateCcw, Sparkles } from "lucide-react";
import { cashcompassApi, type AnalyzeResponse } from "../../api/cashcompassApi";
import { probeBackend, useBackendStatus } from "../../api/liveBridge";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { Comparison } from "./Comparison";
import { examples } from "./examples";

const initial = {
  weeks: "0",
  days: "0",
  percent: "0",
  equity: "0",
  invoice: "",
  bill: "",
};
type Draft = typeof initial;
type Run = { input: Draft; data: Scenario };

function shifted(date: string, days: number) {
  const d = new Date(date + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10).split("-").reverse().join("/");
}

export function Simulator({
  analysis,
  guided,
}: {
  analysis: AnalyzeResponse;
  guided: boolean;
}) {
  const t = useCopy(),
    { amount, short } = useMoney();
  const [form, edit] = useState(initial);
  const [runs, setRuns] = useState<Run[]>([]);
  const [result, show] = useState<Scenario | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [callNote, setCallNote] = useState("");
  const [parsed, setParsed] = useState<ParsedCallNote | null>(null);
  const [parsingNote, setParsingNote] = useState(false);
  const [simSource, setSimSource] = useState<"live" | "offline" | null>(null);
  const backend = useBackendStatus();
  const seq = useRef(0);
  const id = analysis.sme_id;
  const options = examples[id as keyof typeof examples];
  if (
    analysis.role !== "rm" ||
    !options ||
    analysis.governance.pinned_scenario_id ||
    analysis.cashflow_26w.length !== 26
  )
    return (
      <p role="status">
        {t(
          "Cần dự báo gốc đủ 26 tuần và chưa ghim kịch bản để so sánh.",
          "Comparison requires a full 26-week baseline without a pinned scenario.",
        )}
      </p>
    );
  const need = analysis.gap_metrics.need_with_buffer_26w_vnd;
  const weeks = Number(form.weeks),
    days = Number(form.days);
  const equity = Math.round(Number(form.equity) * 1e6);
  const invoice = options.invoice_id.find((v) => v.id === form.invoice);
  const bill = options.bill_id.find((v) => v.id === form.bill);
  function change(patch: Partial<Draft>) {
    seq.current++;
    setLoading(false);
    edit((prev) => ({ ...prev, ...patch }));
    show(null);
    setError("");
  }
  async function run(event: FormEvent) {
    event.preventDefault();
    const request = ++seq.current;
    setLoading(true);
    show(null);
    setError("");
    try {
      const payload = {
        ar_delay_weeks: weeks,
        invoice_id: weeks && invoice ? invoice.id : null,
        supplier_extension_days: days,
        bill_id: days && bill ? bill.id : null,
        revenue_shock_pct: Number(form.percent),
        owner_equity_vnd: equity,
      };
      let data: Scenario;
      let usedLive = false;
      if (!USE_MOCK) {
        data = await cashcompassApi.simulateWhatIf(id, payload, "rm");
        usedLive = true;
      } else {
        const liveHealth = await probeBackend();
        if (liveHealth) {
          try {
            data = await cashcompassApi.simulateWhatIf(id, payload, "rm");
            usedLive = true;
          } catch {
            data = project(analysis, payload);
          }
        } else {
          data = project(analysis, payload);
        }
      }
      setSimSource(usedLive ? "live" : "offline");
      if (request !== seq.current) return;
      if (
        data.sme_id !== id ||
        data.base_need_vnd !== need ||
        !Number.isFinite(data.adjusted_need_vnd) ||
        data.cashflow_26w.length !== 26 ||
        data.cashflow_26w.some(
          (w, i) => w.tuan !== i + 1 || !Number.isFinite(w.so_du_cuoi_vnd),
        )
      ) {
        setError(
          t(
            "Dữ liệu không khớp dự báo gốc. Hãy tải lại hồ sơ.",
            "Baseline mismatch or incomplete data. Reload the case.",
          ),
        );
        return;
      }
      setRuns((prev) =>
        [
          { data, input: form },
          ...prev.filter((r) => r.data.scenario_id !== data.scenario_id),
        ].slice(0, 4),
      );
      show(data);
    } catch (e) {
      if (request === seq.current)
        setError(
          t("Chưa tính được kịch bản. ", "Could not calculate. ") +
            (e instanceof Error ? e.message : ""),
        );
    } finally {
      if (request === seq.current) setLoading(false);
    }
  }
  async function extractCallNote() {
    const clean = callNote.trim();
    if (!clean) return;
    setParsingNote(true);
    try {
      const liveHealth = await probeBackend();
      if (liveHealth) {
        const res = await cashcompassApi.parseCallNote(id, clean, "rm_01", "rm");
        const adj = res.extracted_adjustments;
        const patch: ParsedCallNote["patch"] = {};
        if (adj.ar_delay_weeks > 0) patch.weeks = String(adj.ar_delay_weeks);
        if (adj.supplier_extension_days > 0) patch.days = String(adj.supplier_extension_days);
        if (adj.revenue_shock_pct !== 0) patch.percent = String(adj.revenue_shock_pct);
        if (adj.owner_equity_vnd > 0) patch.equity = String(Math.round(adj.owner_equity_vnd / 1e6));
        if (adj.invoice_id && adj.ar_delay_weeks > 0) patch.invoice = adj.invoice_id;
        if (adj.bill_id && adj.supplier_extension_days > 0) patch.bill = adj.bill_id;
        if (Object.keys(patch).length > 0) {
          change({ ...initial, invoice: "", bill: "", ...patch });
        }
        const defaultWarn =
          "Đã tự động điền vào biểu mẫu mô phỏng (chưa ghi đè dữ liệu gốc).";
        setParsed({
          rawNote: clean,
          isolatedUserInput: true,
          confidenceLabelVi: `Live FastAPI · POST /api/v1/cases/${id}/call-note`,
          confidenceLabelEn: `Live FastAPI · POST /api/v1/cases/${id}/call-note`,
          summaryVi: `Đã trích xuất kịch bản ${res.suggested_scenario_id} từ ghi chú đã che PII: ${res.pii_masked_note}`,
          summaryEn: `Extracted scenario ${res.suggested_scenario_id} from PII-masked note: ${res.pii_masked_note}`,
          warningsVi: res.warnings.length ? res.warnings : [defaultWarn],
          warningsEn: res.warnings.length ? res.warnings : ["Auto-loaded into scenario form (baseline untouched)."],
          patch,
        });
        return;
      }
    } catch {
      // Fallback cleanly to offline parser
    } finally {
      setParsingNote(false);
    }
    const fallbackParsed = parseMockCallNote(id, clean);
    if (Object.keys(fallbackParsed.patch).length > 0) {
      change({ ...initial, invoice: "", bill: "", ...fallbackParsed.patch });
    }
    setParsed(fallbackParsed);
  }
  const label = (d: Draft) =>
    [
      +d.weeks > 0
        ? (d.invoice || t("Tất cả khoản thu", "All receipts")) +
          " +" +
          +d.weeks * 7 +
          t(" ngày", " days")
        : "",
      +d.days > 0 ? d.bill + " +" + d.days + t(" ngày", " days") : "",
      +d.percent ? t("Thu ", "Receipts ") + d.percent + "%" : "",
      +d.equity ? t("Vốn ", "Equity ") + short(+d.equity * 1e6) : "",
    ]
      .filter(Boolean)
      .join(" · ") || t("Dự báo gốc", "Baseline");
  return (
    <div className="simulator live">
      <div className="card" style={{ marginBottom: 16, background: "var(--ai-soft)", borderColor: "color-mix(in srgb, var(--ai) 35%, transparent)" }}>
        <div className="row" style={{ flexWrap: "wrap", gap: 8, marginBottom: 8 }}>
          <span className="cc-chip cc-chip-ai cc-mono">
            <Sparkles aria-hidden="true" />
            {backend.online
              ? t("AI Call-Note Parser (BF-03 · Live API)", "AI Call-Note Parser (BF-03 · Live API)")
              : t("AI Call-Note Parser (BF-03 · Offline)", "AI Call-Note Parser (BF-03 · Offline)")}
          </span>
          <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
            {(CALL_NOTE_SAMPLES[id as DemoCaseId] ?? []).map((smp) => (
              <button
                key={smp.labelVi}
                type="button"
                style={{ fontSize: 12, padding: "4px 10px" }}
                onClick={() => {
                  setCallNote(smp.text);
                  setParsed(null);
                }}
              >
                {t(smp.labelVi, smp.labelEn)}
              </button>
            ))}
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <input
            type="text"
            value={callNote}
            onChange={(e) => setCallNote(e.target.value)}
            placeholder={t(
              "Dán ghi chú cuộc gọi RM (vd: khách báo hóa đơn AR-SME1091-0061 trễ 14 ngày)…",
              "Paste an RM call note (e.g., invoice AR-SME1091-0061 delayed 14 days)…",
            )}
            style={{
              flex: 1,
              minWidth: 240,
              padding: "10px 14px",
              borderRadius: 14,
              border: "1px solid var(--border)",
              background: "var(--surface)",
              color: "var(--ink)",
              font: "inherit",
            }}
          />
          <button
            type="button"
            disabled={!callNote.trim() || parsingNote}
            onClick={() => void extractCallNote()}
          >
            <Sparkles aria-hidden="true" />
            {parsingNote
              ? t("Đang trích xuất…", "Extracting…")
              : t("Trích xuất What-If", "Extract What-If")}
          </button>
        </div>
        {parsed && (
          <div style={{ marginTop: 10, padding: "10px 12px", borderRadius: 12, background: "var(--surface)", border: "1px solid var(--border)", fontSize: 13 }}>
            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              <b className="cc-mono">{t(parsed.confidenceLabelVi, parsed.confidenceLabelEn)}</b>
              <span className="cc-chip cc-chip-sme cc-mono">
                {t("Số user nhập đã cách ly", "Isolated user input")}
              </span>
            </div>
            <p style={{ marginTop: 6 }}>{t(parsed.summaryVi, parsed.summaryEn)}</p>
            <small>{t(parsed.warningsVi[0], parsed.warningsEn[0])}</small>
            {Object.keys(parsed.patch).length > 0 && (
              <div className="row" style={{ marginTop: 8, gap: 8, flexWrap: "wrap" }}>
                <span className="cc-chip cc-chip-det cc-mono" style={{ fontSize: 11 }}>
                  {t("✓ Đã tự động điền (chưa ghi đè gốc)", "✓ Auto-loaded (baseline untouched)")}
                </span>
                <button
                  type="button"
                  style={{ fontSize: 12, padding: "5px 10px" }}
                  onClick={() => {
                    change({ ...initial, invoice: "", bill: "" });
                    setParsed(null);
                  }}
                >
                  {t("Hoàn tác trích xuất", "Undo extraction")}
                </button>
              </div>
            )}
          </div>
        )}
      </div>
      <div className="sim-layout">
        <form className="sim-controls" onSubmit={run}>
          {guided && (id === "SME1091" || id === "SME1338") && (
            <div className="presets">
              <b>
                {t(
                  "Chọn mẫu rồi bấm Tính kịch bản",
                  "Pick a preset, then run the scenario",
                )}
              </b>
              {id === "SME1091" ? (
                <>
                  <button
                    type="button"
                    onClick={() =>
                      change({
                        ...initial,
                        weeks: "2",
                        invoice: "AR-SME1091-0061",
                      })
                    }
                  >
                    {t("Một hóa đơn +14 ngày", "One invoice +14 days")}
                  </button>
                  <button
                    type="button"
                    onClick={() => change({ ...initial, weeks: "2" })}
                  >
                    {t("Tất cả +14 ngày", "All receipts +14 days")}
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() =>
                    change({ ...initial, days: "15", bill: "AP-SME1338-0037" })
                  }
                >
                  {t("Gia hạn 15 ngày", "Extend by 15 days")}
                </button>
              )}
            </div>
          )}
          <h3>{t("Thay đổi giả định", "Change assumptions")}</h3>
          <div className="assumption">
            <label>
              {t("Phạm vi thu tiền", "Receipt scope")}
              <select
                value={form.invoice}
                onChange={(e) => change({ invoice: e.target.value })}
              >
                <option value="">
                  {t("Tất cả khoản thu", "All receipts")}
                </option>
                {options.invoice_id.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.id} · {short(r.amount)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {t("Trễ (tuần)", "Delay (weeks)")}
              <input
                name="weeks"
                type="number"
                required
                min="0"
                max="12"
                value={form.weeks}
                onChange={(e) => change({ weeks: e.target.value })}
              />
            </label>
          </div>
          {invoice && weeks > 0 && weeks <= 12 && (
            <small>
              {shifted(invoice.date, 0)} → {shifted(invoice.date, weeks * 7)}
            </small>
          )}
          <div className="assumption">
            <label>
              {t("Hóa đơn nhà cung cấp", "Supplier bill")}
              <select
                value={form.bill}
                required={days > 0}
                onChange={(e) => change({ bill: e.target.value })}
              >
                <option value="">
                  {t("Chọn hóa đơn để gia hạn", "Select bill to extend")}
                </option>
                {options.bill_id.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.id} · {short(r.amount)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {t("Gia hạn (ngày)", "Extra days")}
              <input
                name="days"
                type="number"
                required
                min="0"
                max="90"
                value={form.days}
                onChange={(e) => change({ days: e.target.value })}
              />
            </label>
          </div>
          {bill && days > 0 && days <= 90 && (
            <small>
              {shifted(bill.date, 0)} → {shifted(bill.date, days)}
            </small>
          )}
          <div className="assumption equal">
            <label>
              {t("Thay đổi dòng thu (%)", "Receipts change (%)")}
              <input
                type="number"
                name="percent"
                min="-50"
                max="50"
                required
                step="0.1"
                value={form.percent}
                onChange={(e) => change({ percent: e.target.value })}
              />
            </label>
            <label>
              {t("Vốn thêm (triệu ₫)", "Equity (VND m)")}
              <input
                type="number"
                name="equity"
                required
                min="0"
                max="500000"
                step="0.000001"
                value={form.equity}
                onChange={(e) => change({ equity: e.target.value })}
              />
            </label>
          </div>
          <small>
            {t(
              "Tỷ lệ áp dụng cho toàn bộ dòng thu. Vốn chủ được cộng vào số dư đầu kỳ. Chỉ liệt kê một số hóa đơn mẫu.",
              "The percentage applies to all inflows. Owner funds increase opening cash. Only sample invoices are listed.",
            )}
          </small>
          <p className="sim-hint">{label(form)}</p>
          <div className="sim-actions">
            <button className="button" disabled={loading} type="submit">
              <ChartNoAxesCombined />
              {loading
                ? t("Đang tính…", "Calculating…")
                : t("Tính kịch bản", "Run scenario")}
            </button>
            <button
              className="clear"
              type="button"
              onClick={() => change(initial)}
            >
              <RotateCcw />
              {t("Đặt lại", "Reset")}
            </button>
          </div>
          {error && (
            <p className="loss" role="alert">
              {error}
            </p>
          )}
        </form>
        <div className="sim-view" aria-busy={loading}>
          {result ? (
            <>
              <Comparison
                base={analysis.cashflow_26w.map((p) => p.so_du_cuoi_vnd)}
                next={result.cashflow_26w.map((p) => p.so_du_cuoi_vnd)}
                baseNeed={need}
                need={result.adjusted_need_vnd}
                outside={result.beyond_w26_inflows_vnd || 0}
              />
              <div className="sim-warning">
                <small>
                  {result.scenario_id} · {t("Chưa ghim", "Not pinned")}
                  {simSource === "live" ? " · Live API" : simSource === "offline" ? " · Offline" : ""}
                </small>
                {result.adjusted_need_date && (
                  <p>
                    {t("Ngày cần vốn theo API", "API need date")} ·{" "}
                    {shifted(result.adjusted_need_date, 0)}
                  </p>
                )}
                <p>
                  {t(
                    "Xác minh lại ngày thu, nguồn trả và chi phí trước khi dùng kết quả. Gia hạn cần nhà cung cấp đồng ý.",
                    "Recheck receipt dates, repayment sources and costs. Extensions require supplier consent.",
                  )}
                </p>
                {result.limited?.map((item) => (
                  <p key={item.id}>
                    {item.id} ·{" "}
                    {t(
                      "Giá trị hóa đơn vượt dự báo tuần. Chỉ dời",
                      "Invoice exceeds the weekly forecast. Amount shifted",
                    )}{" "}
                    {amount(item.amount)}.
                  </p>
                ))}
                {result.selector_warnings?.map((w, i) => (
                  <p key={i} lang="vi">
                    {w}
                  </p>
                ))}
                {result.beyond_w26_liabilities?.map((w, i) => (
                  <p key={i}>
                    {t("Nghĩa vụ sau tuần 26", "Liability beyond week 26")} ·{" "}
                    {String(w.bill_id)} · {amount(Number(w.amount_vnd))}
                  </p>
                ))}
              </div>
            </>
          ) : (
            <div className="sim-empty">
              <ChartNoAxesCombined />
              <b>
                {t("Nhu cầu vốn gốc", "Baseline need")} · {amount(need)}
              </b>
              <p>
                {t(
                  "Kiểm tra giả định rồi bấm Tính kịch bản để so sánh 26 tuần. Mỗi lần tính đều bắt đầu từ dữ liệu gốc.",
                  "Review the inputs and run a scenario to compare 26 weeks. Each run starts from the original data.",
                )}
              </p>
            </div>
          )}
        </div>
      </div>
      {runs.length > 0 && (
        <div className="saved">
          <div className="row">
            <b>
              {t(
                "4 lần tính gần nhất trong hồ sơ",
                "Up to four recent scenarios",
              )}
            </b>
            <button className="clear" onClick={() => setRuns([])}>
              {t("Xóa danh sách", "Clear list")}
            </button>
          </div>
          {runs.map(({ data, input }) => (
            <button
              key={data.scenario_id}
              aria-pressed={result?.scenario_id === data.scenario_id}
              onClick={() => {
                change(input);
                show(data);
              }}
            >
              <span>{label(input)}</span>
              <strong>{amount(data.adjusted_need_vnd)}</strong>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
