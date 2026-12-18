import {
  ChartLine,
  Columns2,
  SlidersHorizontal,
  BriefcaseBusiness,
  FilePenLine,
  UserRound,
} from "lucide-react";
import { offline } from "../demo/offline";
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
  type Role,
} from "../../api/cashcompassApi";

import { CashChart } from "./CashChart";
import { Metric } from "../../components/UI";
import { useMoney } from "../../lib/money";

export function Forecast({
  initialId,
  guided,
  initialMode,
}: {
  initialId: string;
  guided: boolean;
  initialMode: "" | "/compare" | "/sim";
}) {
  const { amount } = useMoney();
  const t = useCopy();
  const [tour, guide] = useState(guided);
  const [reset, clear] = useState(0);
  const [view, setView] = useState(initialMode);
  function mode(active: typeof view, keepTour = tour) {
    setView(active);
    window.history.replaceState(
      null,
      "",
      keepTour ? "#/demo/" + selectedId : "#/forecast/" + selectedId + active,
    );
  }
  const [retry, reload] = useState(0);
  const [role, setRole] = useState<Role>("rm");
  const [selectedId, setSelectedId] = useState(initialId);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<Pick<CaseListItem, "sme_id" | "nganh">[]>(
    [],
  );

  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Sandbox only. The selected demo case represents the simulated owner.
  const ownerId = role === "sme" ? selectedId : undefined;
  useEffect(() => {
    let current = true;
    if (offline) {
      setCases(
        Object.values(offline).map((a) => ({
          sme_id: a.sme_id,
          nganh: String(a.case_summary.nganh),
        })),
      );
      return;
    }
    setCases([]);
    setListError(null);
    if (role === "sme" && !ownerId) return;
    const opts = ownerId ? { actorSmeId: ownerId } : undefined;
    // Skip a cancelled effect before dispatching a network request.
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
    setAnalysis(null);
    setError(null);
    if (!selectedId) return;
    if (offline) {
      setAnalysis(offline[selectedId]);
      return;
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
    analysis?.role === role && analysis.sme_id === selectedId ? analysis : null;
  const gap = current?.gap_metrics;
  return (
    <main className="wrap workspace forecast-page">
      <div className="row title">
        <div>
          <div className="kicker">
            {t("Hồ sơ giả lập", "Demo case")} ·{" "}
            {offline
              ? t("Ngoại tuyến · Số liệu giả định", "Offline · Sample figures")
              : health?.sqlite_available
                ? "SQLite"
                : health
                  ? t("Dữ liệu dự phòng", "Fallback data")
                  : t("Kết nối API", "Connecting")}
          </div>
          <h1>{t("Dự báo dòng tiền", "Cash flow forecast")}</h1>
        </div>
        {offline ? (
          <a className="button" href={"#/advice/" + selectedId}>
            {t("Lập tư vấn", "Prepare advice")} ↗
          </a>
        ) : (
          <label>
            {t("Vai trò mô phỏng", "Simulated role")}
            <select
              value={role}
              onChange={(e) => {
                setCases([]);
                setAnalysis(null);
                guide(false);
                mode("", false);
                setRole(e.target.value as Role);
              }}
            >
              <option value="rm">
                {t("Chuyên viên RM", "Relationship manager")}
              </option>
              <option value="sme">
                {t("Chủ doanh nghiệp", "Business owner")}
              </option>
              <option value="credit_checker">
                {t("Người kiểm soát", "Independent reviewer")}
              </option>
            </select>
          </label>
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
        <div className="tabs" aria-label={t("Hồ sơ mẫu", "Sample cases")}>
          {cases.map((c) => (
            <button
              key={c.sme_id}
              aria-pressed={c.sme_id === selectedId}
              onClick={() => {
                window.history.replaceState(
                  null,
                  "",
                  "#/forecast/" + c.sme_id + view,
                );
                setSelectedId(c.sme_id);
              }}
            >
              {c.sme_id}
            </button>
          ))}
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
        <section key={selectedId + role + reset}>
          <div className="case-layout">
            {" "}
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
                  <a href={"#/advice/" + selectedId}>
                    <FilePenLine />
                    {t("Hồ sơ tư vấn", "Advice file")}
                  </a>
                  <a href={"#/owner/" + selectedId}>
                    <UserRound />
                    {t("Chủ doanh nghiệp", "Owner portal")}
                  </a>
                  <a href="#/rm">
                    <BriefcaseBusiness />
                    {t("Về danh mục", "Portfolio")}
                  </a>
                </div>
              </div>
            )}
            <div className="case-panel" key={view}>
              {" "}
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
                  {" "}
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
                        <CashChart
                          points={current.cashflow_26w}
                          buffer={gap.safety_buffer_vnd}
                        />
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
                          {offline
                            ? t(
                                "Ngoại tuyến · Số liệu giả định",
                                "Offline · Sample figures",
                              )
                            : health?.sqlite_available
                              ? "weekly_cashflow_forecast"
                              : t("Bộ dữ liệu demo", "Demo dataset")}{" "}
                          · {selectedId}.{" "}
                          {t("Số dư thấp nhất là", "Lowest balance")}{" "}
                          {amount(gap.min_26w_bal_vnd)}.
                        </p>
                        <p>
                          {t(
                            "Thiếu hụt là phần dưới 0. Nhu cầu bằng mức dự phòng trừ số dư thấp nhất, tối thiểu 0, rồi làm tròn theo quy tắc. Các thẻ luôn tính theo 26 tuần.",
                            "The deficit is the amount below zero. Funding need is the buffer minus the lowest balance, floored at zero and rounded by the engine. Cards always use 26 weeks.",
                          )}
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
                </>
              )}{" "}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}
