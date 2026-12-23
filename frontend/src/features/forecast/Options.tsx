import type { AnalyzeResponse, ProductOption } from "../../api/cashcompassApi";
import { APPENDIX_A_RULES, type DemoCaseId } from "../demo/mockAdapter";
import { useMoney } from "../../lib/money";
import { useCopy } from "../../lib/language";
import "../../styles/options.css";

export function Options({ data }: { data: AnalyzeResponse }) {
  const t = useCopy(),
    { amount } = useMoney();
  const { decision: d, governance: g, gap_metrics: gap, trace } = data;
  const scope = data.case_summary.pham_vi_tu_van;
  const market = scope === "thi_truong";
  const allowed = (p: ProductOption) => market || p.provider === "VPBank";
  if (
    !d ||
    data.role !== "rm" ||
    !g.fingerprint_matches ||
    g.review_status === "CONSENT_WITHDRAWN" ||
    (!market && scope !== "chi_vpbank") ||
    (d.primary_product && !allowed(d.primary_product))
  )
    return (
      <p role="status">
        {t(
          "Chưa thể xác minh phương án hoặc phạm vi tư vấn. Hãy kiểm tra lại hồ sơ.",
          "Cannot verify the decision or scope. Check the case.",
        )}
      </p>
    );
  const eligible = d.eligible_products.filter((p) => p.eligible && allowed(p));
  const rejected = d.rejected_products.filter(allowed);
  const need = gap.need_with_buffer_26w_vnd;
  const primary = d.primary_product;
  const stop = d.recommendation_type === "DO_NOT_BORROW_STRUCTURAL";
  const scenario = trace.if_borrowed;
  const missing = d.merged_document_checklist.filter(
    (item) => item.status !== "available",
  );
  const levers = Array.isArray(trace.non_credit_levers)
    ? trace.non_credit_levers.filter(
        (x) => typeof x?.note === "string" && Number.isFinite(x.cost_vnd),
      )
    : [];
  const days = gap.days_until_need_date;
  return (
    <div className="options">
      <article className="card">
        <div className="cc-kicker-row">
          <div className="kicker">
            {market ? t("Thị trường", "Market") : t("Chỉ VPBank", "VPBank only")}{" "}
            · {t("Phân tích nội bộ", "Internal analysis")}
          </div>
          <span
            className={`cc-chip cc-mono ${
              stop ? "cc-chip-red" : "cc-chip-det"
            }`}
          >
            Outcome: {d.recommendation_type}
          </span>
          {data.sme_id === "SME1338" && (
            <span className="cc-chip cc-chip-gold cc-mono">
              {t("Pre-submit gate: R-19b (không phải outcome thứ 8)", "Pre-submit gate: R-19b (not 8th outcome)")}
            </span>
          )}
        </div>
        <h2 lang="vi">{d.headline_vi}</h2>
        <p style={{ textAlign: "center", marginTop: 14 }}>
          <a className="button" href={"#/advice/" + data.sme_id}>
            {t(
              "Mở hồ sơ mẫu · số liệu giả định",
              "Open sample advice · illustrative figures",
            )}{" "}
            ↗
          </a>
        </p>
        <div className="option-stats">
          <div>
            {t("Nhu cầu kèm đệm", "Need incl. buffer")}
            <strong>{amount(need)}</strong>
          </div>
          <div>
            {t("Vốn vay đề xuất", "Proposed borrowing")}
            <strong>
              {stop
                ? amount(0)
                : primary
                  ? amount(d.blended_plan.total_covered_vnd)
                  : "—"}
            </strong>
          </div>
          <div>
            {t("Chi phí ước tính", "Estimated cost")}
            {typeof trace.days_of_use === "number" &&
              primary &&
              " · " + trace.days_of_use + t(" ngày", " days")}
            <strong>
              {primary || stop
                ? amount(d.blended_plan.estimated_interest_cost_vnd)
                : "—"}
            </strong>
          </div>
        </div>
        {stop && <p lang="vi">{d.rationale_vi}</p>}
        {stop &&
        scenario &&
        typeof scenario === "object" &&
        "w26_balance_without_loan_vnd" in scenario &&
        "w26_balance_if_borrowed_vnd" in scenario &&
        typeof scenario.w26_balance_without_loan_vnd === "number" &&
        typeof scenario.w26_balance_if_borrowed_vnd === "number" ? (
          <p className="caution">
            {t("Tuần 26 nếu không vay", "Week 26 without borrowing")}{" "}
            <b>{amount(scenario.w26_balance_without_loan_vnd)}</b> ·{" "}
            {t("Sau vay và hoàn trả", "After borrowing and repayment")}{" "}
            <b>{amount(scenario.w26_balance_if_borrowed_vnd)}</b>
          </p>
        ) : null}
        {primary && (
          <>
            <p>
              <b>{t("Nguồn trả dự kiến", "Expected repayment source")}</b> ·{" "}
              <span lang="vi">{d.repayment_source || "—"}</span>
            </p>
            <p className="caution">
              {t(
                "Cần xác minh nguồn trả, số tiền và ngày thu. Dòng tiền tổng hợp chưa đủ làm bằng chứng.",
                "Verify the repayment source, amount and date. Aggregate cash flow alone is insufficient.",
              )}
              {days != null && primary.disbursement_days >= days && (
                <b>
                  {" "}
                  {t(
                    "Không có thời gian dự phòng trước hạn thanh toán.",
                    "No time margin before payment is due.",
                  )}
                </b>
              )}
            </p>
          </>
        )}
        {missing.length > 0 && primary && (
          <details open>
            <summary>
              {t("Việc cần hoàn tất", "Outstanding items")} · {missing.length}
            </summary>
            <ul>
              {missing.map((m) => (
                <li key={m.item_code}>
                  {m.status === "missing" && m.item_code === "DOC-UOF-SHORT"
                    ? t("RM cần soạn", "RM to draft")
                    : m.status === "missing"
                      ? t("Thiếu", "Missing")
                      : t("Có điều kiện", "Conditional")}{" "}
                  · <span lang="vi">{m.title_vi}</span>
                </li>
              ))}
            </ul>
          </details>
        )}
        <small>
          {t(
            "Dữ liệu giả lập. Chưa phê duyệt tín dụng hoặc phát hành tư vấn.",
            "Synthetic data. No credit approval or advice issued here.",
          )}
        </small>
      </article>
      <article className="card">
        <h2>{t("Phương án không vay", "Non-credit alternatives")}</h2>
        {levers.length ? (
          levers.map((l) => (
            <p key={l.lever} lang="vi">
              {l.note}
            </p>
          ))
        ) : (
          <p>{t("Chưa có phương án từ API.", "No alternatives returned.")}</p>
        )}
        {levers.some((l) => l.lever === "early_collection_discount") && (
          <p className="caution">
            {t(
              "Chỉ tính khoản thu sớm khi bên mua đồng ý và trả kịp hạn. Không dùng lại hóa đơn đó để bao thanh toán.",
              "Confirm buyer consent and timing. Do not factor the same invoice twice or combine factoring with early collection.",
            )}
          </p>
        )}
      </article>
      <article className="card">
        {stop && (
          <div
            role="alert"
            style={{
              background: "#FEF2F4",
              borderLeft: "4px solid #C8102E",
              borderRadius: 10,
              padding: "12px 14px",
              marginBottom: 14,
            }}
          >
            <strong style={{ color: "#C8102E", display: "block", fontSize: 13 }}>
              {t("R-19 ÁP DỤNG · KHÔNG NÊN VAY", "R-19 OVERRIDE · NON-CREDIT PLAN")}
            </strong>
            <p style={{ margin: "4px 0 0", fontSize: 13 }}>
              {t(
                `Không nên vay — Đã tạm khóa ${eligible.length} sản phẩm đủ điều kiện lý thuyết vì doanh nghiệp đang lỗ vận hành kéo dài. Ưu tiên thu hồi công nợ và rà soát chi phí.`,
                `Do not borrow — ${eligible.length} theoretically eligible products are suppressed because operating losses persist. Prioritize receivables collection and cost review.`,
              )}
            </p>
          </div>
        )}
        <h2>
          {stop
            ? t("Đủ điều kiện lý thuyết (không đề xuất theo R-19)", "Theoretical eligibility only (Not recommended under R-19)")
            : t("Sản phẩm đáp ứng điều kiện", "Eligible products")}{" "}
          · {eligible.length}
        </h2>
        <p>
          {t(
            "Giữ thứ tự từ API. Hạn mức hiển thị riêng cho từng sản phẩm. Lãi suất chưa bao gồm phí.",
            "API order. Limits are shown individually. Rates exclude fees.",
          )}
        </p>
        {eligible.length > 0 && !stop && (
          <div
            className="scroll"
            tabIndex={0}
            role="region"
            aria-label={t("Bảng so sánh", "Comparison table")}
          >
            <table>
              <thead>
                <tr>
                  {[
                    t("Sản phẩm", "Product"),
                    t("Hạn mức (VND)", "Limit (VND)"),
                    t("Còn thiếu", "Remaining gap"),
                    t("Lãi suất", "Rate"),
                    t("Giải ngân", "Disbursement"),
                    t("Chi phí ước tính", "Estimated cost"),
                  ].map((h) => (
                    <th key={h} scope="col">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {eligible.map((p) => {
                  const cost = d.blended_plan.facilities.find(
                    (f) => f.product_id === p.product_id,
                  )?.cost_vnd;
                  return (
                    <tr
                      key={p.product_id}
                      className={
                        p.product_id === primary?.product_id && !stop
                          ? "chosen"
                          : ""
                      }
                    >
                      <th scope="row">
                        {p.provider} · {p.product_id}
                        <span className="product-name" lang="vi">
                          {p.product_name}
                        </span>
                        {p.product_id === primary?.product_id && !stop && (
                          <small>{t("Đề xuất", "Proposed")}</small>
                        )}
                        {market &&
                          p.product_id === d.vpbank_alternative?.product_id && (
                            <small>{t("Đối chứng", "Benchmark")}</small>
                          )}
                      </th>
                      <td>{amount(p.recommended_limit_vnd)}</td>
                      <td>
                        {amount(Math.max(0, need - p.recommended_limit_vnd))}
                      </td>
                      <td>{p.interest_rate_pct}%</td>
                      <td>
                        {p.disbursement_days} {t("ngày", "days")}
                      </td>
                      <td>{typeof cost === "number" ? amount(cost) : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {eligible.length > 0 && stop && (
          <details style={{ marginBottom: 10 }}>
            <summary>
              {t(`Xem ${eligible.length} sản phẩm bị khóa bởi R-19`, `Show ${eligible.length} products suppressed by R-19`)}
            </summary>
            <div className="scroll" tabIndex={0} role="region" aria-label={t("Bảng đối chiếu R-19", "R-19 reference table")}>
              <table>
                <thead>
                  <tr>
                    {[
                      t("Sản phẩm", "Product"),
                      t("Hạn mức (VND)", "Limit (VND)"),
                      t("Lãi suất", "Rate"),
                      t("Giải ngân", "Disbursement"),
                    ].map((h) => (
                      <th key={h} scope="col">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {eligible.map((p) => (
                    <tr key={p.product_id}>
                      <th scope="row">{p.provider} · {p.product_id}</th>
                      <td>{amount(p.recommended_limit_vnd)}</td>
                      <td>{p.interest_rate_pct}%</td>
                      <td>{p.disbursement_days} {t("ngày", "days")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        )}
        <small>
          {t(
            "Dấu — nghĩa là API chưa cung cấp chi phí. Đủ điều kiện sản phẩm chưa đồng nghĩa với nên vay.",
            "A dash means cost unavailable. Eligibility alone does not justify borrowing.",
          )}
        </small>
        <details>
          <summary>
            {t("Sản phẩm bị loại và lý do", "Excluded products and reasons")} ·{" "}
            {rejected.length}
          </summary>
          {rejected.map((p) => (
            <p key={p.product_id}>
              <b>{p.product_id}</b> ·{" "}
              <span lang="vi">
                {p.rejection_reasons.join(" · ") ||
                  t("Chưa có lý do", "Reason unavailable")}
              </span>
            </p>
          ))}
        </details>
      </article>
      {market && d.vpbank_alternative && (
        <article className="card" style={{ borderColor: "var(--line)", background: "var(--soft)" }}>
          <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
            <span className="cc-chip cc-chip-det cc-mono">
              {t("VPBank Alternative · Chỉ hiển thị RM", "VPBank Alternative · RM-only")}
            </span>
            <span className="cc-chip cc-mono">{d.vpbank_alternative.product_id}</span>
          </div>
          <h2 style={{ marginTop: 8 }}>{d.vpbank_alternative.product_name}</h2>
          <p style={{ fontSize: 14 }}>
            {t("Lãi suất tham khảo:", "Rate:")}{" "}
            <b>{d.vpbank_alternative.interest_rate_pct}%</b> ·{" "}
            {d.vpbank_alternative.break_even_rate_pct != null && (
              <>
                {t("Lãi suất hòa vốn (nội bộ RAROC):", "Break-even rate (RM RAROC only):")}{" "}
                <b className="cc-mono" style={{ color: "var(--accent)" }}>
                  {d.vpbank_alternative.break_even_rate_pct}%/năm
                </b>{" "}
                ·{" "}
              </>
            )}
            {t("Ẩn hoàn toàn ở giao diện SME.", "Strictly hidden from SME views.")}
          </p>
        </article>
      )}
      <article className="card">
        <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
          <h2>{t("Ma trận 10 luật Phụ lục A (A1–A10)", "Appendix A 10-rule matrix (A1–A10)")}</h2>
          <span className="cc-chip cc-chip-det cc-mono">BF-04 · BF-05 · BF-06</span>
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
            gap: 10,
            marginTop: 12,
          }}
        >
          {(APPENDIX_A_RULES[data.sme_id as DemoCaseId] ?? []).map((r) => (
            <div
              key={r.code}
              style={{
                padding: 12,
                borderRadius: 14,
                border: `1px solid ${r.status === "FAIL" ? "var(--red)" : r.status === "WARN" ? "var(--gold)" : "var(--border)"}`,
                background: r.status === "FAIL" ? "var(--red-soft)" : r.status === "WARN" ? "var(--gold-soft)" : "var(--bg)",
                fontSize: 13,
              }}
            >
              <div className="row" style={{ gap: 6 }}>
                <b className="cc-mono">{r.code} · {t(r.titleVi, r.titleEn)}</b>
                <span className={`cc-chip cc-mono ${r.status === "FAIL" ? "cc-chip-red" : r.status === "WARN" ? "cc-chip-gold" : "cc-chip-det"}`}>
                  {r.status}
                </span>
              </div>
              <small style={{ marginTop: 6 }}>{t(r.detailVi, r.detailEn)}</small>
            </div>
          ))}
        </div>
      </article>
    </div>
  );
}
