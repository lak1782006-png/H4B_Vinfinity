import type {
  AnalyzeResponse,
  WhatIfRequest,
  WhatIfResponse,
} from "../../api/cashcompassApi";
import { examples } from "../simulation/examples";

declare global {
  interface Window {
    cashCompassSamples?: Record<string, AnalyzeResponse>;
  }
}
export const offline =
  location.protocol === "file:" ? window.cashCompassSamples : undefined;

export type Scenario = Pick<
  WhatIfResponse,
  | "sme_id"
  | "base_need_vnd"
  | "adjusted_need_vnd"
  | "scenario_id"
  | "adjusted_need_date"
  | "beyond_w26_inflows_vnd"
  | "beyond_w26_liabilities"
  | "selector_warnings"
  | "cashflow_26w"
> & { limited?: { id: string; amount: number }[] };
let counter = 0;
// Demo-only arithmetic. No eligibility, credit or repayment decision is recalculated.
export function project(base: AnalyzeResponse, input: WhatIfRequest): Scenario {
  const rows = base.cashflow_26w;
  const start = Date.parse("2026-12-03");
  const week = (date: string, days = 0) =>
    Math.floor(((Date.parse(date) - start) / 86400000 + days) / 7);
  const sample = examples[base.sme_id as keyof typeof examples];
  const invoice = sample.invoice_id.find((i) => i.id === input.invoice_id);
  const bill = sample.bill_id.find((i) => i.id === input.bill_id);
  const delay = input.ar_delay_weeks ?? 0;
  const scale = (n: number) =>
    Math.round((n * (100 + (input.revenue_shock_pct ?? 0))) / 100);
  const receipts = rows.map((r) => scale(r.thu_ky_vong_vnd));
  const bills = rows.map((r) => r.chi_ky_vong_vnd);
  let outside = 0;
  const liabilities = [];
  const limited: { id: string; amount: number }[] = [];
  function move(
    series: number[],
    item: { id: string; date: string },
    days: number,
    amount: number,
  ) {
    const from = week(item.date),
      to = week(item.date, days);
    const value = Math.min(series[from], amount);
    if (value < amount) limited.push({ id: item.id, amount: value });
    series[from] -= value;
    if (to >= rows.length) return value;
    series[to] += value;
    return 0;
  }
  if (invoice)
    outside = move(receipts, invoice, delay * 7, scale(invoice.amount));
  else if (delay) {
    outside = receipts.slice(-delay).reduce((s, x) => s + x, 0);
    receipts.unshift(...Array(delay).fill(0));
  }
  if (bill) {
    const amount = move(
      bills,
      bill,
      input.supplier_extension_days ?? 0,
      bill.amount,
    );
    if (amount) liabilities.push({ bill_id: bill.id, amount_vnd: amount });
  }
  let balance =
    rows[0].so_du_cuoi_vnd -
    rows[0].thu_ky_vong_vnd +
    rows[0].chi_ky_vong_vnd +
    (input.owner_equity_vnd ?? 0);
  const flow = rows.map((r, i) => {
    balance += receipts[i] - bills[i];
    return {
      ...r,
      thu_ky_vong_vnd: receipts[i],
      chi_ky_vong_vnd: bills[i],
      so_du_cuoi_vnd: balance,
    };
  });
  const gap =
    base.gap_metrics.safety_buffer_vnd -
    Math.min(...flow.map((r) => r.so_du_cuoi_vnd));
  return {
    limited,
    sme_id: base.sme_id,
    scenario_id: "DEMO-" + ++counter,
    base_need_vnd: base.gap_metrics.need_with_buffer_26w_vnd,
    adjusted_need_vnd: Math.ceil(Math.max(0, gap) / 1e6) * 1e6,
    cashflow_26w: flow,
    beyond_w26_inflows_vnd: outside,
    beyond_w26_liabilities: liabilities,
  };
}
