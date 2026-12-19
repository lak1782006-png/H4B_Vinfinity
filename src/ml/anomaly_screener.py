"""Block 3.3 (D-13): Strictly Past-Only Behavioral Statement Anomaly Screener.

Compliant with BRD v2.9 §9.3C, VPBank Red Lines #3 & #4, and Tri-Agent D-12 audit:
- Opens SQLite read-only (`mode=ro`) with explicit `ngay <= ref_date` and `thang <= ref_month`.
- NEVER reads `weekly_cashflow_forecast`, `accounts_receivable`, `accounts_payable`, or R-19/R-19b.
- Skips non-positive revenue rows (no fake `1.0` denominator — `ML-03`).
- Guards empty portfolio & constant-variance matrices (`P2`).
- Lazy-imports `IsolationForest` so default `robust_mad` has zero sklearn runtime dependency.
"""

from __future__ import annotations

import math
import sqlite3
import threading
from dataclasses import dataclass
from statistics import median
from typing import Any, Literal

import numpy as np

from backend.schemas import AnomalySignal
from src.core.data_loader import DB_PATH
from src.core.params import REFERENCE_DATE_DEFAULT

AnomalyMethod = Literal["robust_mad", "isolation_forest"]

_CONTAMINATION = 0.04
_MAD_THRESHOLD = 3.5

_CACHE_LOCK = threading.RLock()
_ANOMALY_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


@dataclass(frozen=True)
class PastBehaviorFeatures:
    sme_id: str
    owner_withdrawal_vnd: float
    owner_withdrawal_count: int
    max_withdrawal_vnd: float
    owner_withdrawal_to_rev: float
    max_withdrawal_to_monthly_rev: float
    interest_to_rev: float
    monthly_rev_cv: float


def _open_readonly_sqlite() -> sqlite3.Connection:
    uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _extract_portfolio_features(as_of_date: str) -> dict[str, PastBehaviorFeatures]:
    """Extract strictly past-only behavioral features per SME from SQLite."""
    cutoff_global = str(as_of_date or REFERENCE_DATE_DEFAULT).strip()
    conn = _open_readonly_sqlite()
    try:
        case_rows = conn.execute(
            """
            SELECT sme_id,
                   CAST(doanh_thu_12_thang_vnd AS REAL) AS rev12,
                   COALESCE(ngay_danh_gia, ?) AS ref_date
            FROM working_capital_cases
            """,
            (cutoff_global,),
        ).fetchall()
        case_meta: dict[str, tuple[float, str]] = {}
        for sid, rev12, ref_d in case_rows:
            rev_val = float(rev12 or 0.0)
            if rev_val <= 0.0:
                continue  # ML-03: skip missing/non-positive revenue rather than dividing by 1.0
            eff_ref = min(str(ref_d or cutoff_global), cutoff_global)
            case_meta[str(sid)] = (rev_val, eff_ref)

        if not case_meta:
            return {}

        max_ref = max(meta[1] for meta in case_meta.values())
        max_month = max_ref[:7] if len(max_ref) >= 7 else cutoff_global[:7]

        tx_rows = conn.execute(
            """
            SELECT sme_id, ngay, loai, CAST(so_tien_vnd AS REAL) AS amt
            FROM bank_transactions
            WHERE loai IN ('rut_von_chu', 'chi_lai_vay') AND ngay <= ?
            """,
            (max_ref,),
        ).fetchall()

        rut_sum: dict[str, float] = {}
        rut_cnt: dict[str, int] = {}
        rut_max: dict[str, float] = {}
        lai_sum: dict[str, float] = {}
        for sid_raw, ngay_raw, loai_raw, amt_raw in tx_rows:
            sid = str(sid_raw)
            meta = case_meta.get(sid)
            if meta is None or str(ngay_raw) > meta[1]:
                continue
            amt = float(amt_raw or 0.0)
            if loai_raw == "rut_von_chu":
                rut_sum[sid] = rut_sum.get(sid, 0.0) + amt
                rut_cnt[sid] = rut_cnt.get(sid, 0) + 1
                if amt > rut_max.get(sid, 0.0):
                    rut_max[sid] = amt
            elif loai_raw == "chi_lai_vay":
                lai_sum[sid] = lai_sum.get(sid, 0.0) + amt

        # ML-01: enforce strict evaluation month cutoff on monthly_financials
        mf_rows = conn.execute(
            """
            SELECT sme_id, thang, CAST(doanh_thu_vnd AS REAL) AS rev
            FROM monthly_financials
            WHERE substr(thang, 1, 7) <= ?
            ORDER BY sme_id ASC, thang ASC
            """,
            (max_month,),
        ).fetchall()
        rev_series: dict[str, list[float]] = {}
        for sid_raw, thang_raw, rev_raw in mf_rows:
            if rev_raw is None or rev_raw == "":
                continue
            sid = str(sid_raw)
            meta = case_meta.get(sid)
            if meta is None:
                continue
            sme_cutoff_m = meta[1][:7]
            if str(thang_raw)[:7] <= sme_cutoff_m:
                rev_series.setdefault(sid, []).append(float(rev_raw))
    finally:
        conn.close()

    features: dict[str, PastBehaviorFeatures] = {}
    for sid, (rev12, _ref_d) in case_meta.items():
        monthly_rev = rev12 / 12.0
        revs = rev_series.get(sid, [])
        cv = 0.0
        if len(revs) >= 2:
            mu = sum(revs) / len(revs)
            if mu > 0:
                cv = math.sqrt(sum((v - mu) ** 2 for v in revs) / len(revs)) / mu
        w_sum = rut_sum.get(sid, 0.0)
        w_max = rut_max.get(sid, 0.0)
        features[sid] = PastBehaviorFeatures(
            sme_id=sid,
            owner_withdrawal_vnd=w_sum,
            owner_withdrawal_count=rut_cnt.get(sid, 0),
            max_withdrawal_vnd=w_max,
            owner_withdrawal_to_rev=w_sum / rev12,
            max_withdrawal_to_monthly_rev=w_max / monthly_rev,
            interest_to_rev=lai_sum.get(sid, 0.0) / rev12,
            monthly_rev_cv=cv,
        )
    return features


