"""Master Business Rules & Parameters Register (R-01 to R-25, incl. R-19b).

Every constant carries its BRD v2.9 §9.2 / D04 §VI provenance tag (OFFICIAL, REFERENCE, TEAM)
so methodology metadata can be exposed cleanly in `/api/v1/cases/{sme_id}/analyze`.
"""

from __future__ import annotations

from typing import Any

REFERENCE_DATE_DEFAULT = "2026-12-03"

# R-02: Safety Buffer
SAFETY_BUFFER_DAYS = 14
DAYS_IN_MONTH = 30
SAFETY_BUFFER_FLOOR_VND = 30_000_000

# R-10 / R-11 / R-12: Sizing, minimum facility, minimum days of use
PVPB_REV_UNSECURED_CAP_VND = 2_000_000_000
PVPB_REV_UNSECURED_MIN_REV_VND = 20_000_000_000
MIN_FACILITY_VND = 50_000_000
MIN_DAYS_OF_USE = 7

# R-13: Tenor guardrails
TENOR_PENALTY_RATIO = 1.25
TENOR_PENALTY_PTS = 25.0
TENOR_EXCLUDE_RATIO = 1.50

# R-14 / R-16 / R-17: Illustrative risk-based pricing & scoring weights
RATE_ROUND_DECIMALS = 4
W1_TIMING_CAP_DAYS = 4
CIC_RATE_COEFF: dict[int, float] = {
    1: 0.15,
    2: 0.55,
    3: 0.85,
    4: 1.0,
    5: 1.0,
}
YOUNG_FIRM_YEARS = 3
YOUNG_FIRM_COEFF_ADD = 0.10

# R-16: Scoring weights (Normal vs Urgent <= 4 days and 0 owner bridge days)
URGENT_DAYS_THRESHOLD = 4
SCORING_WEIGHTS_NORMAL: dict[str, float] = {
    "coverage": 0.34,
    "cost": 0.36,
    "timing": 0.16,
    "tenor": 0.14,
}
SCORING_WEIGHTS_URGENT: dict[str, float] = {
    "coverage": 0.30,
    "cost": 0.16,
    "timing": 0.40,
    "tenor": 0.14,
}

# R-17: Scoring shape constants
COST_SCORE_CEILING_RATIO = 0.10
LATE_DISBURSEMENT_TIMING_SCORE = 0.15

# R-18: Coverage thresholds & blended stacking (BRD v2.9 / D04 §VI)
COVERAGE_FINANCE_MIN = 0.70
COVERAGE_PARTIAL_MIN = 0.45
STACKING_COVERAGE_MIN = 0.70
STACKING_COVERAGE_MAX = 0.999
MAX_BLENDED_FACILITIES = 2

# R-19 / R-19b: Structural-loss override & post-trough non-recovery gate
# Note: Per D04 §VI & Appendix D.1, DQ11 / debt-to-revenue are independent debt checks, NOT an R-19b trigger.
STRUCTURAL_MARGIN_GAP_MIN = 0.005  # 0.5 percentage points

# R-21 / R-22 / R-23: Non-credit levers, lumpy spike, HKD alternative-data check
NON_CREDIT_EARLY_PAY_DISCOUNT = 0.015
LUMPY_SPIKE_MULTIPLIER = 1.8
HKD_DQ06_MIN_RATIO = 0.70
HKD_DQ06_MAX_RATIO = 1.15

# Circular 29/2026 living-needs exemption threshold (NOT applicable to commercial HKD WC)
CIRCULAR_29_LIVING_EXEMPT_VND = 400_000_000

RULE_PROVENANCE: dict[str, dict[str, str]] = {
    "R-01": {"name": "Reference Cash Position B(k)", "origin": "OFFICIAL"},
    "R-02": {"name": "Safety Buffer (14/30 * opex, floor 30M)", "origin": "REFERENCE"},
    "R-03": {"name": "Financing Need ceil_1m(buffer - min B(k))", "origin": "REFERENCE"},
    "R-04": {"name": "Factual Cash Deficit max(0, -min B(k))", "origin": "OFFICIAL"},
    "R-05": {"name": "Need Date Alignment", "origin": "TEAM"},
    "R-06": {"name": "10 Appendix A Eligibility Rules", "origin": "OFFICIAL"},
    "R-07": {"name": "P-EXIST Provider = Main Bank", "origin": "TEAM"},
    "R-08": {"name": "Agricultural Collateral (dat_nong_nghiep | kho_nong_san)", "origin": "TEAM"},
    "R-09": {"name": "Verifiable Funding Bases", "origin": "TEAM"},
    "R-10": {"name": "Facility Sizing & P-VPB-REV 2B Unsecured Cap", "origin": "REFERENCE"},
    "R-11": {"name": "Minimum Facility 50M VND", "origin": "REFERENCE"},
    "R-12": {"name": "Days of Use (min 7d)", "origin": "REF+TEAM"},
    "R-13": {"name": "Tenor Guardrails (1.25x -25pts, 1.5x exclude)", "origin": "REFERENCE"},
    "R-14": {"name": "Illustrative Risk-Based Rate", "origin": "REFERENCE"},
    "R-15": {"name": "Total Financing Cost", "origin": "REFERENCE"},
    "R-16": {"name": "Normal vs Urgent Scoring Weights", "origin": "REFERENCE"},
    "R-17": {"name": "Bounded Score Component Shapes", "origin": "REF+TEAM"},
    "R-18": {"name": "Coverage Thresholds & SciPy MILP Residual Stacking", "origin": "REFERENCE"},
    "R-19": {"name": "Structural-Loss Override", "origin": "REF+TEAM"},
    "R-19b": {"name": "Persistent-Gap & Rollover Gate (HKD)", "origin": "TEAM"},
    "R-20": {"name": "Conservative Net Benefit", "origin": "TEAM"},
    "R-21": {"name": "Non-Credit Levers", "origin": "TEAM"},
    "R-22": {"name": "Lumpy Spike Detection (>= 1.8x median)", "origin": "TEAM"},
    "R-23": {"name": "HKD Revenue Cross-Check DQ06 (70%-115%)", "origin": "TEAM"},
    "R-24": {"name": "AI Guardrails & Numeric Verifier", "origin": "TEAM"},
    "R-25": {"name": "Governance, Revocation & Blocking Lock", "origin": "TEAM"},
}


def get_methodology_metadata() -> dict[str, Any]:
    """Return structured rule provenance and key numerical thresholds."""
    return {
        "reference_date_default": REFERENCE_DATE_DEFAULT,
        "safety_buffer_days": SAFETY_BUFFER_DAYS,
        "safety_buffer_floor_vnd": SAFETY_BUFFER_FLOOR_VND,
        "min_facility_vnd": MIN_FACILITY_VND,
        "min_days_of_use": MIN_DAYS_OF_USE,
        "scoring_weights_normal": dict(SCORING_WEIGHTS_NORMAL),
        "scoring_weights_urgent": dict(SCORING_WEIGHTS_URGENT),
        "coverage_finance_min": COVERAGE_FINANCE_MIN,
        "coverage_partial_min": COVERAGE_PARTIAL_MIN,
        "max_blended_facilities": MAX_BLENDED_FACILITIES,
        "rules": RULE_PROVENANCE,
    }
