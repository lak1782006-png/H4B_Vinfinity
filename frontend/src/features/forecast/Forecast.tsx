import { useEffect, useState } from "react";
import {
  cashcompassApi,
  type AnalyzeResponse,
  type CaseListItem,
  type HealthResponse,
  type Role,
} from "../../api/cashcompassApi";

import { CashChart } from "./CashChart";
import { Metric } from "../../components/UI";
import { amount } from "../../lib/money";

export function Forecast() {
  const [retry, reload] = useState(0);
  const [role, setRole] = useState<Role>("rm");
  const [selectedId, setSelectedId] = useState("SME1091");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<CaseListItem[]>([]);

  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Sandbox only. The selected demo case represents the simulated owner.
  const ownerId = role === "sme" ? selectedId : undefined;
  useEffect(() => {
    let current = true;
    setCases([]);
    setListError(null);
    if (role === "sme" && !ownerId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    Promise.all([
      cashcompassApi.getHealth(),
      cashcompassApi.listCases(true, role, opts),
    ])
      .then(([h, c]) => {
        if (!current) return;
        setHealth(h);
        setCases(
          ownerId ? c.cases.filter((item) => item.sme_id === ownerId) : c.cases,
        );
      })
      .catch((err: Error) => {
        if (current) setListError(err.message);
      });
    return () => {
      current = false;
    };
  }, [role, ownerId, retry]);

  useEffect(() => {
    let current = true;
    setAnalysis(null);
    setError(null);
    if (!selectedId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    cashcompassApi
      .analyzeCase(selectedId, role, undefined, opts)
      .then((res) => {
        if (!current) return;
        if (res.role !== role || res.sme_id !== selectedId) {
          setError("Phản hồi không khớp hồ sơ hoặc vai trò.");
          return;
        }
        setAnalysis(res);
      })
      .catch((err: Error) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [selectedId, role, ownerId, retry]);

  const current =
    analysis?.role === role && analysis.sme_id === selectedId ? analysis : null;
  const gap = current?.gap_metrics;
  return (
    <main className="wrap workspace">
      <div className="row title">
        <div>
          <div className="kicker">
            Hồ sơ giả lập ·{" "}
            {health?.sqlite_available
              ? "SQLite"
              : health
                ? "Dữ liệu dự phòng"
                : "Kết nối API"}
          </div>
          <h1>Dự báo dòng tiền</h1>
        </div>
        <label>
          Vai trò mô phỏng
          <select
            value={role}
            onChange={(e) => {
              setCases([]);
              setAnalysis(null);
              setRole(e.target.value as Role);
            }}
          >
            <option value="rm">Chuyên viên RM</option>
            <option value="sme">Chủ doanh nghiệp</option>
            <option value="credit_checker">Người kiểm soát</option>
          </select>
        </label>
      </div>
      <div className="tabs" aria-label="Hồ sơ mẫu">
        {cases.map((c) => (
          <button
            key={c.sme_id}
            aria-pressed={c.sme_id === selectedId}
            onClick={() => setSelectedId(c.sme_id)}
          >
            {c.sme_id}
          </button>
        ))}
      </div>
      {(error || listError) && (
        <div role="alert" className="card">
          Không tải được dữ liệu. {error || listError}{" "}
          <button onClick={() => reload(retry + 1)}>Thử lại</button>
        </div>
      )}
      {!error && !current && <p role="status">Đang tải dòng tiền…</p>}
      {current && gap && (
        <section key={selectedId + role}>
          <h2>
            {selectedId} ·{" "}
            {cases.find((c) => c.sme_id === selectedId)?.nganh || "Dữ liệu mẫu"}
          </h2>
          <div className="metrics">
            <Metric
              label="Thiếu hụt lớn nhất"
              value={gap.factual_deficit_26w_vnd}
              tone="loss"
            />
            <Metric label="Dự phòng an toàn" value={gap.safety_buffer_vnd} />
            <Metric
              label="Nhu cầu vốn 26 tuần"
              value={gap.need_with_buffer_26w_vnd}
            />
          </div>
          <div className="columns">
            <div className="card">
              {current.cashflow_26w.length === 26 ? (
                <CashChart
                  points={current.cashflow_26w}
                  buffer={gap.safety_buffer_vnd}
                />
              ) : (
                <p>Chưa đủ dữ liệu 26 tuần.</p>
              )}
            </div>
            <aside className="card">
              <h2>Mốc trong 26 tuần</h2>
              <dl>
                {[
                  ["Lần đầu âm", gap.first_neg_week],
                  ["Số dư thấp nhất", gap.min_26w_week],
                  ["Phục hồi", gap.recovery_week],
                ].map(([k, w]) => (
                  <div key={k} className="row">
                    <dt>{k}</dt>
                    <dd>{w ? "Tuần " + w : "Không có"}</dd>
                  </div>
                ))}
              </dl>
              <details>
                <summary>Nguồn và cách tính</summary>
                <p>
                  Dữ liệu giả lập ·{" "}
                  {health?.sqlite_available
                    ? "weekly_cashflow_forecast"
                    : "Bộ dữ liệu demo"}{" "}
                  · {selectedId}. Số dư thấp nhất là{" "}
                  {amount(gap.min_26w_bal_vnd)}.
                </p>
                <p>
                  Thiếu hụt là phần dưới 0. Nhu cầu tính từ mức dự phòng trừ số
                  dư thấp nhất, tối thiểu 0, sau đó làm tròn theo bộ quy tắc.
                  Các thẻ luôn tính theo 26 tuần.
                </p>
              </details>
              <div className="note">
                <b>{role === "sme" ? "Thông tin tư vấn" : "Góc nhìn nội bộ"}</b>
                <p>
                  {current.decision &&
                  (role !== "sme" || current.governance.advice_visible)
                    ? current.decision.headline_vi
                    : "Chưa có nội dung tư vấn được phép hiển thị."}
                </p>
                <small>Nhu cầu vốn không phải số tiền được duyệt vay.</small>
              </div>
            </aside>
          </div>
        </section>
      )}
    </main>
  );
}