def _build_feature_matrix(
    features: dict[str, PastBehaviorFeatures],
) -> tuple[list[str], np.ndarray]:
    """Build past-only feature matrix, returning empty columns if all features are constant."""
    sids = sorted(features.keys())
    if not sids:
        return [], np.empty((0, 0), dtype=float)
    raw = np.array(
        [
            [
                features[s].owner_withdrawal_to_rev,
                features[s].max_withdrawal_to_monthly_rev,
                features[s].interest_to_rev,
                features[s].monthly_rev_cv,
            ]
            for s in sids
        ],
        dtype=float,
    )
    active_cols = [j for j in range(raw.shape[1]) if float(np.std(raw[:, j])) > 1e-9]
    if not active_cols:
        return sids, np.empty((len(sids), 0), dtype=float)
    return sids, raw[:, active_cols]


def _compute_robust_mad_scores(
    features: dict[str, PastBehaviorFeatures],
) -> tuple[dict[str, float], set[str]]:
    """Compute transparent median/MAD screening calibrated to the top ~4–5% tail."""
    sids, matrix = _build_feature_matrix(features)
    if not sids or matrix.shape[1] == 0:
        return dict.fromkeys(sids, 0.0), set()

    raw_z = np.zeros(len(sids), dtype=float)
    col_meds = np.array([median(matrix[:, j]) for j in range(matrix.shape[1])])
    col_mads = np.array(
        [median(np.abs(matrix[:, j] - col_meds[j])) for j in range(matrix.shape[1])]
    )

    for i, sid in enumerate(sids):
        max_z = 0.0
        for j in range(matrix.shape[1]):
            mad = col_mads[j]
            val = matrix[i, j]
            if mad > 1e-9:
                z = 0.6745 * abs(val - col_meds[j]) / mad
            else:
                z = val * 40.0 if val > 0 else 0.0
            max_z = max(max_z, z)
        if features[sid].max_withdrawal_to_monthly_rev >= 1.5:
            max_z = max(max_z, features[sid].max_withdrawal_to_monthly_rev * 4.0)
        raw_z[i] = max_z

    p96 = float(np.percentile(raw_z, 96.0))
    eff_threshold = max(_MAD_THRESHOLD, p96)
    max_val = float(raw_z.max()) if float(raw_z.max()) > 1e-9 else 1.0

    scores: dict[str, float] = {}
    flagged: set[str] = set()
    for i, sid in enumerate(sids):
        scores[sid] = round(min(1.0, float(raw_z[i]) / max_val), 3)
        if float(raw_z[i]) >= eff_threshold and float(raw_z[i]) > 0.0:
            flagged.add(sid)

    return scores, flagged


def _compute_isolation_forest_scores(
    features: dict[str, PastBehaviorFeatures],
) -> tuple[dict[str, float], set[str]]:
    """Unsupervised IsolationForest strictly on past-only non-constant behavioral features."""
    sids, matrix = _build_feature_matrix(features)
    if not sids or matrix.shape[1] == 0:
        return dict.fromkeys(sids, 0.0), set()

    # Lazy import so default robust_mad path has no hard sklearn runtime dependency
    from sklearn.ensemble import IsolationForest

    model = IsolationForest(
        n_estimators=100,
        contamination=_CONTAMINATION,
        random_state=42,
    )
    preds = model.fit_predict(matrix)
    raw = -model.decision_function(matrix)
    lo, hi = float(raw.min()), float(raw.max())
    span = (hi - lo) if (hi - lo) > 1e-9 else 1.0

    scores: dict[str, float] = {}
    flagged: set[str] = set()
    for i, sid in enumerate(sids):
        scores[sid] = round(max(0.0, min(1.0, (float(raw[i]) - lo) / span)), 3)
        if int(preds[i]) == -1:
            flagged.add(sid)
    return scores, flagged


