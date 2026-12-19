"""Block 3.1 (D-13): Strictly Historical Industry Seasonal Profile & What-If Preset.

Compliant with BRD v2.9 §9.3C and Tri-Agent D-12 audit (`ML-01`, `ML-02`):
- Opens SQLite in read-only URI mode and enforces `m.thang <= as_of_month` (`YYYY-MM`).
- NEVER reads `weekly_cashflow_forecast` or mutates deterministic `B(k)`.
- Reports honest peer sample size (`n_peers`, explicit `n=50` disclosure for HKD)
  and recommends a one-click `POST /what-if` preset (`revenue_shock_pct`).
"""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from typing import Any

from backend.schemas import SeasonalOverlaySignal
from src.core.data_loader import DB_PATH
from src.core.params import REFERENCE_DATE_DEFAULT

HKD_SAMPLE_SIZE = 50


@dataclass(frozen=True)
class IndustrySeasonalStats:
    ma_nganh: str
    n_peers: int
    peak_month: str
    trough_month: str
    peak_avg_rev_vnd: float
    trough_avg_rev_vnd: float
    peak_to_trough_drop_pct: float
    history_months: int


# Verified fallback stats from working_capital.sqlite (2025-12..2026-11) for zero-SQLite mode
_FALLBACK_INDUSTRY_STATS: dict[str, IndustrySeasonalStats] = {
    "ban_le_tmdt": IndustrySeasonalStats("ban_le_tmdt", 101, "2025-12", "2026-02", 1.292e9, 1.101e9, -14.8, 12),
    "bao_bi": IndustrySeasonalStats("bao_bi", 140, "2025-12", "2026-02", 4.693e9, 3.998e9, -14.8, 12),
    "co_khi": IndustrySeasonalStats("co_khi", 134, "2025-12", "2026-02", 5.348e9, 4.555e9, -14.8, 12),
    "det_may": IndustrySeasonalStats("det_may", 117, "2025-12", "2026-02", 5.917e9, 5.040e9, -14.8, 12),
    "dich_vu_b2b": IndustrySeasonalStats("dich_vu_b2b", 59, "2025-12", "2026-02", 1.918e9, 1.634e9, -14.8, 12),
    "duoc_phan_phoi": IndustrySeasonalStats("duoc_phan_phoi", 89, "2025-12", "2026-02", 4.908e9, 4.181e9, -14.8, 12),
    "f_and_b": IndustrySeasonalStats("f_and_b", 50, "2025-12", "2026-02", 1.569e9, 1.337e9, -14.8, 12),
    "go_noi_that": IndustrySeasonalStats("go_noi_that", 91, "2025-12", "2026-02", 5.612e9, 4.780e9, -14.8, 12),
    "logistics": IndustrySeasonalStats("logistics", 93, "2025-12", "2026-02", 2.473e9, 2.107e9, -14.8, 12),
    "nong_san": IndustrySeasonalStats("nong_san", 90, "2025-12", "2026-02", 1.658e9, 1.412e9, -14.8, 12),
    "phan_phoi_fmcg": IndustrySeasonalStats("phan_phoi_fmcg", 152, "2025-12", "2026-02", 4.331e9, 3.690e9, -14.8, 12),
    "thuc_pham": IndustrySeasonalStats("thuc_pham", 131, "2025-12", "2026-02", 5.542e9, 4.721e9, -14.8, 12),
    "xay_dung": IndustrySeasonalStats("xay_dung", 103, "2025-12", "2026-02", 4.660e9, 3.969e9, -14.8, 12),
}

_CACHE_LOCK = threading.RLock()
_STATS_CACHE: dict[tuple[Any, ...], dict[str, IndustrySeasonalStats]] = {}


def _open_readonly_sqlite() -> sqlite3.Connection:
    uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _as_of_month_cutoff(reference_date: str | None) -> str:
    ref = str(reference_date or REFERENCE_DATE_DEFAULT).strip()
    return ref[:7] if len(ref) >= 7 else REFERENCE_DATE_DEFAULT[:7]


