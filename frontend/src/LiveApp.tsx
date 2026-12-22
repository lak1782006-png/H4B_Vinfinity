import { useEffect, useState } from "react";
import {
  cashcompassApi,
  getApiBaseUrl,
  setApiBaseUrl,
  type AnalyzeResponse,
  type ApiRequestOptions,
  type AuditLogResponse,
  type CaseListItem,
  type ChatResponse,
  type ConsentType,
  type HealthResponse,
  type NextStepPlaybook,
  type Persona,
  type ReportResponse,
  type Role,
  type WhatIfResponse,
} from "./api/cashcompassApi";
import "./styles/workspace.css";
import "./styles/navigation.css";
import "./styles/live.css";

const fmtVnd = (v: unknown): string =>
  typeof v === "number" && Number.isFinite(v) ? `${v.toLocaleString("vi-VN")} VND` : "—";

const fmtVal = (v: unknown): string => {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "number" && Number.isFinite(v)) return v.toLocaleString("vi-VN");
  if (typeof v === "boolean") return v ? "Có" : "Không";
  return String(v);
};

function makeIdempotencyKey(prefix: string): string {
  const rand =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  return `${prefix}-${rand}`;
}

function readNextStepPlaybook(analysis: AnalyzeResponse): NextStepPlaybook | null {
  if (!analysis.decision) return null;
  const raw = analysis.trace?.next_step_playbook;
  if (!raw || typeof raw !== "object") return null;
  const obj = raw as Partial<NextStepPlaybook>;
  if (typeof obj.status_summary_vi !== "string" || !Array.isArray(obj.priority_actions_vi)) {
    return null;
  }
  return {
    capability: typeof obj.capability === "string" ? obj.capability : "decision_robust_next_steps",
    review_status: obj.review_status ?? analysis.governance.review_status,
    outcome: obj.outcome ?? null,
    status_summary_vi: obj.status_summary_vi,
    option_labels_vi: Array.isArray(obj.option_labels_vi) ? obj.option_labels_vi : [],
    priority_actions_vi: obj.priority_actions_vi,
    fallback_options_vi: Array.isArray(obj.fallback_options_vi) ? obj.fallback_options_vi : [],
    recheck_triggers_vi: Array.isArray(obj.recheck_triggers_vi) ? obj.recheck_triggers_vi : [],
    guardrail_note_vi: typeof obj.guardrail_note_vi === "string" ? obj.guardrail_note_vi : "",
  };
}

function isValidAnalyzeResponse(data: unknown, expectedSmeId: string): data is AnalyzeResponse {
  if (!data || typeof data !== "object") return false;
  const d = data as Partial<AnalyzeResponse>;
  return (
    typeof d.sme_id === "string" &&
    d.sme_id.toUpperCase() === expectedSmeId.toUpperCase() &&
    !!d.gap_metrics &&
    typeof d.gap_metrics === "object" &&
    Array.isArray(d.cashflow_26w) &&
    !!d.governance &&
    typeof d.governance === "object"
  );
}