def _get_screener_state(method: AnomalyMethod, as_of_date: str) -> dict[str, Any]:
    if not DB_PATH.exists():
        return {"available": False, "features": {}, "scores": {}, "flagged": set()}

    stat = DB_PATH.stat()
    cutoff_date = str(as_of_date or REFERENCE_DATE_DEFAULT).strip()
    cache_key = (str(DB_PATH), stat.st_mtime_ns, stat.st_size, cutoff_date, method)
    with _CACHE_LOCK:
        if cache_key in _ANOMALY_CACHE:
            return _ANOMALY_CACHE[cache_key]

        features = _extract_portfolio_features(cutoff_date)
        if not features:
            state = {"available": False, "features": {}, "scores": {}, "flagged": set()}
            _ANOMALY_CACHE[cache_key] = state
            return state

        if method == "isolation_forest":
            scores, flagged = _compute_isolation_forest_scores(features)
        else:
            scores, flagged = _compute_robust_mad_scores(features)

        state = {
            "available": True,
            "features": features,
            "scores": scores,
            "flagged": flagged,
        }
        _ANOMALY_CACHE[cache_key] = state
        return state


def _format_own_flags(feat: PastBehaviorFeatures, is_anomaly: bool) -> list[str]:
    """Explain alert strictly from the target SME's own historical data (Red Line #4)."""
    flags: list[str] = []
    if feat.owner_withdrawal_count > 0 and feat.owner_withdrawal_vnd > 0:
        w_b = feat.owner_withdrawal_vnd / 1e9
        pct_yr = feat.owner_withdrawal_to_rev * 100.0
        ratio_m = feat.max_withdrawal_to_monthly_rev
        flags.append(
            f"Sao kê quá khứ ghi nhận {feat.owner_withdrawal_count} giao dịch rút vốn chủ "
            f"(tổng {w_b:.2f} tỷ VND, bằng {pct_yr:.2f}% doanh thu năm; lần lớn nhất "
            f"{ratio_m:.2f}x doanh thu tháng)."
        )
    if feat.interest_to_rev >= 0.03:
        flags.append(
            f"Chi phí lãi vay quá khứ chiếm {feat.interest_to_rev * 100:.2f}% doanh thu năm."
        )
    if feat.monthly_rev_cv >= 0.25:
        flags.append(
            f"Biến động doanh thu 12 tháng quá khứ cao (CV={feat.monthly_rev_cv:.2f})."
        )
    if is_anomaly and not flags:
        flags.append(
            "Tổ hợp hành vi sao kê 12 tháng quá khứ khác biệt so với mặt bằng chung — gợi ý RM rà soát thêm."
        )
    return flags


def compute_anomaly_signal(
    sme_id: str,
    *,
    method: AnomalyMethod = "robust_mad",
    as_of_date: str = REFERENCE_DATE_DEFAULT,
) -> AnomalySignal:
    """Return past-only behavioral anomaly screening result for `sme_id`."""
    state = _get_screener_state(method, as_of_date)
    if not state["available"]:
        return AnomalySignal(
            status="not_deployed",
            method=method,
            is_anomaly=None,
            anomaly_score=None,
            flags=[],
            summary_vi=(
                "Bộ lọc bất thường sao kê quá khứ tạm chưa kích hoạt do thiếu dữ liệu "
                "lịch sử `working_capital.sqlite` (chế độ fallback demo)."
            ),
        )

    feat: PastBehaviorFeatures | None = state["features"].get(sme_id)
    if feat is None:
        # ML-03: missing SME features -> honest unavailable/null signal (never fake 0.0 reassuring score)
        return AnomalySignal(
            status="not_deployed",
            method=method,
            is_anomaly=None,
            anomaly_score=None,
            flags=[],
            summary_vi=(
                "Thiếu dữ liệu doanh thu/sao kê quá khứ hợp lệ để chạy sàng lọc bất thường cho hồ sơ này."
            ),
        )

    is_anom = sme_id in state["flagged"]
    score = float(state["scores"].get(sme_id, 0.0))
    flags = _format_own_flags(feat, is_anom)
    method_label = (
        "IsolationForest (unsupervised, xếp hạng tương đối ~4% thuần quá khứ)"
        if method == "isolation_forest"
        else "Robust median/MAD (thống kê thuần quá khứ, chờ PO chốt O-11)"
    )

    if is_anom:
        summary_vi = (
            f"Cờ rà soát ({method_label}): phát hiện hành vi dòng tiền quá khứ khác thường "
            "cần RM xác minh mục đích với khách hàng trước khi trình duyệt."
        )
    elif flags:
        summary_vi = (
            f"Sàng lọc ({method_label}): không vượt ngưỡng cảnh báo, nhưng có ghi nhận "
            "biến động nhỏ trên sao kê quá khứ để RM tham khảo."
        )
    else:
        summary_vi = (
            f"Sàng lọc ({method_label}): chưa ghi nhận tín hiệu bất thường trên sao kê "
            "12 tháng quá khứ."
        )

    return AnomalySignal(
        status="cold_start",
        method=method,
        is_anomaly=is_anom,
        anomaly_score=score,
        flags=flags,
        summary_vi=summary_vi,
    )