def load_industry_seasonal_stats(
    *,
    as_of_date: str | None = REFERENCE_DATE_DEFAULT,
) -> dict[str, IndustrySeasonalStats]:
    """Load and cache historical industry seasonality strictly up to `as_of_date`."""
    cutoff_month = _as_of_month_cutoff(as_of_date)
    if not DB_PATH.exists():
        return dict(_FALLBACK_INDUSTRY_STATS)

    stat = DB_PATH.stat()
    cache_key = (str(DB_PATH), stat.st_mtime_ns, stat.st_size, cutoff_month)
    with _CACHE_LOCK:
        if cache_key in _STATS_CACHE:
            return _STATS_CACHE[cache_key]

        conn = _open_readonly_sqlite()
        try:
            rows = conn.execute(
                """
                SELECT w.ma_nganh, m.thang, COUNT(DISTINCT m.sme_id) AS n_peers,
                       AVG(CAST(m.doanh_thu_vnd AS REAL)) AS avg_rev
                FROM monthly_financials m
                JOIN working_capital_cases w ON w.sme_id = m.sme_id
                WHERE m.thang <= ?
                GROUP BY w.ma_nganh, m.thang
                ORDER BY w.ma_nganh, m.thang
                """,
                (cutoff_month,),
            ).fetchall()
        finally:
            conn.close()

        grouped: dict[str, list[tuple[str, int, float]]] = {}
        for ma_nganh, thang, n_peers, avg_rev in rows:
            grouped.setdefault(str(ma_nganh), []).append(
                (str(thang), int(n_peers or 0), float(avg_rev or 0.0))
            )

        result: dict[str, IndustrySeasonalStats] = {}
        for ma_nganh, pts in grouped.items():
            peak_m, peak_n, peak_rev = max(pts, key=lambda x: x[2])
            trough_m, _, trough_rev = min(pts, key=lambda x: x[2])
            drop_pct = ((trough_rev - peak_rev) / peak_rev * 100.0) if peak_rev > 0 else 0.0
            result[ma_nganh] = IndustrySeasonalStats(
                ma_nganh=ma_nganh,
                n_peers=peak_n,
                peak_month=peak_m,
                trough_month=trough_m,
                peak_avg_rev_vnd=peak_rev,
                trough_avg_rev_vnd=trough_rev,
                peak_to_trough_drop_pct=round(drop_pct, 1),
                history_months=len(pts),
            )

        _STATS_CACHE[cache_key] = result or dict(_FALLBACK_INDUSTRY_STATS)
        return _STATS_CACHE[cache_key]


def compute_seasonal_signal(
    case: dict[str, Any],
    cf: dict[str, Any] | None = None,
) -> tuple[SeasonalOverlaySignal, int]:
    """Build strictly historical Seasonal Profile signal (no 26w forecast dependency, ML-02)."""
    _ = cf  # Preserved for backward signature compatibility; never read inside seasonal profile.
    ref_date = str(case.get("reference_date") or REFERENCE_DATE_DEFAULT)
    stats_map = load_industry_seasonal_stats(as_of_date=ref_date)
    ma_nganh = str(case.get("ma_nganh") or "")
    is_hkd = str(case.get("loai_hinh") or "") in ("Hộ kinh doanh", "HKD")

    stats = stats_map.get(ma_nganh)
    if stats is None and stats_map:
        all_stats = list(stats_map.values())
        avg_drop = round(sum(s.peak_to_trough_drop_pct for s in all_stats) / len(all_stats), 1)
        stats = IndustrySeasonalStats(
            ma_nganh=ma_nganh or "portfolio",
            n_peers=sum(s.n_peers for s in all_stats),
            peak_month=all_stats[0].peak_month,
            trough_month=all_stats[0].trough_month,
            peak_avg_rev_vnd=0.0,
            trough_avg_rev_vnd=0.0,
            peak_to_trough_drop_pct=avg_drop,
            history_months=all_stats[0].history_months,
        )

    drop_pct = stats.peak_to_trough_drop_pct if stats else 0.0
    n_peers = stats.n_peers if stats else 0
    history_months = stats.history_months if stats else 12

    hkd_note = (
        f" (lưu ý cỡ mẫu toàn danh mục HKD n={HKD_SAMPLE_SIZE}; chỉ mang tính tham khảo)."
        if is_hkd
        else "."
    )
    summary_vi = (
        f"Cold-Start (<24 tháng): ngành '{ma_nganh or 'danh mục'}' (n={n_peers}) lịch sử "
        f"{history_months} tháng giảm {drop_pct:.1f}% từ đỉnh ({stats.peak_month if stats else '2025-12'}) "
        f"xuống đáy ({stats.trough_month if stats else '2026-02'}). "
        f"Giữ nguyên B(k) gốc; chạy độ nhạy tiến tới bằng Preset What-If "
        f"(revenue_shock_pct={drop_pct:.1f}%){hkd_note}"
    )

    return (
        SeasonalOverlaySignal(
            status="cold_start",
            hidden_gap_detected=False,
            hidden_gap_weeks=[],
            peak_to_trough_drop_pct=drop_pct,
            recommended_what_if_shock_pct=drop_pct,
            industry_sample_size=n_peers,
            summary_vi=summary_vi,
        ),
        history_months,
    )