export default function LiveApp({ embedded = false }: { embedded?: boolean }) {
  const [apiUrlInput, setApiUrlInput] = useState<string>(() => getApiBaseUrl());
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [role, setRole] = useState<Role>("rm");
  const [actorSmeId, setActorSmeId] = useState<string>("");

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const [cases, setCases] = useState<CaseListItem[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [activeScenarioId, setActiveScenarioId] = useState<string | undefined>(undefined);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [audit, setAudit] = useState<AuditLogResponse | null>(null);

  // What-If & Call-Note state
  const [callNote, setCallNote] = useState("");
  const [callNoteWarnings, setCallNoteWarnings] = useState<string[]>([]);
  const [arDelayWeeks, setArDelayWeeks] = useState(0);
  const [supplierExtDays, setSupplierExtDays] = useState(0);
  const [revenueShockPct, setRevenueShockPct] = useState(0);
  const [ownerEquityVnd, setOwnerEquityVnd] = useState(0);
  const [invoiceId, setInvoiceId] = useState("");
  const [billId, setBillId] = useState("");
  const [whatIfResult, setWhatIfResult] = useState<WhatIfResponse | null>(null);

  // AI Chat state
  const [persona, setPersona] = useState<Persona>("credit_reviewer");
  const [chatMessage, setChatMessage] = useState("");
  const [chatResult, setChatResult] = useState<ChatResponse | null>(null);

  // Maker-Checker state
  const [makerId, setMakerId] = useState("rm_01");
  const [narrative, setNarrative] = useState("Trình thẩm định phương án từ dữ liệu hệ thống.");
  const [r19bVerified, setR19bVerified] = useState(false);
  const [checkerId, setCheckerId] = useState("checker_02");
  const [checkerAction, setCheckerAction] = useState<"APPROVE" | "REJECT" | "REQUEST_CHANGES">(
    "APPROVE",
  );
  const [checkerComment, setCheckerComment] = useState("");
  const [reviewDate, setReviewDate] = useState("");

  useEffect(() => {
    setPersona(role === "sme" ? "hkd_owner" : "credit_reviewer");
  }, [role]);

  const requestOpts = (extra?: Partial<ApiRequestOptions>): ApiRequestOptions => ({
    ...(role === "sme" && actorSmeId.trim() ? { actorSmeId: actorSmeId.trim().toUpperCase() } : {}),
    ...extra,
  });

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setStatusMsg("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra khi gọi API.");
    } finally {
      setBusy(false);
    }
  };

  const clearCaseDetails = () => {
    setAnalysis(null);
    setReport(null);
    setAudit(null);
    setWhatIfResult(null);
    setChatResult(null);
    setCallNoteWarnings([]);
    setActiveScenarioId(undefined);
  };

  const loadCases = async (overrideRole: Role = role) => {
    setCases([]);
    const res = await cashcompassApi.listCases(
      true,
      overrideRole,
      overrideRole === "sme" && actorSmeId.trim()
        ? { actorSmeId: actorSmeId.trim().toUpperCase() }
        : undefined,
    );
    if (!res || !Array.isArray(res.cases) || !res.cases.every((c) => c && typeof c.sme_id === "string")) {
      throw new Error("Cấu trúc danh sách hồ sơ từ API không hợp lệ.");
    }
    setCases(res.cases);
  };

  const connectAndCheck = async () => {
    await run(async () => {
      const normalized = setApiBaseUrl(apiUrlInput);
      setApiUrlInput(normalized);
      setHealth(null);
      setCases([]);
      clearCaseDetails();
      const h = await cashcompassApi.getHealth();
      if (!h || h.status !== "ok" || typeof h.version !== "string") {
        throw new Error("Phản hồi /api/v1/health không hợp lệ.");
      }
      setHealth(h);
      await loadCases(role);
      setStatusMsg(`Đã kết nối FastAPI ${h.version} (${h.contract_mode}).`);
    });
  };

  const openCase = async (smeId: string, scenarioId?: string, overrideRole: Role = role) => {
    setSelectedId(smeId);
    setAnalysis(null);
    setReport(null);
    setAudit(null);
    if (!scenarioId) {
      setWhatIfResult(null);
      setChatResult(null);
      setActiveScenarioId(undefined);
    }
    await run(async () => {
      const opts =
        overrideRole === "sme" && actorSmeId.trim()
          ? { actorSmeId: actorSmeId.trim().toUpperCase() }
          : undefined;
      const a = await cashcompassApi.analyzeCase(smeId, overrideRole, scenarioId, opts);
      if (!isValidAnalyzeResponse(a, smeId)) {
        throw new Error("Phản hồi phân tích hồ sơ không đúng cấu trúc hoặc sai mã hồ sơ.");
      }
      setAnalysis(a);
      setActiveScenarioId(scenarioId);
      setStatusMsg(`Đã tải phân tích ${a.sme_id} (${a.governance.review_status}).`);
    });
  };

  const handleConsent = async (consentType: ConsentType, granted: boolean) => {
    if (!selectedId) return;
    if (!granted && !window.confirm(`Rút quyền '${consentType}' và khóa hiển thị tư vấn?`)) return;
    await run(async () => {
      const actorId = role === "sme" ? actorSmeId.trim() || "sme_owner_01" : makerId.trim() || "rm_01";
      const resp = await cashcompassApi.updateConsent(
        selectedId,
        {
          consent_type: consentType,
          granted,
          actor_id: actorId,
          note: granted ? "Cấp quyền từ Live API UI" : "Rút quyền từ Live API UI",
        },
        requestOpts({ idempotencyKey: makeIdempotencyKey(`consent-${selectedId}-${consentType}`) }),
      );
      setStatusMsg(resp.message_vi);
      const a = await cashcompassApi.analyzeCase(selectedId, role, activeScenarioId, requestOpts());
      if (!isValidAnalyzeResponse(a, selectedId)) {
        throw new Error("Phản hồi sau khi cập nhật quyền không hợp lệ.");
      }
      setAnalysis(a);
      setReport(null);
    });
  };

  const handleParseCallNote = async () => {
    if (!selectedId || !callNote.trim()) return;
    await run(async () => {
      const parsed = await cashcompassApi.parseCallNote(
        selectedId,
        callNote.trim(),
        role === "sme" ? actorSmeId.trim() || "sme_owner_01" : makerId.trim() || "rm_01",
        role,
        requestOpts(),
      );
      const adj = parsed.extracted_adjustments;
      setArDelayWeeks(adj.ar_delay_weeks ?? 0);
      setSupplierExtDays(adj.supplier_extension_days ?? 0);
      setRevenueShockPct(adj.revenue_shock_pct ?? 0);
      setOwnerEquityVnd(adj.owner_equity_vnd ?? 0);
      setInvoiceId(adj.invoice_id ?? "");
      setBillId(adj.bill_id ?? "");
      setCallNoteWarnings(Array.isArray(parsed.warnings) ? parsed.warnings : []);
      setStatusMsg(`Đã che PII & trích xuất tham số What-If (${parsed.suggested_scenario_id}).`);
    });
  };

  const handleWhatIf = async () => {
    if (!selectedId) return;
    await run(async () => {
      const res = await cashcompassApi.simulateWhatIf(
        selectedId,
        {
          ar_delay_weeks: arDelayWeeks,
          supplier_extension_days: supplierExtDays,
          revenue_shock_pct: revenueShockPct,
          owner_equity_vnd: ownerEquityVnd,
          invoice_id: invoiceId.trim() || null,
          bill_id: billId.trim() || null,
          note: callNote.trim(),
        },
        role,
        requestOpts(),
      );
      setWhatIfResult(res);
      setStatusMsg(`Đã chạy mô phỏng What-If (${res.scenario_id}).`);
    });
  };

  const handleChat = async () => {
    if (!selectedId || !chatMessage.trim()) return;
    await run(async () => {
      const res = await cashcompassApi.chatWithAgent(
        selectedId,
        {
          role,
          persona,
          message: chatMessage.trim(),
          scenario_id: activeScenarioId ?? null,
        },
        requestOpts(),
      );
      setChatResult(res);
      setStatusMsg(`Đã nhận phản hồi AI (${res.guardrails.provider_used}).`);
    });
  };

  const handleSubmitReview = async () => {
    if (!selectedId) return;
    await run(async () => {
      const res = await cashcompassApi.submitReview(
        selectedId,
        {
          maker_id: makerId.trim(),
          narrative: narrative.trim(),
          scenario_id: activeScenarioId ?? null,
          r19b_a01_verified: r19bVerified,
        },
        requestOpts({ idempotencyKey: makeIdempotencyKey(`submit-${selectedId}`) }),
      );
      setStatusMsg(res.message_vi);
      const a = await cashcompassApi.analyzeCase(selectedId, role, activeScenarioId, requestOpts());
      if (!isValidAnalyzeResponse(a, selectedId)) {
        throw new Error("Phản hồi phân tích sau khi trình duyệt không hợp lệ.");
      }
      setAnalysis(a);
    });
  };

  const handleDecideReview = async () => {
    if (!selectedId || !analysis) return;
    await run(async () => {
      const res = await cashcompassApi.decideReview(
        selectedId,
        {
          checker_id: checkerId.trim(),
          action: checkerAction,
          comment: checkerComment.trim(),
          r19b_a01_verified: r19bVerified,
          review_date: reviewDate.trim() || null,
          expected_fingerprint_sha256: analysis.governance.input_fingerprint_sha256,
          expected_authority_generation: analysis.governance.authority_generation,
        },
        requestOpts({ idempotencyKey: makeIdempotencyKey(`decide-${selectedId}-${checkerAction}`) }),
      );
      setStatusMsg(res.message_vi);
      const a = await cashcompassApi.analyzeCase(selectedId, role, activeScenarioId, requestOpts());
      if (!isValidAnalyzeResponse(a, selectedId)) {
        throw new Error("Phản hồi phân tích sau khi quyết định không hợp lệ.");
      }
      setAnalysis(a);
    });
  };

  const handleLoadAudit = async () => {
    if (!selectedId) return;
    await run(async () => {
      const log = await cashcompassApi.getAuditLog(selectedId, role, requestOpts());
      setAudit(log);
      setStatusMsg(
        log.chain_valid
          ? `Chuỗi audit SHA-256 hợp lệ (${log.entries.length} bản ghi).`
          : "Cảnh báo: Chuỗi audit SHA-256 không hợp lệ!",
      );
    });
  };

  const handleLoadReport = async () => {
    if (!selectedId) return;
    await run(async () => {
      const rep = await cashcompassApi.getReport(selectedId, role, requestOpts());
      setReport(rep);
      setStatusMsg(`Đã tải báo cáo chính thức ${rep.sme_id}.`);
    });
  };

  const preApprovalSme =
    role === "sme" && analysis !== null && !analysis.governance.advice_visible;
  const playbook = analysis ? readNextStepPlaybook(analysis) : null;

  return (
    <main className="live wrap">
      <header className="live-head">
        <div>
          <strong>CashCompass · Live API</strong>
          <p className="live-sub">
            Kết nối trực tiếp FastAPI <code>/api/v1/*</code> · Không dùng dữ liệu mẫu
          </p>
        </div>
        <div className="live-actions">
          {embedded && (
            <a className="button" href="#overview">
              ← Tổng quan
            </a>
          )}
          {health && (
            <span className="live-badge ok">
              {health.version} · {health.contract_mode} · SQLite:{" "}
              {health.sqlite_available ? "Có" : "Fallback"}
            </span>
          )}
        </div>
      </header>

      <section className="card live-section">
        <h2>1. Kết nối &amp; Vai trò</h2>
        <div className="live-grid">
          <label>
            API Base URL
            <input
              type="url"
              value={apiUrlInput}
              onChange={(e) => setApiUrlInput(e.target.value)}
              placeholder="http://localhost:8000"
            />
          </label>
          <label>
            Vai trò (Role)
            <select
              value={role}
              onChange={(e) => {
                const nextRole = e.target.value as Role;
                setRole(nextRole);
                clearCaseDetails();
                setSelectedId("");
              }}
            >
              <option value="rm">RM (Cán bộ quan hệ KH)</option>
              <option value="credit_checker">Credit Checker (Kiểm duyệt)</option>
              <option value="sme">SME / Chủ hộ kinh doanh</option>
            </select>
          </label>
          {role === "sme" && (
            <label>
              X-Actor-SME-ID
              <input
                value={actorSmeId}
                onChange={(e) => setActorSmeId(e.target.value.toUpperCase())}
                placeholder="VD: SME0009"
              />
            </label>
          )}
        </div>
        <div className="live-actions">
          <button type="button" disabled={busy} onClick={() => void connectAndCheck()}>
            Kết nối / Kiểm tra
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(() => loadCases(role))}
          >
            Tải danh sách hồ sơ
          </button>
        </div>
      </section>

      {busy && (
        <p role="status" className="live-status">
          Đang gọi FastAPI…
        </p>
      )}
      {error && (
        <p role="alert" className="live-error">
          {error}
        </p>
      )}
      {statusMsg && !error && <p className="live-ok">{statusMsg}</p>}

      <section className="card live-section">
        <h2>2. Danh sách hồ sơ (/api/v1/cases)</h2>
        {!cases.length ? (
          <p className="live-muted">
            Chưa có dữ liệu hồ sơ. Hãy bấm &ldquo;Kết nối / Kiểm tra&rdquo; để gọi backend.
          </p>
        ) : (
          <div className="live-table">
            <table>
              <thead>
                <tr>
                  <th>Mã hồ sơ</th>
                  <th>Loại hình / Ngành</th>
                  <th>Nhu cầu kèm đệm</th>
                  <th>Số ngày còn lại</th>
                  <th>Khuyến nghị</th>
                  <th>Trạng thái duyệt</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {cases.map((c) => (
                  <tr key={c.sme_id}>
                    <td>
                      <strong>{c.sme_id}</strong>
                    </td>
                    <td>
                      {c.loai_hinh} · {c.nganh}
                    </td>
                    <td>{fmtVnd(c.need_with_buffer_26w_vnd)}</td>
                    <td>{fmtVal(c.days_until_need_date)}</td>
                    <td>{c.recommendation_type ?? "Đã khóa (pre-approval)"}</td>
                    <td>{c.review_status}</td>
                    <td>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void openCase(c.sme_id)}
                      >
                        Mở hồ sơ
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {analysis && (
        <>
          <section className="card live-section">
            <div className="live-row-between">
              <h2>
                3. Phân tích {analysis.sme_id} ({analysis.role})
              </h2>
              <button
                type="button"
                disabled={busy}
                onClick={() => void openCase(analysis.sme_id, activeScenarioId)}
              >
                Tải lại
              </button>
            </div>

            <div className="live-meta-grid">
              <div className="live-stat">
                <span>Trạng thái duyệt</span>
                <strong>{analysis.governance.review_status}</strong>
              </div>
              <div className="live-stat">
                <span>Hiển thị tư vấn</span>
                <strong>{analysis.governance.advice_visible ? "Đã mở" : "Đang khóa"}</strong>
              </div>
              <div className="live-stat">
                <span>SLA / Fingerprint</span>
                <strong>
                  SLA: {analysis.governance.sla_deadline_ok ? "Đạt" : "Khóa"} · FP:{" "}
                  {analysis.governance.fingerprint_matches ? "Khớp" : "Lệch"}
                </strong>
              </div>
              <div className="live-stat">
                <span>Revision / Generation</span>
                <strong>
                  r{analysis.governance.revision} / g{analysis.governance.authority_generation}
                </strong>
              </div>
            </div>

            <h3>Ủy quyền dữ liệu (Consent C1 / C2)</h3>
            <div className="live-actions">
              {(["customer_data", "cic_app_c1", "cic_legal_c2"] as ConsentType[]).map((ct) => {
                const granted = analysis.governance.consent[ct];
                return (
                  <button
                    key={ct}
                    type="button"
                    disabled={busy}
                    onClick={() => void handleConsent(ct, !granted)}
                  >
                    {ct}: {granted ? "Đã cấp (Bấm để rút)" : "Chưa cấp (Bấm để cấp)"}
                  </button>
                );
              })}
            </div>

            <h3>Chỉ số khoảng trống dòng tiền 26 tuần</h3>
            <div className="live-meta-grid">
              <div className="live-stat">
                <span>Nhu cầu kèm đệm</span>
                <strong>{fmtVnd(analysis.gap_metrics.need_with_buffer_26w_vnd)}</strong>
              </div>
              <div className="live-stat">
                <span>Thâm hụt thực tế</span>
                <strong>{fmtVnd(analysis.gap_metrics.factual_deficit_26w_vnd)}</strong>
              </div>
              <div className="live-stat">
                <span>Đệm an toàn</span>
                <strong>{fmtVnd(analysis.gap_metrics.safety_buffer_vnd)}</strong>
              </div>
              <div className="live-stat">
                <span>Ngày cần vốn / Hồi phục</span>
                <strong>
                  {analysis.gap_metrics.need_date ?? "—"} · W
                  {analysis.gap_metrics.recovery_week ?? "—"}
                </strong>
              </div>
            </div>

            <details className="live-details">
              <summary>Bảng dòng tiền 26 tuần &amp; CFaR (P50 / P90 / P95)</summary>
              <div className="live-table">
                <table>
                  <thead>
                    <tr>
                      <th>Tuần</th>
                      <th>Cuối kỳ (VND)</th>
                      <th>Đệm an toàn</th>
                      <th>CFaR P50</th>
                      <th>CFaR P90</th>
                      <th>CFaR P95</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.cashflow_26w.map((w) => (
                      <tr key={w.tuan}>
                        <td>W{w.tuan}</td>
                        <td>{fmtVal(w.so_du_cuoi_vnd)}</td>
                        <td>{fmtVal(w.safety_buffer_vnd)}</td>
                        <td>{fmtVal(w.cfar_p50_vnd)}</td>
                        <td>{fmtVal(w.cfar_p90_vnd)}</td>
                        <td>{fmtVal(w.cfar_p95_vnd)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>

            <h3>Tín hiệu ML Cold-Start ({analysis.ml_signals.model_status})</h3>
            <ul className="live-list">
              <li>
                <strong>Cashflow Health Score:</strong>{" "}
                {analysis.ml_signals.alt_credit_risk.cashflow_health_score !== null
                  ? `${analysis.ml_signals.alt_credit_risk.cashflow_health_score}/100`
                  : "—"}
              </li>
              <li>
                <strong>Mùa vụ lịch sử:</strong> {analysis.ml_signals.seasonal_overlay.summary_vi}
              </li>
              <li>
                <strong>Sàng lọc bất thường:</strong>{" "}
                {analysis.ml_signals.anomaly_detector.summary_vi}
              </li>
            </ul>

            <h3>Kết quả khuyến nghị (Decision Package)</h3>
            {analysis.decision === null ? (
              <p className="live-hold">
                Khóa tiền phê duyệt (Pre-Approval Firewall): khuyến nghị sản phẩm tín dụng chi tiết
                chỉ hiển thị sau khi Credit Checker phê duyệt.
              </p>
            ) : (
              <div className="live-box">
                <p>
                  <strong>{analysis.decision.recommendation_type}</strong> —{" "}
                  {analysis.decision.headline_vi}
                </p>
                <p>{analysis.decision.rationale_vi}</p>
                <div className="live-meta-grid">
                  <div className="live-stat">
                    <span>Phương án chính</span>
                    <strong>
                      {analysis.decision.primary_product
                        ? `${analysis.decision.primary_product.product_id} (${fmtVnd(analysis.decision.primary_product.recommended_limit_vnd)})`
                        : "Không có"}
                    </strong>
                  </div>
                  <div className="live-stat">
                    <span>Phương án phụ</span>
                    <strong>
                      {analysis.decision.secondary_product
                        ? analysis.decision.secondary_product.product_id
                        : "Không có"}
                    </strong>
                  </div>
                  <div className="live-stat">
                    <span>Phương án VPBank</span>
                    <strong>
                      {analysis.decision.vpbank_alternative
                        ? `${analysis.decision.vpbank_alternative.product_id}${
                            analysis.decision.vpbank_alternative.break_even_rate_pct !== null
                              ? ` · BE ${analysis.decision.vpbank_alternative.break_even_rate_pct}%`
                              : ""
                          }`
                        : "Không có"}
                    </strong>
                  </div>
                  <div className="live-stat">
                    <span>Blended Plan</span>
                    <strong>
                      {analysis.decision.blended_plan.is_blended
                        ? `Ghép gói · ${fmtVnd(analysis.decision.blended_plan.total_covered_vnd)}`
                        : "Đơn gói"}
                    </strong>
                  </div>
                </div>
                {analysis.missing_data_notices.length > 0 && (
                  <>
                    <h4>Thông báo thiếu dữ liệu (SoR Honesty)</h4>
                    <ul className="live-list">
                      {analysis.missing_data_notices.map((n, i) => (
                        <li key={i}>{n}</li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            )}

            {playbook && (
              <div className="live-playbook">
                <h3>Next-Step Playbook (D-14 · Decision-Robust Advisory)</h3>
                <p>
                  <strong>{playbook.status_summary_vi}</strong>
                </p>
                {playbook.option_labels_vi.length > 0 && (
                  <ul className="live-list">
                    {playbook.option_labels_vi.map((opt, i) => (
                      <li key={i}>
                        <code>{opt.product_id}</code>: {opt.label_vi}
                      </li>
                    ))}
                  </ul>
                )}
                <div className="live-grid-3">
                  <div>
                    <h4>Hành động ưu tiên</h4>
                    <ul className="live-list">
                      {playbook.priority_actions_vi.map((item, i) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h4>Phương án dự phòng</h4>
                    <ul className="live-list">
                      {playbook.fallback_options_vi.map((item, i) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h4>Điều kiện đánh giá lại</h4>
                    <ul className="live-list">
                      {playbook.recheck_triggers_vi.map((item, i) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  </div>
                </div>
                {playbook.guardrail_note_vi && (
                  <p className="live-muted">{playbook.guardrail_note_vi}</p>
                )}
              </div>
            )}

            <div className="live-actions">
              <button type="button" disabled={busy} onClick={() => void handleLoadReport()}>
                Tải báo cáo (/report)
              </button>
            </div>
            {report && (
              <div className="live-box">
                <h4>
                  Báo cáo {report.sme_id} · {report.review_status}
                </h4>
                <p>
                  Generated: {report.generated_at} · Citations: {report.citations.length}
                </p>
              </div>
            )}
          </section>

          {!preApprovalSme && (
            <section className="card live-section">
              <h2>4. What-If &amp; RM Call-Note</h2>
              <label>
                Ghi chú cuộc gọi RM (sẽ che PII trước khi trích xuất)
                <textarea
                  rows={2}
                  value={callNote}
                  onChange={(e) => setCallNote(e.target.value)}
                  placeholder="Ví dụ: Khách báo dự kiến trễ 2 tuần hoặc gia hạn hóa đơn AP-..."
                />
              </label>
              <div className="live-actions">
                <button
                  type="button"
                  disabled={busy || !callNote.trim()}
                  onClick={() => void handleParseCallNote()}
                >
                  Trích xuất Call-Note
                </button>
              </div>
              {callNoteWarnings.length > 0 && (
                <ul className="live-list">
                  {callNoteWarnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              )}

              <div className="live-grid">
                <label>
                  AR trễ (tuần)
                  <input
                    type="number"
                    min={0}
                    max={12}
                    value={arDelayWeeks}
                    onChange={(e) => setArDelayWeeks(Number(e.target.value) || 0)}
                  />
                </label>
                <label>
                  Gia hạn NCC (ngày)
                  <input
                    type="number"
                    min={0}
                    max={90}
                    value={supplierExtDays}
                    onChange={(e) => setSupplierExtDays(Number(e.target.value) || 0)}
                  />
                </label>
                <label>
                  Sốc doanh thu (%)
                  <input
                    type="number"
                    min={-50}
                    max={50}
                    step={0.1}
                    value={revenueShockPct}
                    onChange={(e) => setRevenueShockPct(Number(e.target.value) || 0)}
                  />
                </label>
                <label>
                  Vốn chủ bổ sung (VND)
                  <input
                    type="number"
                    min={0}
                    value={ownerEquityVnd}
                    onChange={(e) => setOwnerEquityVnd(Number(e.target.value) || 0)}
                  />
                </label>
                <label>
                  invoice_id (tuỳ chọn)
                  <input value={invoiceId} onChange={(e) => setInvoiceId(e.target.value)} />
                </label>
                <label>
                  bill_id (tuỳ chọn)
                  <input value={billId} onChange={(e) => setBillId(e.target.value)} />
                </label>
              </div>
              <div className="live-actions">
                <button type="button" disabled={busy} onClick={() => void handleWhatIf()}>
                  Chạy mô phỏng What-If
                </button>
              </div>

              {whatIfResult && (
                <div className="live-box">
                  <p>
                    <strong>{whatIfResult.scenario_id}</strong>: {fmtVnd(whatIfResult.base_need_vnd)}{" "}
                    → <strong>{fmtVnd(whatIfResult.adjusted_need_vnd)}</strong> (
                    {whatIfResult.base_recommendation} →{" "}
                    <strong>{whatIfResult.adjusted_recommendation}</strong>)
                  </p>
                  <p>
                    Ngày cần điều chỉnh: <strong>{whatIfResult.adjusted_need_date ?? "—"}</strong>
                  </p>
                  <p>{whatIfResult.summary_vi}</p>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void openCase(analysis.sme_id, whatIfResult.scenario_id)}
                  >
                    Áp dụng kịch bản vào phân tích
                  </button>
                </div>
              )}
            </section>
          )}

          <section className="card live-section">
            <h2>5. Live AI Advisory Chat (/chat)</h2>
            <div className="live-grid">
              <label>
                Persona
                <select value={persona} onChange={(e) => setPersona(e.target.value as Persona)}>
                  <option value="credit_reviewer">credit_reviewer (RM / Checker)</option>
                  <option value="hkd_owner">hkd_owner (Chủ HKD / SME)</option>
                </select>
              </label>
              <label className="live-span-2">
                Câu hỏi
                <input
                  value={chatMessage}
                  onChange={(e) => setChatMessage(e.target.value)}
                  placeholder="Hỏi về dòng tiền, bước tiếp theo, hoặc căn cứ pháp lý..."
                />
              </label>
            </div>
            <div className="live-actions">
              <button
                type="button"
                disabled={busy || !chatMessage.trim()}
                onClick={() => void handleChat()}
              >
                Gửi câu hỏi AI
              </button>
            </div>
            {chatResult && (
              <div className="live-box">
                <p>{chatResult.reply}</p>
                <p className="live-muted">
                  Provider: <code>{chatResult.guardrails.provider_used}</code> · Verified:{" "}
                  <strong>{String(chatResult.guardrails.numbers_verified)}</strong> · PII masked:{" "}
                  <strong>{String(chatResult.guardrails.pii_masked)}</strong> · Critic remediated:{" "}
                  <strong>{String(Boolean(chatResult.guardrails.critic_remediated))}</strong>
                </p>
                {chatResult.used_tools.length > 0 && (
                  <p className="live-muted">
                    Tools: {chatResult.used_tools.map((t) => <code key={t}>{t} </code>)}
                  </p>
                )}
                {chatResult.citations.length > 0 && (
                  <ul className="live-list">
                    {chatResult.citations.map((cit, i) => (
                      <li key={i}>
                        <code>{cit.doc_id}</code> ({cit.article}) — {cit.title}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>

          <section className="card live-section">
            <h2>6. Maker–Checker &amp; SHA-256 Audit</h2>
            <div className="live-grid-2">
              <div className="live-box">
                <h3>Maker: Trình duyệt</h3>
                <label>
                  Maker ID
                  <input value={makerId} onChange={(e) => setMakerId(e.target.value)} />
                </label>
                <label>
                  Thuyết minh trình duyệt
                  <textarea
                    rows={2}
                    value={narrative}
                    onChange={(e) => setNarrative(e.target.value)}
                  />
                </label>
                <label className="live-check">
                  <input
                    type="checkbox"
                    checked={r19bVerified}
                    onChange={(e) => setR19bVerified(e.target.checked)}
                  />
                  Đã xác minh R-19b / A01 (nếu hồ sơ có cờ R-19b)
                </label>
                <div className="live-actions">
                  <button type="button" disabled={busy} onClick={() => void handleSubmitReview()}>
                    Trình duyệt (Submit)
                  </button>
                </div>
              </div>

              <div className="live-box">
                <h3>Checker: Phê duyệt</h3>
                <label>
                  Checker ID
                  <input value={checkerId} onChange={(e) => setCheckerId(e.target.value)} />
                </label>
                <label>
                  Hành động
                  <select
                    value={checkerAction}
                    onChange={(e) =>
                      setCheckerAction(e.target.value as "APPROVE" | "REJECT" | "REQUEST_CHANGES")
                    }
                  >
                    <option value="APPROVE">APPROVE</option>
                    <option value="REJECT">REJECT</option>
                    <option value="REQUEST_CHANGES">REQUEST_CHANGES</option>
                  </select>
                </label>
                <label>
                  Nhận xét (bắt buộc khi REJECT / REQUEST_CHANGES)
                  <input
                    value={checkerComment}
                    onChange={(e) => setCheckerComment(e.target.value)}
                  />
                </label>
                <label>
                  review_date (YYYY-MM-DD, tuỳ chọn kiểm thử SLA)
                  <input
                    value={reviewDate}
                    onChange={(e) => setReviewDate(e.target.value)}
                    placeholder="2026-12-03"
                  />
                </label>
                <div className="live-actions">
                  <button type="button" disabled={busy} onClick={() => void handleDecideReview()}>
                    Ghi quyết định (Decide)
                  </button>
                </div>
              </div>
            </div>

            <div className="live-actions">
              <button type="button" disabled={busy} onClick={() => void handleLoadAudit()}>
                Tải Audit Trail (/audit)
              </button>
            </div>
            {audit && (
              <div className="live-box">
                <p>
                  Chuỗi SHA-256:{" "}
                  <strong>{audit.chain_valid ? "HỢP LỆ" : "KHÔNG HỢP LỆ"}</strong> ·{" "}
                  {audit.entries.length} bản ghi
                </p>
                <ul className="live-list">
                  {audit.entries.slice(-10).map((entry) => (
                    <li key={entry.seq}>
                      <code>#{entry.seq}</code> [{entry.timestamp}] <strong>{entry.action}</strong>{" "}
                      ({entry.actor_id}) · <code>{entry.entry_hash.slice(0, 12)}…</code>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}
