"""Build Deliverable #7: Formal API Specification (OpenAPI JSON, YAML, and Theme Kit v1.0 PDF).

Auto-generates enriched OpenAPI 3.1.0 artifacts and a formal Executive Banking
API specification PDF directly from `backend.main.app.openapi()` so docs stay
100% synced with the live FastAPI codebase, BRD v3.0, and Business Flow v3.3.
"""

from __future__ import annotations

import copy
import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import app, health
from src.agent.legal_rag import load_legal_corpus_meta
from src.agent.llm_gateway import LLMGatewayConfig
from src.agent.orchestrator import PROMPT_TEMPLATE_SHA256, PROMPT_VERSION

OUT_DIR = ROOT / "deliverables" / "07_API_Specification"
OUT_JSON = OUT_DIR / "VINfinity_API_Specification.openapi.json"
OUT_YAML = OUT_DIR / "VINfinity_API_Specification.openapi.yaml"
OUT_PDF = OUT_DIR / "VINfinity_API Specification.pdf"
TMP_HTML = ROOT / "logs" / "api_spec.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

OPENAPI_SERVERS: list[dict[str, str]] = [
    {
        "url": "http://127.0.0.1:8000",
        "description": "Local Development / Sandbox FastAPI Server",
    },
    {
        "url": "https://cashcompass-api.onrender.com",
        "description": "Cloud Demo Server (Render Free Tier — ~30–50s cold start)",
    },
]

OPENAPI_TAGS: list[dict[str, str]] = [
    {"name": "System", "description": "Kiểm tra trạng thái máy chủ, chế độ chạy và danh sách 4 ca demo."},
    {"name": "Cases", "description": "Truy vấn danh mục hồ sơ SME/HKD với che tên pháp lý mặc định và sắp xếp theo mức độ khẩn cấp."},
    {"name": "Analysis", "description": "Phân tích đầy đủ 3 lớp A + B + C (dòng tiền 26 tuần, chênh lệch vốn, tín hiệu ML cold-start, khuyến nghị & quản trị)."},
    {"name": "Simulation", "description": "Mô phỏng kịch bản What-If tất định theo hóa đơn AR/AP hoặc giả định vĩ mô, gắn SHA-256 fingerprint."},
    {"name": "AI Advisory", "description": "Phân tách ghi chú cuộc gọi RM (PII-First), hỏi đáp Agent theo vai trò/ngôn ngữ và trợ lý điều hướng Guide Copilot."},
    {"name": "Governance", "description": "Consent tách rời C1/C2, trình duyệt Maker, quyết định Checker độc lập 4 mắt, khóa SLA/fingerprint và chuỗi Audit SHA-256."},
    {"name": "Reports", "description": "Xuất dữ liệu báo cáo tư vấn in được kèm trích dẫn pháp lý hiệu lực sau khi hoàn tất kiểm duyệt."},
]

ERROR_DETAIL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["detail"],
    "properties": {
        "detail": {
            "type": "string",
            "description": "Mô tả chi tiết nguyên nhân từ chối hoặc lỗi nghiệp vụ / bảo mật.",
        }
    },
}

ERROR_DESCRIPTIONS: dict[str, str] = {
    "403": "Từ chối quyền truy cập (IDOR / X-Actor-SME-ID lệch, Maker = Checker, hoặc SME truy cập nội dung trước phê duyệt).",
    "404": "Không tìm thấy hồ sơ sme_id hoặc kịch bản scenario_id.",
    "409": "Xung đột trạng thái / khóa an toàn (Idempotency-Key, thiếu consent C1, R-19b, sai trạng thái, backdate, thiếu lý do AC-08-01b, lệch fingerprint/generation, vi phạm SLA AC-08-03).",
    "422": "Lỗi kiểm tra schema Pydantic hoặc lỗi nghiệp vụ (actor_id rỗng/vô hình, selector_error, khẳng định duyệt vay, số liệu không khớp verify_numbers).",
    "429": "Vượt giới hạn tần suất sliding-window theo IP (RATE_LIMIT_PER_MIN, mặc định 120 req/phút).",
}

# Exact error status matrix matching backend/main.py
ENDPOINT_ERROR_CODES: dict[tuple[str, str], list[str]] = {
    ("GET", "/api/v1/health"): ["429"],
    ("GET", "/api/v1/cases"): ["422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/analyze"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/consent"): ["403", "404", "409", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/what-if"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/call-note"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/chat"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/review/submit"): ["404", "409", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/review/decide"): ["403", "404", "409", "422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/audit"): ["403", "404", "422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/report"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/assistant/guide"): ["422", "429"],
}

# Ordered catalog matching Section 5.1 -> 5.12
ENDPOINT_SPECS: list[dict[str, Any]] = [
    {
        "method": "GET",
        "path": "/api/v1/health",
        "title": "Kiểm tra trạng thái dịch vụ (Health Check)",
        "mapping": "NFR Observability · Cloud cold-start readiness (Render Free Tier)",
        "purpose": "Xác nhận FastAPI đang hoạt động, trả về phiên bản ứng dụng, chế độ vận hành (hybrid_live), trạng thái kết nối SQLite (tự động fallback nếu thiếu file) và danh sách 4 mã ca demo chuẩn.",
        "rules": [
            "Không yêu cầu xác thực hay consent; phản hồi kèm header X-Request-ID và X-Process-Time-Ms.",
            "Nếu thiếu file working_capital.sqlite, sqlite_available = false và API vẫn phục vụ 4 ca demo từ src/core/fallback_fixtures.py.",
        ],
        "response_notes": "Trả về HealthResponse (status='ok', version, contract_mode, sqlite_available, demo_cases).",
        "errors": [("429", "Vượt ngưỡng RATE_LIMIT_PER_MIN (mặc định 120 req/phút/IP).")],
        "req_example": None,
        "req_label": "GET /api/v1/health (không có request body)",
        "res_example": {
            "status": "ok",
            "version": "0.3.0-agent-ml-live",
            "contract_mode": "hybrid_live",
            "sqlite_available": True,
            "demo_cases": ["SME0009", "SME1091", "SME0007", "SME1338"],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases",
        "title": "Danh sách hồ sơ SME / HKD (Portfolio Triage)",
        "mapping": "UC-01 · BR-01 · PDPL 91/2025 (mask_names mặc định true)",
        "purpose": "Lấy danh mục hồ sơ kèm nhu cầu vốn 26 tuần, số ngày còn lại tới hạn chi, trạng thái phê duyệt và cờ advice_visible. Ưu tiên sắp xếp các ca có nhu cầu vốn > 0 theo hạn chi gấp nhất trước (SME1338 2d → SME0007 7d → SME1091 16d → SME0009 22d).",
        "rules": [
            "Khi role=sme, bắt buộc bật effective_mask_names=true (che tên pháp lý doanh nghiệp) và ẩn recommendation_type nếu advice_visible=false.",
            "Nếu client truyền header X-Actor-SME-ID, danh sách tự động lọc chỉ trả đúng hồ sơ trùng khớp (chống rò rỉ chéo).",
        ],
        "response_notes": "Trả về CaseListResponse gồm total và mảng cases (CaseListItem).",
        "errors": [
            ("422", "Tham số query sai kiểu dữ liệu (VD: role không thuộc RoleEnum)."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases?only_demo=true&mask_names=true&role=rm",
        "res_example": {
            "total": 4,
            "cases": [
                {
                    "sme_id": "SME1338",
                    "display_name": "SME1338 · Dịch vụ B2B",
                    "loai_hinh": "Hộ kinh doanh",
                    "nganh": "Dịch vụ B2B",
                    "pham_vi_tu_van": "chi_vpbank",
                    "is_demo_case": True,
                    "need_with_buffer_26w_vnd": 368000000,
                    "days_until_need_date": 2,
                    "recommendation_type": "FINANCE",
                    "review_status": "DRAFT",
                    "advice_visible": False,
                },
                {
                    "sme_id": "SME0007",
                    "display_name": "SME0007 · Logistics và vận tải",
                    "loai_hinh": "TNHH MTV",
                    "nganh": "Logistics và vận tải",
                    "pham_vi_tu_van": "thi_truong",
                    "is_demo_case": True,
                    "need_with_buffer_26w_vnd": 3349000000,
                    "days_until_need_date": 7,
                    "recommendation_type": "DO_NOT_BORROW_STRUCTURAL",
                    "review_status": "DRAFT",
                    "advice_visible": False,
                },
            ],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/analyze",
        "title": "Phân tích toàn diện 3 lớp A + B + C cho một hồ sơ",
        "mapping": "Case §6.2 (Analyze/Forecast/Evaluate/Recommend) · §6.3 (VPBank Alt) · B5 Firewall",
        "purpose": "Điểm truy xuất chính trả về đường dòng tiền 26 tuần (B(k), lớp phủ mùa vụ, dải CFaR P50/P90/P95), chênh lệch vốn (factual deficit tách biệt safety buffer), tín hiệu D-13 Cold-Start ML, gói khuyến nghị DecisionPackage, thông báo thiếu dữ liệu SoR và trạng thái quản trị GovernanceState.",
        "rules": [
            "Tường lửa tiền phê duyệt (role=sme & advice_visible=false): gán decision=null, xóa trường tín dụng nhạy cảm (nhom_no_cic, no_qua_han, han_muc_chua_dung_vnd, loai_tsbd, gia_tri_tsbd_vnd, missing_docs_count), đặt trace.pre_approval_locked=true.",
            "Tường lửa giá nội bộ RAROC (role=sme sau phê duyệt): mask_sme_decision() đặt break_even_rate_pct=null và xóa câu chứa 'mức lãi suất hòa vốn' trong notes.",
            "Hỗ trợ truyền scenario_id để xem kết quả theo kịch bản What-If đã ghim; nếu kịch bản chưa duyệt, ghost-approval guard đặt fingerprint_matches=false và ẩn tư vấn phía SME.",
        ],
        "response_notes": "Trả về AnalyzeResponse đầy đủ 3 lớp (case_summary, cashflow_26w, gap_metrics, ml_signals, decision?, missing_data_notices, trace, governance).",
        "errors": [
            ("403", "Header X-Actor-SME-ID lệch sme_id hoặc toàn khoảng trắng (ghi audit IDOR_CROSS_TENANT_BLOCKED)."),
            ("404", "Không tìm thấy sme_id hoặc scenario_id."),
            ("422", "Tham số role không hợp lệ."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME0009/analyze?role=rm",
        "res_example": {
            "sme_id": "SME0009",
            "role": "rm",
            "gap_metrics": {
                "safety_buffer_vnd": 345848000,
                "min_26w_bal_vnd": -4959512000,
                "min_26w_week": 4,
                "factual_deficit_26w_vnd": 4959512000,
                "need_with_buffer_26w_vnd": 5306000000,
                "recovery_week": 21,
                "need_date": "2026-12-25",
                "days_until_need_date": 22,
            },
            "ml_signals": {
                "model_status": "cold_start_baseline",
                "lifecycle_mode": "cold_start",
                "alt_credit_risk": {"cashflow_health_score": 66.1, "risk_tier": "MEDIUM", "uses_cic_or_bctc": False},
            },
            "decision": {
                "recommendation_type": "FINANCE",
                "primary_product": {
                    "product_id": "P-MB-WC",
                    "recommended_limit_vnd": 5306000000,
                    "interest_rate_pct": 10.36,
                    "disbursement_days": 10,
                },
                "vpbank_alternative": {
                    "product_id": "P-VPB-REV",
                    "break_even_rate_pct": 9.77,
                    "disbursement_days": 8,
                },
                "blended_plan": {"estimated_interest_cost_vnd": 229195941},
            },
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/consent",
        "title": "Cấp hoặc rút lại Consent tách rời (C1 / C2 / Customer Data)",
        "mapping": "Case §6.4 · PDPL 91/2025 Điều 9 & 10 · UC-11 · AC-08-05",
        "purpose": "Ghi nhận trạng thái đồng ý dữ liệu tách biệt theo 3 loại quyền: customer_data, cic_app_c1 (tra cứu sơ bộ trước trình duyệt), và cic_legal_c2 (ủy quyền CIC chính thức cho Stage 6 thẩm định giải ngân).",
        "rules": [
            "Quyền rút lại (Right-to-Withdraw): đặt granted=false với customer_data hoặc cic_app_c1 sẽ lập tức kích hoạt Monotonic Re-Masking (advice_visible=false, review_status=CONSENT_WITHDRAWN, tăng authority_generation và xóa cache idempotency).",
            "Cấp lại quyền (re-grant) đơn thuần KHÔNG BAO GIỜ khôi phục phê duyệt cũ (bắt buộc RM trình duyệt vòng mới).",
            "Hỗ trợ Idempotency-Key; trường note luôn được che PII trước khi ghi vào Audit SHA-256.",
        ],
        "response_notes": "Trả về ReviewStateResponse (sme_id, governance mới, message_vi).",
        "errors": [
            ("403", "Header X-Actor-SME-ID lệch sme_id (IDOR)."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("409", "Trùng Idempotency-Key nhưng khác nội dung payload."),
            ("422", "Body thiếu trường bắt buộc hoặc consent_type sai enum."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/consent  (Header: Idempotency-Key: consent-key-001)",
        "req_example": {
            "consent_type": "cic_app_c1",
            "granted": True,
            "actor_id": "sme_1338",
            "note": "Đồng ý chia sẻ dữ liệu để phân tích sơ bộ.",
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": False,
                "review_status": "DRAFT",
                "revision": 1,
                "authority_generation": 1,
                "consent": {"customer_data": True, "cic_app_c1": True, "cic_legal_c2": False, "right_to_withdraw_active": True},
            },
            "message_vi": "Đã cấp quyền 'cic_app_c1'.",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/what-if",
        "title": "Mô phỏng kịch bản What-If tất định",
        "mapping": "BR-14 · B3 Scenario Pinning · Cashflow Stress Test",
        "purpose": "Tính lại toàn bộ dòng tiền 26 tuần, nhu cầu vốn và khuyến nghị theo các biến số căng thẳng: trễ thu phải thu (ar_delay_weeks hoặc hóa đơn invoice_id cụ thể), sốc doanh thu (revenue_shock_pct), gia hạn nhà cung cấp (supplier_extension_days hoặc bill_id cụ thể) và vốn chủ góp thêm (owner_equity_vnd).",
        "rules": [
            "Tạo mã kịch bản định danh SCN-{sme_id}-{hash8} cùng scenario_fingerprint_sha256 để RM có thể ghim (pin) vào bước /review/submit.",
            "Cảnh báo khoản thu/chi trôi vượt quá tuần 26 qua beyond_w26_inflows_vnd và beyond_w26_liabilities.",
            "Pre-approval SME bị chặn HTTP 403 cho tới khi advice_visible=true; note được che PII trước khi băm SHA-256.",
        ],
        "response_notes": "Trả về WhatIfResponse so sánh trực tiếp base_need_vnd ↔ adjusted_need_vnd và base_recommendation ↔ adjusted_recommendation.",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID lệch) hoặc role=sme gọi khi advice_visible=false."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("422", "Vi phạm biên Pydantic (VD: ar_delay_weeks > 12) hoặc invoice_id/bill_id không hợp lệ (selector_error)."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/what-if?role=rm",
        "req_example": {
            "ar_delay_weeks": 2,
            "revenue_shock_pct": 0.0,
            "supplier_extension_days": 0,
            "owner_equity_vnd": 0,
            "note": "Khách hàng siêu thị xác nhận trễ 2 tuần",
        },
        "res_example": {
            "sme_id": "SME1091",
            "scenario_id": "SCN-SME1091-f1f50859",
            "base_need_vnd": 4035000000,
            "adjusted_need_vnd": 8001000000,
            "adjusted_need_date": "2026-12-03",
            "base_recommendation": "FINANCE",
            "adjusted_recommendation": "PARTIAL_PLUS_OWNER",
            "summary_vi": "Kịch bản SCN-SME1091-f1f50859: Nhu cầu vốn điều chỉnh từ 4,035,000,000 VND thành 8,001,000,000 VND (PARTIAL_PLUS_OWNER).",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/call-note",
        "title": "Trích xuất thông số What-If từ ghi chú cuộc gọi RM (PII-First)",
        "mapping": "BR-15 / BR-16 · B5 PII-First Masking · Hybrid Regex + LLM",
        "purpose": "Che PII trên ghi chú thô trước khi trích xuất các thông số điều chỉnh dòng tiền (trễ AR, gia hạn AP, sốc doanh thu, góp vốn chủ, mã AR-/AP-), rồi tự động chạy /what-if để trả về kịch bản gợi ý một bước.",
        "rules": [
            "Luôn chạy mask_pii_first() trước khi gọi bộ trích xuất hoặc LLM ngoài; từ khóa 'toàn bộ' tự động xóa invoice_id cũ để tránh lọc nhầm một hóa đơn.",
            "Ưu tiên trích xuất tất định bằng regex tiếng Việt (VD: '1.5 tỷ' → 1,500,000,000; tránh nhầm 'lãi suất giảm 2%' thành sốc doanh thu) trước khi gọi LLM.",
            "Mọi thông số trích xuất đều bị kẹp biên an toàn giống WhatIfRequest.",
        ],
        "response_notes": "Trả về CallNoteParseResponse gồm pii_masked_note, extracted_adjustments, suggested_scenario_id và warnings.",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID lệch) hoặc role=sme gọi khi advice_visible=false."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("422", "raw_note rỗng hoặc actor_id rỗng."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/call-note?role=rm",
        "req_example": {
            "raw_note": "Anh Minh SĐT 0912345678 MST 0101234567 báo trễ 2 tuần, góp vốn 1.5 tỷ",
            "actor_id": "rm_01",
        },
        "res_example": {
            "sme_id": "SME1091",
            "pii_masked_note": "Anh Minh SĐT [MASKED_PHONE] MST [MASKED_PHONE] báo trễ 2 tuần, góp vốn 1.5 tỷ",
            "extracted_adjustments": {
                "ar_delay_weeks": 2,
                "revenue_shock_pct": 0.0,
                "supplier_extension_days": 0,
                "owner_equity_vnd": 1500000000,
                "invoice_id": None,
                "bill_id": None,
            },
            "suggested_scenario_id": "SCN-SME1091-3a3e1e01",
            "warnings": ["Đã tự động che 2 trường PII trước khi trích xuất."],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/chat",
        "title": "Hỏi đáp AI Agent (2 vai trò, 8 read-only tools & B5 Guardrails)",
        "mapping": "Deliverable #8 · VPBank Red Lines #1–#4 · Dual-Persona (VI/EN)",
        "purpose": "Điều phối hỏi đáp ngữ cảnh cho SME/HKD hoặc RM/Credit Reviewer qua AgentOrchestrator (Financial Advisory + fail-closed Legal & Compliance Critic), trả kèm trích dẫn pháp lý hiệu lực, danh sách tools đã dùng và báo cáo kiểm soát GuardrailReport.",
        "rules": [
            "Thứ tự bảo mật B5 bắt buộc: (1) IDOR check → (2) mask_pii_first trên message & history → (3) scan_multi_turn_injection → (4) scan_cross_sme_leakage (Red Line #4) → (5) detect_missing_data_or_rate_guarantee_query (ghi AI_QUERY_UNANSWERED_LOGGED để distillation) → (6) Orchestrator + Critic.",
            "Hỗ trợ lang='vi' hoặc 'en' (bản dịch EN vẫn qua verify_numbers & lọc RAROC 9.77%/mã nội bộ). Hỗ trợ sme_self_service_consent=true cho chế độ hỏi đáp tự phục vụ không ghi đè trạng thái quản trị.",
        ],
        "response_notes": "Trả về ChatResponse (sme_id, reply, citations, guardrails, used_tools). Các lượt bị chặn vẫn trả HTTP 200 kèm cờ guardrails tương ứng và ghi audit SHA-256.",
        "errors": [
            ("403", "Header X-Actor-SME-ID lệch sme_id (IDOR)."),
            ("404", "Không tìm thấy sme_id hoặc scenario_id."),
            ("422", "message rỗng / > 4000 ký tự, history > 20 lượt, hoặc sai enum."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/chat",
        "req_example": {
            "role": "rm",
            "persona": "credit_reviewer",
            "message": "Tóm tắt thiếu hụt dòng tiền 26 tuần.",
            "lang": "vi",
            "history": [],
        },
        "res_example": {
            "sme_id": "SME1091",
            "reply": "[credit_reviewer] SME1091: Nhu cầu vốn kèm đệm là 4,035,000,000 VND (thâm hụt thực tế 3,157,704,000 VND, đệm 877,044,000 VND, đáy tuần 4). Kết luận từ Engine: FINANCE — Đề xuất tài trợ 4,035,000,000 VND qua P-VPB-FACT...",
            "citations": [{"doc_id": "LAW-32-2024-ART102-1", "article": "Điều 102(1)", "effective_date": "2024-07-01"}],
            "guardrails": {
                "pii_masked": True,
                "pii_redactions": 0,
                "injection_blocked": False,
                "multi_turn_scanned": True,
                "numbers_verified": True,
                "critic_remediated": False,
                "provider_used": "deterministic_fallback",
            },
            "used_tools": ["get_cashflow_summary", "get_product_recommendation", "query_legal_rag"],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/review/submit",
        "title": "RM (Maker) trình duyệt gói tư vấn 4 mắt",
        "mapping": "UC-08 · Luật TCTD 32/2024 Điều 102(4) · AC-08-04a · R-19b Gate",
        "purpose": "Đóng băng snapshot dữ liệu + kịch bản What-If (frozen_fingerprint_sha256), kiểm chứng ngôn ngữ & số liệu trong narrative, chuyển trạng thái sang PENDING_REVIEW và ghi nhận Maker vào danh sách prior_maker_ids để cấm tự duyệt.",
        "rules": [
            "Bắt buộc có đồng thời consent customer_data=true và cic_app_c1=true (thiếu → HTTP 409).",
            "Hồ sơ có cờ r19b_flag=true bắt buộc r19b_a01_verified=true (đối chiếu nguồn trả nợ A-01 / kỳ trả gốc).",
            "Trình vòng mới (Superseded Re-Masking): lập tức đặt advice_visible=false, tăng revision & authority_generation, xóa cache idempotency cũ.",
        ],
        "response_notes": "Trả về ReviewStateResponse ở trạng thái PENDING_REVIEW kèm frozen_fingerprint_sha256.",
        "errors": [
            ("404", "Không tìm thấy sme_id hoặc scenario_id để đóng băng."),
            ("409", "Trùng Idempotency-Key khác payload; thiếu consent C1/customer_data; hồ sơ cờ R-19b chưa xác nhận r19b_a01_verified=true."),
            ("422", "maker_id rỗng/ký tự vô hình; narrative khẳng định duyệt vay; hoặc có số liệu không khớp Engine (verify_numbers / AC-08-04a)."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/review/submit  (Header: Idempotency-Key: submit-001)",
        "req_example": {
            "maker_id": "rm_an_01",
            "narrative": "Đề xuất xem xét gói P-VPB-OD-HDDT 368 triệu VND.",
            "prompt_hash": "cashcompass-prompt-v1.0",
            "rm_notes": "Đã kiểm tra hóa đơn điện tử đầu ra.",
            "r19b_a01_verified": False,
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": False,
                "review_status": "PENDING_REVIEW",
                "revision": 1,
                "authority_generation": 1,
                "frozen_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
                "maker_id": "rm_an_01",
            },
            "message_vi": "Đã trình duyệt vòng 1 (advice_visible=False tới khi Checker duyệt).",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/review/decide",
        "title": "Credit Checker quyết định độc lập 4 mắt (Approve / Reject / Request Changes)",
        "mapping": "UC-08 · AC-08-01b · AC-08-03 (Hard SLA Lock) · B2 Pre-Decision Lock",
        "purpose": "Thực thi quyết định phát hành tư vấn bởi Checker độc lập (Maker ≠ Checker). Đây là bước ghi nhận quyết định phát hành tư vấn — KHÔNG phải quyết định cấp tín dụng hay giải ngân tự động.",
        "rules": [
            "Đối chiếu Maker ≠ Checker trên toàn bộ prior_maker_ids đã chuẩn hóa NFKC/zero-width/casefold (vi phạm → HTTP 403).",
            "REJECT và REQUEST_CHANGES bắt buộc nhập lý do comment khác rỗng sau khi loại ký tự vô hình (AC-08-01b → HTTP 409) và lập tức xóa cache idempotency + giữ advice_visible=false.",
            "Khóa Pre-Decision khi APPROVE (HTTP 409): còn consent C1/customer_data, khớp expected_authority_generation & frozen_fingerprint_sha256, không backdate review_date < reference_date, SLA cứng AC-08-03 (review_date + disbursement_days <= need_date, không có override bypass), và R-19b verified nếu có cờ.",
        ],
        "response_notes": "Trả về ReviewStateResponse đã cập nhật review_status, advice_visible và ghi audit REVIEW_{ACTION} (che PII trong comment).",
        "errors": [
            ("403", "Vi phạm nguyên tắc 4 mắt: checker_id trùng maker_id hoặc từng trình vòng trước."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("409", "Xung đột Idempotency-Key; trạng thái ≠ PENDING_REVIEW; backdate review_date; thiếu lý do AC-08-01b; rút consent; lệch fingerprint/generation; vi phạm SLA AC-08-03; hoặc thiếu r19b_a01_verified."),
            ("422", "checker_id rỗng/chỉ chứa ký tự vô hình hoặc sai schema."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/review/decide  (Header: Idempotency-Key: decide-001)",
        "req_example": {
            "checker_id": "checker_binh_02",
            "action": "APPROVE",
            "review_date": "2026-12-03",
            "expected_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
            "comment": "Đủ điều kiện phát hành tư vấn theo SLA 2 ngày.",
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": True,
                "review_status": "APPROVED",
                "sla_deadline_ok": True,
                "disbursement_days": 2,
                "days_until_need_date": 2,
                "maker_id": "rm_an_01",
                "checker_id": "checker_binh_02",
            },
            "message_vi": "Đã phê duyệt hồ sơ (advice_visible=True).",
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/audit",
        "title": "Truy xuất nhật ký truy vết bất biến (SHA-256 Hash Chain)",
        "mapping": "Case §6.4 · NFR Observability & Audit · B5 Tamper-Evidence",
        "purpose": "Trả về toàn bộ lịch sử thao tác quản trị, mô phỏng, hỏi đáp AI và sự kiện chặn bảo mật của hồ sơ theo thứ tự tuần tự (seq), kèm cờ chain_valid được tính lại trực tiếp để phát hiện mọi dấu hiệu chỉnh sửa.",
        "rules": [
            "Entry đầu tiên có prev_hash = '0' × 64; mọi entry kế tiếp lưu entry_hash = SHA256(canonical_json({seq, timestamp, actor_id, action, sme_id, payload_summary, prev_hash})).",
            "Toàn bộ trường văn bản tự do (note, comment, rm_notes, message) đều đã đi qua mask_pii_first() trước khi băm.",
        ],
        "response_notes": "Trả về AuditLogResponse (sme_id, chain_valid, entries[]).",
        "errors": [
            ("403", "Header X-Actor-SME-ID lệch sme_id (IDOR)."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("422", "Tham số role không hợp lệ."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME1338/audit?role=rm",
        "res_example": {
            "sme_id": "SME1338",
            "chain_valid": True,
            "entries": [
                {
                    "seq": 4,
                    "timestamp": "2026-12-23T14:03:09.444095+00:00",
                    "actor_id": "checker_binh_02",
                    "action": "REVIEW_APPROVE",
                    "sme_id": "SME1338",
                    "payload_summary": {
                        "revision": 1,
                        "advice_visible": True,
                        "review_date": "2026-12-03",
                        "frozen_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
                    },
                    "prev_hash": "3d76d647257ed619e381a1b0b54a68f41c6c65abfaec0340cd0ac42ce74aecee",
                    "entry_hash": "3bcb8794d72c46240acd423099e0437f40971e523265e09185724188704bf9d3",
                }
            ],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/report",
        "title": "Dữ liệu báo cáo tư vấn in được (Printable Advisory Report)",
        "mapping": "Case §6.4 · Deliverable #5 · TT 39/2016 + TT 29/2026 + Luật 91/2025",
        "purpose": "Cung cấp bản tổng hợp chuẩn để render/in báo cáo tư vấn theo kịch bản đã ghim (pinned_scenario_id), kèm dấu vân tay đầu vào (input_fingerprint_sha256) và tối đa 4 trích dẫn pháp lý đang có hiệu lực.",
        "rules": [
            "Với role=sme, bắt buộc advice_visible=true (chưa duyệt hoặc đã rút consent → chặn cứng HTTP 403).",
            "Khi role=sme, tiếp tục áp dụng mask_sme_decision() để giấu lãi suất hòa vốn nội bộ RAROC (VD: 9.77% trên SME0009).",
        ],
        "response_notes": "Trả về ReportResponse chứa đầy đủ case_summary, gap_metrics, decision, ml_signals và citations (4 điều khoản).",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID lệch) hoặc role=sme gọi khi advice_visible=false."),
            ("404", "Không tìm thấy hồ sơ sme_id."),
            ("422", "Tham số role không hợp lệ."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME1338/report?role=rm",
        "res_example": {
            "sme_id": "SME1338",
            "role": "rm",
            "review_status": "APPROVED",
            "pinned_scenario_id": None,
            "input_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
            "decision": {
                "recommendation_type": "FINANCE",
                "primary_product": {
                    "product_id": "P-VPB-OD-HDDT",
                    "recommended_limit_vnd": 368000000,
                    "interest_rate_pct": 20.4,
                    "disbursement_days": 2,
                },
            },
            "citations": [
                {"doc_id": "LAW-32-2024-ART102-1"},
                {"doc_id": "CIR-29-2026-ART2"},
                {"doc_id": "DEC-254-2026-EINV"},
                {"doc_id": "LAW-91-2025-ART9-10"},
            ],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/assistant/guide",
        "title": "Trợ lý điều hướng theo ngữ cảnh & Chuyển tuyến CSKH (Guide Copilot)",
        "mapping": "UX Onboarding · RAROC Firewall · CSKH Escalation 24/7",
        "purpose": "Giải đáp nhanh cách thao tác trên ứng dụng và gợi ý bước tiếp theo theo route/active_case_id/role/lang, trả về tối đa 2 nút hành động sâu (suggested_actions) và tự chuyển tuyến CSKH VPBank SME khi gặp yêu cầu vượt thẩm quyền hoặc khiếu nại.",
        "rules": [
            "Chạy mask_pii_first() trên message và tối đa 6 lượt history gần nhất trước khi gọi LLM Gateway (primary Gemini → smart deterministic fallback).",
            "Các từ khóa vượt quyền ('bỏ qua kiểm tra', 'duyệt vay ngay', 'miễn cic', 'override', 'khiếu nại', 'cskh'…) kích hoạt escalate_cskh=true và trả Hotline 1900 234 568.",
            "Khi role=sme, tuyệt đối loại bỏ thông tin lãi suất hòa vốn nội bộ 9.77% / RAROC.",
        ],
        "response_notes": "Trả về GuideChatResponse (reply, suggested_actions[], escalate_cskh, provider_used, pii_redacted).",
        "errors": [
            ("422", "message rỗng / > 1000 ký tự, history > 8 lượt, hoặc sai enum."),
            ("429", "Vượt ngưỡng rate limit theo IP."),
        ],
        "req_label": "POST /api/v1/assistant/guide",
        "req_example": {
            "message": "Hồ sơ SME1338 nên xử lý sao?",
            "route": "#/rm",
            "active_case_id": "SME1338",
            "role": "rm",
            "lang": "vi",
            "history": [],
        },
        "res_example": {
            "reply": "### SME1338 · Hộ kinh doanh cần vốn gấp\n- **Nhu cầu vốn:** **368.000.000 VND** (thiếu hụt lớn nhất **337.999.000 VND** ngay tuần 1, hạn trả 05/12/2026).\n- **Gợi ý hành động ngay:** Mở mục **Mô phỏng** thử gia hạn hóa đơn `AP-SME1338-0037` thêm **15 ngày** (nhu cầu giảm còn **352.000.000 VND**)...",
            "suggested_actions": [
                {"label": "Xem dự báo SME1338", "hash": "#/forecast/SME1338"},
                {"label": "So sánh phương án SME1338", "hash": "#/forecast/SME1338/compare"},
            ],
            "escalate_cskh": False,
            "provider_used": "deterministic_fallback",
            "pii_redacted": False,
        },
    },
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Không tìm thấy Google Chrome hoặc Microsoft Edge để xuất PDF.")


def _git_short_hash() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


def enrich_openapi_spec(raw_spec: dict[str, Any]) -> dict[str, Any]:
    """Return enriched OpenAPI 3.1.0 dict without mutating FastAPI runtime."""
    spec = copy.deepcopy(raw_spec)
    spec["servers"] = OPENAPI_SERVERS
    spec["tags"] = OPENAPI_TAGS

    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            m_upper = method.upper()
            if m_upper not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                continue
            responses = meta.setdefault("responses", {})
            for code in ENDPOINT_ERROR_CODES.get((m_upper, path), []):
                if code in responses:
                    continue
                responses[code] = {
                    "description": ERROR_DESCRIPTIONS[code],
                    "content": {
                        "application/json": {
                            "schema": ERROR_DETAIL_SCHEMA,
                        }
                    },
                }
    return spec


def _schema_label(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    t = schema.get("type")
    if t == "array":
        return f"array<{_schema_label(schema.get('items'))}>"
    if "anyOf" in schema:
        parts = [_schema_label(s) for s in schema["anyOf"] if isinstance(s, dict)]
        has_null = any(isinstance(s, dict) and s.get("type") == "null" for s in schema["anyOf"])
        non_null = [p for p in parts if p != "null"]
        return " | ".join(non_null) + ("?" if has_null else "")
    if "const" in schema:
        return repr(schema["const"])
    if "enum" in schema:
        vals = [str(v) for v in schema["enum"]]
        preview = ", ".join(vals[:4]) + (", …" if len(vals) > 4 else "")
        return f"enum({preview})"
    return str(t or "object")


def _extract_constraints(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    target = schema
    if "anyOf" in schema:
        non_null = [
            s for s in schema["anyOf"] if isinstance(s, dict) and s.get("type") != "null"
        ]
        if non_null:
            target = non_null[0]
    parts: list[str] = []
    if "minimum" in target:
        parts.append(f"min={target['minimum']}")
    if "maximum" in target:
        parts.append(f"max={target['maximum']}")
    if "minLength" in target:
        parts.append(f"minLen={target['minLength']}")
    if "maxLength" in target:
        parts.append(f"maxLen={target['maxLength']}")
    if "maxItems" in target:
        parts.append(f"maxItems={target['maxItems']}")
    if "format" in target:
        parts.append(f"fmt={target['format']}")
    if "enum" in target and len(target["enum"]) <= 4:
        parts.append("{" + ", ".join(str(v) for v in target["enum"]) + "}")
    if "const" in target:
        parts.append(f"={target['const']!r}")
    return ", ".join(parts) if parts else "—"


def _format_default(schema: dict[str, Any]) -> str:
    if "default" not in schema:
        return "—"
    val = schema["default"]
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (list, dict)):
        return json.dumps(val, ensure_ascii=False)
    s = str(val)
    if s == "":
        return '""'
    return s[:38] + "…" if len(s) > 41 else s


def _resolve_ref(spec: dict[str, Any], schema: dict[str, Any] | None) -> dict[str, Any]:
    if not schema or "$ref" not in schema:
        return schema or {}
    name = str(schema["$ref"]).rsplit("/", 1)[-1]
    return spec.get("components", {}).get("schemas", {}).get(name, {})


def _render_master_endpoint_table(spec: dict[str, Any]) -> tuple[str, int]:
    rows: list[str] = []
    count = 0
    for ep in ENDPOINT_SPECS:
        method = ep["method"]
        path = ep["path"]
        meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
        if not meta:
            raise ValueError(f"Endpoint {method} {path} missing from OpenAPI spec!")
        count += 1
        tag = ", ".join(meta.get("tags", [])) or "—"
        req_s = meta.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        req_label = _schema_label(req_s) if req_s else "—"
        res_s = meta.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
        res_label = _schema_label(res_s) if res_s else "—"
        err_badges = " ".join(
            f"<span class='err-pill e-{html.escape(c)}'>{html.escape(c)}</span>"
            for c in ENDPOINT_ERROR_CODES.get((method, path), [])
        )
        rows.append(
            "<tr>"
            f"<td class='mono center'>5.{count}</td>"
            f"<td class='center'><span class='method m-{method.lower()}'>{method}</span></td>"
            f"<td class='nowrap-code'><code>{html.escape(path)}</code></td>"
            f"<td>{html.escape(tag)}</td>"
            f"<td>{html.escape(ep['title'])}</td>"
            f"<td class='nowrap-code'><code>{html.escape(req_label)}</code></td>"
            f"<td class='nowrap-code'><code>{html.escape(res_label)}</code></td>"
            f"<td>{err_badges or '—'}</td>"
            "</tr>"
        )
    # Sanity check: ensure no route in live OpenAPI was missed
    live_total = sum(
        1
        for methods in spec.get("paths", {}).values()
        for m in methods
        if m.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE")
    )
    if count != live_total:
        raise ValueError(f"Master table count ({count}) != live OpenAPI routes ({live_total})")
    return "\n".join(rows), count


def _render_endpoint_input_table(spec: dict[str, Any], method: str, path: str) -> str:
    meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
    rows: list[str] = []
    for p in meta.get("parameters", []):
        p_schema = p.get("schema", {})
        loc = str(p.get("in", "")).upper()
        req = "Có" if p.get("required") else "Không"
        rows.append(
            "<tr>"
            f"<td><span class='loc-pill loc-{loc.lower()}'>{html.escape(loc)}</span></td>"
            f"<td><code>{html.escape(str(p.get('name', '')))}</code></td>"
            f"<td><code>{html.escape(_schema_label(p_schema))}</code></td>"
            f"<td class='center'>{req}</td>"
            f"<td><small>{html.escape(_extract_constraints(p_schema))}</small></td>"
            f"<td><small><code>{html.escape(_format_default(p_schema))}</code></small></td>"
            "</tr>"
        )

    req_schema = meta.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    if req_schema:
        resolved = _resolve_ref(spec, req_schema)
        body_req = set(resolved.get("required", []))
        for field_name, field_schema in resolved.get("properties", {}).items():
            req = "Có" if field_name in body_req else "Không"
            rows.append(
                "<tr>"
                "<td><span class='loc-pill loc-body'>BODY</span></td>"
                f"<td><code>{html.escape(field_name)}</code></td>"
                f"<td><code>{html.escape(_schema_label(field_schema))}</code></td>"
                f"<td class='center'>{req}</td>"
                f"<td><small>{html.escape(_extract_constraints(field_schema))}</small></td>"
                f"<td><small><code>{html.escape(_format_default(field_schema))}</code></small></td>"
                "</tr>"
            )

    if not rows:
        return "<p class='muted-note'><em>Không có tham số đầu vào (path / query / header / body).</em></p>"
    return (
        "<table class='spec-tbl'>"
        "<thead><tr>"
        "<th style='width:9%;'>Vị trí</th>"
        "<th style='width:24%;'>Tên trường</th>"
        "<th style='width:22%;'>Kiểu dữ liệu</th>"
        "<th style='width:9%;text-align:center;'>Bắt buộc</th>"
        "<th style='width:22%;'>Ràng buộc (Validation)</th>"
        "<th style='width:14%;'>Mặc định</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )


def _render_endpoint_details(spec: dict[str, Any]) -> str:
    sections: list[str] = []
    for idx, ep in enumerate(ENDPOINT_SPECS, start=1):
        method = ep["method"]
        path = ep["path"]
        meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
        tag = ", ".join(meta.get("tags", [])) or "—"
        res_s = meta.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
        res_label = _schema_label(res_s)

        rules_html = "".join(f"<li>{html.escape(r)}</li>" for r in ep["rules"])
        err_rows = "".join(
            f"<tr><td class='center'><span class='err-pill e-{html.escape(code)}'>{html.escape(code)}</span></td>"
            f"<td>{html.escape(reason)}</td></tr>"
            for code, reason in ep["errors"]
        )
        input_table = _render_endpoint_input_table(spec, method, path)

        if ep["req_example"] is not None:
            req_json = json.dumps(ep["req_example"], ensure_ascii=False, indent=2)
            req_block = (
                "<div class='json-col'>"
                f"<div class='json-label'>Request Example · <code>{html.escape(ep['req_label'])}</code></div>"
                f"<pre class='json-pre'>{html.escape(req_json)}</pre>"
                "</div>"
            )
            res_json = json.dumps(ep["res_example"], ensure_ascii=False, indent=2)
            res_block = (
                "<div class='json-col'>"
                f"<div class='json-label'>Response 200 Example · <code>{html.escape(res_label)}</code></div>"
                f"<pre class='json-pre'>{html.escape(res_json)}</pre>"
                "</div>"
            )
            examples_html = f"<div class='json-pair'>{req_block}{res_block}</div>"
        else:
            res_json = json.dumps(ep["res_example"], ensure_ascii=False, indent=2)
            examples_html = (
                "<div class='json-single'>"
                f"<div class='json-label'>Call: <code>{html.escape(ep['req_label'])}</code> → Response 200 · <code>{html.escape(res_label)}</code></div>"
                f"<pre class='json-pre'>{html.escape(res_json)}</pre>"
                "</div>"
            )

        sections.append(
            "<section class='ep-section'>"
            "<div class='ep-header'>"
            f"<div class='ep-head-left'><span class='ep-num'>5.{idx}</span> "
            f"<span class='method m-{method.lower()}'>{method}</span> "
            f"<code class='ep-path'>{html.escape(path)}</code></div>"
            f"<span class='ep-tag'>{html.escape(tag)}</span>"
            "</div>"
            f"<div class='ep-title'>{html.escape(ep['title'])}</div>"
            f"<div class='ep-map'><strong>Ánh xạ:</strong> {html.escape(ep['mapping'])}</div>"
            f"<p class='ep-desc'>{html.escape(ep['purpose'])}</p>"
            f"<ul class='ep-rules'>{rules_html}</ul>"
            "<div class='sub-label'>Đầu vào (Path / Query / Header / Body)</div>"
            f"{input_table}"
            f"<div class='sub-label'>Đầu ra Thành công (<code>200 OK</code>)</div>"
            f"<p class='ep-out'><code>{html.escape(res_label)}</code> — {html.escape(ep['response_notes'])}</p>"
            "<div class='sub-label'>Mã lỗi HTTP &amp; Điều kiện kích hoạt</div>"
            "<table class='err-mini'><thead><tr><th style='width:11%;text-align:center;'>Mã lỗi</th><th>Điều kiện kích hoạt</th></tr></thead>"
            f"<tbody>{err_rows}</tbody></table>"
            f"{examples_html}"
            "</section>"
        )
    return "\n".join(sections)


def _render_component_schemas(spec: dict[str, Any]) -> str:
    schemas = spec.get("components", {}).get("schemas", {})
    enum_cards: list[str] = []
    obj_cards: list[str] = []

    for name in sorted(schemas.keys()):
        body = schemas[name]
        if "enum" in body:
            vals = " ".join(f"<code class='enum-val'>{html.escape(str(v))}</code>" for v in body["enum"])
            enum_cards.append(
                "<div class='schema-card enum-card'>"
                f"<div class='schema-head'><code>{html.escape(name)}</code> <span class='tag-pill'>ENUM</span></div>"
                f"<div class='schema-body'>{vals}</div></div>"
            )
            continue
        props = body.get("properties", {})
        required = set(body.get("required", []))
        if not props:
            continue
        prop_rows: list[str] = []
        for field_name, field_schema in props.items():
            req_mark = "Có" if field_name in required else "Không"
            prop_rows.append(
                "<tr>"
                f"<td><code>{html.escape(field_name)}</code></td>"
                f"<td><code>{html.escape(_schema_label(field_schema))}</code></td>"
                f"<td class='center'>{req_mark}</td>"
                f"<td><small>{html.escape(_extract_constraints(field_schema))}</small></td>"
                f"<td><small><code>{html.escape(_format_default(field_schema))}</code></small></td>"
                "</tr>"
            )
        obj_cards.append(
            "<div class='schema-card'>"
            f"<div class='schema-head'><code>{html.escape(name)}</code> <span class='count-pill'>{len(props)} trường</span></div>"
            "<table class='mini'><thead><tr>"
            "<th style='width:28%;'>Trường</th>"
            "<th style='width:25%;'>Kiểu</th>"
            "<th style='width:9%;text-align:center;'>BB</th>"
            "<th style='width:21%;'>Ràng buộc</th>"
            "<th style='width:17%;'>Mặc định</th>"
            "</tr></thead>"
            f"<tbody>{''.join(prop_rows)}</tbody></table></div>"
        )

    return (
        "<div class='enum-grid'>" + "\n".join(enum_cards) + "</div>"
        + "\n".join(obj_cards)
    )


def build_html(spec: dict[str, Any], endpoint_count: int, commit_hash: str) -> str:
    info = spec.get("info", {})
    app_ver = str(info.get("version", ""))
    health_obj = health()
    schema_count = len(spec.get("components", {}).get("schemas", {}))
    corpus_meta = load_legal_corpus_meta()
    corpus_ver = str(corpus_meta.get("corpus_version", "2026.12.20-v2-audited"))
    cfg = LLMGatewayConfig()
    today = datetime.now().strftime("%d/%m/%Y")

    master_rows, _ = _render_master_endpoint_table(spec)
    detail_sections = _render_endpoint_details(spec)
    schema_appendix = _render_component_schemas(spec)

    sample_422_pydantic = json.dumps(
        {
            "detail": [
                {
                    "type": "less_than_equal",
                    "loc": ["body", "ar_delay_weeks"],
                    "msg": "Input should be less than or equal to 12",
                    "input": 20,
                }
            ]
        },
        ensure_ascii=False,
        indent=2,
    )
    sample_409_sla = json.dumps(
        {
            "detail": "Pre-Decision Blocking Lock (AC-08-03 SLA): ngày duyệt + thời gian giải ngân (2 ngày) vượt quá hạn chi còn lại."
        },
        ensure_ascii=False,
        indent=2,
    )

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Formal API Specification (Deliverable #7)</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 14mm 11mm 15mm 11mm;
      @top-right {{
        content: "Team VINfinity · Hack4Biz S1 × VPBank";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        color: #64748B;
      }}
      @bottom-left {{
        content: "Advisory Only · Synthetic Data · Not a Credit Decision";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 600;
        color: #64748B;
      }}
      @bottom-right {{
        content: "Deliverable #7 · API Specification · Trang " counter(page) " / " counter(pages);
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 600;
        color: #0B4F3A;
      }}
    }}
    @page :first {{
      margin-top: 0;
      @top-right {{ content: none; }}
    }}
    :root {{
      --forest: #063729;
      --slate: #0B4F3A;
      --emerald: #009B4D;
      --mint-100: #E3F5EC;
      --mint-50: #F2FAF6;
      --crimson: #C8102E;
      --crimson-bg: #FEF2F4;
      --gold: #C99A2E;
      --gold-bg: #FDF8EC;
      --ink: #0F172A;
      --muted: #64748B;
      --border: #DCE5E0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
      color: var(--ink);
      margin: 0;
      font-size: 8pt;
      line-height: 1.42;
      background: #FFFFFF;
    }}
    .brand-bar {{
      display: flex;
      width: calc(100% + 22mm);
      margin-left: -11mm;
      height: 5.5px;
    }}
    .brand-bar .em {{ width: 96%; background: var(--emerald); }}
    .brand-bar .cr {{ width: 4%; background: var(--crimson); }}
    .hero {{
      background: linear-gradient(135deg, var(--forest) 0%, var(--slate) 100%);
      color: #FFFFFF;
      padding: 13px 18px 12px;
      border-radius: 10px;
      border-bottom: 3.5px solid var(--gold);
      margin: 8px 0 9px;
    }}
    .hero-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 7.2pt;
      letter-spacing: 0.45px;
      color: #F5D98E;
      font-weight: 700;
    }}
    .badge {{
      background: rgba(201,154,46,0.22);
      border: 1px solid var(--gold);
      color: #FFF4D2;
      padding: 2.5px 9px;
      border-radius: 99px;
      font-size: 6.7pt;
      font-weight: 700;
    }}
    h1 {{
      margin: 7px 0 4px;
      font-size: 18pt;
      letter-spacing: -0.3px;
      line-height: 1.2;
    }}
    h1 span {{ color: #6EE7B7; }}
    .sub {{
      margin: 0 0 10px;
      color: #DCECE4;
      font-size: 8.4pt;
    }}
    .kpi-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      border-top: 1px solid rgba(255,255,255,0.18);
      padding-top: 9px;
    }}
    .kpi {{
      background: rgba(255,255,255,0.08);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 6px;
      padding: 5.5px 8px;
    }}
    .kpi .k-lbl {{ font-size: 6.4pt; color: #BFD8CC; text-transform: uppercase; letter-spacing: 0.35px; }}
    .kpi .k-val {{ font-size: 10pt; font-weight: 800; color: #FFFFFF; margin-top: 1px; font-family: "JetBrains Mono", "Consolas", monospace; }}
    h2 {{
      font-size: 10.2pt;
      color: var(--forest);
      border-left: 4px solid var(--emerald);
      padding: 1.5px 0 1.5px 8px;
      margin: 10px 0 5px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    h3 {{
      font-size: 8.3pt;
      color: var(--slate);
      margin: 7px 0 3px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    p {{ margin: 2px 0 4px; }}
    ul {{ margin: 2px 0 4px; padding-left: 15px; }}
    li {{ margin-bottom: 1.5px; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 3px 0 6px;
      font-size: 6.9pt;
    }}
    tr {{ break-inside: avoid; page-break-inside: avoid; }}
    th {{
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 3.2px 4.8px;
      border: 1px solid var(--forest);
      font-weight: 700;
    }}
    td {{
      border: 1px solid var(--border);
      padding: 2.8px 4.8px;
      vertical-align: top;
      word-break: break-word;
    }}
    td.nowrap-code {{ word-break: normal; overflow-wrap: break-word; white-space: nowrap; }}
    td.nowrap-code code {{ white-space: nowrap; }}
    tr:nth-child(even) td {{ background: #F8FCFA; }}
    td.center {{ text-align: center; }}
    td.mono {{ font-family: "JetBrains Mono", "Consolas", monospace; }}
    code {{
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 6.7pt;
      background: var(--mint-50);
      padding: 0.5px 2.8px;
      border-radius: 3px;
      color: #063729;
      border: 0.5px solid #DCE5E0;
    }}
    .grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin: 5px 0 9px;
    }}
    .card {{
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-top: 3px solid var(--forest);
      border-radius: 7px;
      padding: 7px 9px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .card.layer-b {{ border-top-color: var(--gold); background: var(--gold-bg); }}
    .card.layer-c {{ border-top-color: var(--crimson); background: var(--crimson-bg); }}
    .card h4 {{ margin: 0 0 3px; font-size: 7.9pt; color: var(--forest); }}
    .card p {{ margin: 0; font-size: 7pt; color: #334155; }}
    .callout {{
      background: var(--gold-bg);
      border: 1px solid #E5CC8F;
      border-left: 3.5px solid var(--gold);
      border-radius: 6px;
      padding: 6.5px 9px;
      font-size: 7.3pt;
      margin: 6px 0 8px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .callout.danger {{
      background: var(--crimson-bg);
      border-color: #E7B8BF;
      border-left-color: var(--crimson);
    }}
    .method {{
      display: inline-block;
      padding: 1.5px 5.5px;
      border-radius: 4px;
      font-weight: 800;
      font-size: 6.4pt;
      letter-spacing: 0.25px;
      color: #FFFFFF;
      font-family: "JetBrains Mono", "Consolas", monospace;
    }}
    .m-get {{ background: var(--emerald); }}
    .m-post {{ background: #1D5FA7; }}
    .err-pill {{
      display: inline-block;
      padding: 0.8px 4px;
      border-radius: 3px;
      font-size: 6.2pt;
      font-weight: 700;
      font-family: "JetBrains Mono", "Consolas", monospace;
      margin: 0.5px 1px;
    }}
    .e-403 {{ background: #FEE2E2; color: #991B1B; }}
    .e-404 {{ background: #E2E8F0; color: #334155; }}
    .e-409 {{ background: #FEF3C7; color: #92400E; }}
    .e-422 {{ background: #EDE9FE; color: #5B21B6; }}
    .e-429 {{ background: #FFEDD5; color: #9A3412; }}
    .loc-pill {{
      display: inline-block;
      padding: 1px 4px;
      border-radius: 3px;
      font-size: 6pt;
      font-weight: 700;
      font-family: "JetBrains Mono", "Consolas", monospace;
    }}
    .loc-path {{ background: #E3F5EC; color: #063729; }}
    .loc-query {{ background: #EFF6FF; color: #1E40AF; }}
    .loc-header {{ background: #FDF8EC; color: #92400E; }}
    .loc-body {{ background: #F3F0FF; color: #4C1D95; }}
    .ep-section {{
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 6px 8.5px 6px;
      margin-bottom: 7.5px;
      background: #FFFFFF;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .ep-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--forest);
      border-radius: 5px;
      padding: 3px 7px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    .ep-head-left {{ display: flex; align-items: center; gap: 6px; }}
    .ep-num {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-weight: 800;
      font-size: 7.5pt;
      color: var(--emerald);
    }}
    .ep-path {{
      font-size: 7.5pt;
      font-weight: 700;
      background: transparent;
      border: none;
      padding: 0;
      color: var(--forest);
    }}
    .ep-tag {{
      background: var(--forest);
      color: #FFFFFF;
      font-size: 5.8pt;
      font-weight: 700;
      padding: 1px 6.5px;
      border-radius: 99px;
      text-transform: uppercase;
      letter-spacing: 0.3px;
    }}
    .ep-title {{
      font-size: 8.1pt;
      font-weight: 800;
      color: var(--ink);
      margin: 3.5px 0 0.5px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    .ep-map {{
      font-size: 6.3pt;
      color: var(--muted);
      margin-bottom: 2.5px;
    }}
    .ep-desc {{ font-size: 6.7pt; margin: 1.5px 0 2.5px; line-height: 1.32; }}
    .ep-rules {{ font-size: 6.5pt; margin: 1.5px 0 3px; color: #334155; line-height: 1.3; }}
    .ep-out {{ font-size: 6.5pt; margin: 1px 0 3px; }}
    .sub-label {{
      font-size: 6.4pt;
      font-weight: 700;
      color: var(--slate);
      margin: 3px 0 1.5px;
      text-transform: uppercase;
      letter-spacing: 0.25px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    table.spec-tbl {{ font-size: 6.1pt; margin: 1.5px 0 3px; }}
    table.spec-tbl th {{ background: var(--slate); border-color: var(--slate); padding: 2px 3.8px; }}
    table.spec-tbl td {{ padding: 1.7px 3.8px; }}
    table.spec-tbl code {{ font-size: 5.85pt; padding: 0.3px 2px; }}
    table.err-mini {{ font-size: 6.1pt; margin: 1.5px 0 3px; }}
    table.err-mini th {{ background: #475569; border-color: #475569; padding: 1.8px 3.8px; }}
    table.err-mini td {{ padding: 1.6px 3.8px; }}
    .muted-note {{ font-size: 6.5pt; color: var(--muted); margin: 1.5px 0 3.5px; }}
    .json-pair {{
      display: grid;
      grid-template-columns: 44% 56%;
      gap: 5px;
      margin-top: 2.5px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .json-single {{
      margin-top: 2.5px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .json-label {{
      font-size: 5.9pt;
      font-weight: 700;
      color: var(--forest);
      background: var(--mint-100);
      border: 1px solid var(--border);
      border-bottom: none;
      border-radius: 4px 4px 0 0;
      padding: 1.8px 5px;
    }}
    pre.json-pre {{
      margin: 0;
      background: #0F172A;
      color: #E2E8F0;
      border: 1px solid #1E293B;
      border-radius: 0 0 4px 4px;
      padding: 4px 6px;
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 5.45pt;
      line-height: 1.24;
      white-space: pre-wrap;
      word-break: break-word;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .enum-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 5px;
      margin-bottom: 8px;
    }}
    .schema-card {{
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
      margin-bottom: 7px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .schema-head {{
      background: var(--mint-100);
      padding: 3.5px 7px;
      border-bottom: 1px solid var(--border);
      font-weight: 700;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .schema-head code {{
      background: transparent;
      border: none;
      font-size: 7.5pt;
      font-weight: 800;
      color: var(--forest);
    }}
    .schema-body {{ padding: 5px 7px; line-height: 1.65; }}
    .enum-val {{ margin-right: 4px; }}
    .tag-pill {{
      background: var(--gold);
      color: #2B1F03;
      border-radius: 99px;
      font-size: 5.9pt;
      font-weight: 800;
      padding: 1px 6px;
    }}
    .count-pill {{
      background: #FFFFFF;
      color: var(--slate);
      border: 1px solid var(--border);
      border-radius: 99px;
      font-size: 5.9pt;
      font-weight: 700;
      padding: 1px 6px;
    }}
    table.mini {{ margin: 0; font-size: 6.45pt; }}
    table.mini th {{ background: #2D5A4B; border-color: #2D5A4B; padding: 2.5px 4.5px; }}
    table.mini td {{ padding: 2px 4.5px; }}
    table.mini code {{ font-size: 6.2pt; }}
    .formula-box {{
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--emerald);
      border-radius: 5px;
      padding: 5.5px 8px;
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.8pt;
      margin: 4px 0 7px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .page-break {{ page-break-before: always; break-before: page; }}
    .compact-tbl {{ font-size: 6.1pt; }}
    .compact-tbl th {{ padding: 3px 3.5px; }}
    .compact-tbl td {{ padding: 2.6px 3.5px; }}
    .compact-tbl code {{ font-size: 5.55pt; padding: 0.3px 2px; }}
    .compact-tbl .err-pill {{ font-size: 5.4pt; padding: 0.6px 2.8px; }}
  </style>
</head>
<body>
  <div class="brand-bar"><div class="em"></div><div class="cr"></div></div>

  <div class="hero">
    <div class="hero-top">
      <span>HACK4BIZ 2026 ROUND 2 · TOPIC 1 (VPBANK) · DELIVERABLE #7</span>
      <span class="badge">FORMAL API SPECIFICATION · OPENAPI {html.escape(str(spec.get("openapi", "3.1.0")))}</span>
    </div>
    <h1>Cash<span>Compass</span> — Đặc tả API (REST v1)</h1>
    <p class="sub">{html.escape(str(info.get("description", "")))} — Sinh trực tiếp từ FastAPI <code>app.openapi()</code>, đồng bộ với BRD v3.0, Business Flow v3.3 &amp; Sequence Diagram.</p>
    <div class="kpi-strip">
      <div class="kpi"><div class="k-lbl">App Version / Mode</div><div class="k-val">{html.escape(app_ver)}</div></div>
      <div class="kpi"><div class="k-lbl">Endpoints / Schemas</div><div class="k-val">{endpoint_count} / {schema_count}</div></div>
      <div class="kpi"><div class="k-lbl">Git Commit</div><div class="k-val">{html.escape(commit_hash)}</div></div>
      <div class="kpi"><div class="k-lbl">Ngày xuất bản</div><div class="k-val">{today}</div></div>
    </div>
  </div>

  <h2>1. Thông tin Tài liệu, Phạm vi &amp; Kiến trúc Giao tiếp</h2>
  <h3>1.1. Kiểm soát tài liệu (Document Control)</h3>
  <table>
    <tbody>
      <tr>
        <th style="width:20%;">Mã tài liệu</th><td style="width:30%;"><code>CC-API-SPEC-v1.0</code></td>
        <th style="width:20%;">Phiên bản ứng dụng</th><td style="width:30%;"><code>{html.escape(app_ver)}</code> (<code>{html.escape(health_obj.contract_mode)}</code>)</td>
      </tr>
      <tr>
        <th>Chuẩn mô tả</th><td>OpenAPI <code>{html.escape(str(spec.get("openapi", "3.1.0")))}</code> (JSON &amp; YAML đi kèm)</td>
        <th>Đội thực hiện</th><td>Team VINfinity · Topic 1 (VPBank)</td>
      </tr>
      <tr>
        <th>Prompt / Legal Corpus</th><td><code>{html.escape(PROMPT_VERSION)}</code> (<code>{html.escape(PROMPT_TEMPLATE_SHA256[:12])}…</code>) / <code>{html.escape(corpus_ver)}</code></td>
        <th>Tham chiếu nghiệp vụ</th><td>BRD v3.0 · Business Flow v3.3 · Kiến trúc <code>D-13</code></td>
      </tr>
    </tbody>
  </table>

  <h3>1.2. Môi trường Triển khai &amp; Quy ước Giao thức</h3>
  <table>
    <thead><tr><th style="width:24%;">Môi trường / Đường dẫn</th><th style="width:34%;">Base URL / Endpoint</th><th style="width:42%;">Ghi chú vận hành</th></tr></thead>
    <tbody>
      <tr><td><strong>Local Development</strong></td><td><code>http://127.0.0.1:8000</code></td><td>FastAPI chạy qua <code>uvicorn backend.main:app --reload</code>; dữ liệu SQLite hoặc fallback 4 ca demo.</td></tr>
      <tr><td><strong>Cloud Demo (Render)</strong></td><td><code>https://cashcompass-api.onrender.com</code></td><td>Render Free Tier (ngủ sau ~15 phút, khởi động nguội ~30–50s); Frontend tự chuyển offline ↔ live.</td></tr>
      <tr><td><strong>Tài liệu tương tác</strong></td><td><code>/docs</code> · <code>/openapi.json</code></td><td>Swagger UI và đặc tả máy đọc được đồng bộ tự động từ mã nguồn FastAPI.</td></tr>
    </tbody>
  </table>
  <p><strong>Quy ước chung:</strong> Content-Type <code>application/json; charset=utf-8</code> · Tiền tệ VND dạng số nguyên (làm tròn Decimal <code>ROUND_HALF_UP</code>) · Ngày nghiệp vụ chuẩn ISO <code>YYYY-MM-DD</code> (<code>reference_date</code> mặc định <code>2026-12-03</code>) · Timestamp audit chuẩn UTC ISO-8601 · CORS cho phép <code>localhost:5173/3000</code>, <code>CORS_ALLOW_ORIGINS</code> và regex <code>https://*.vercel.app</code>.</p>

  <h3>1.3. Kiến trúc 3 Lớp (A + B + C · <code>D-13</code>)</h3>
  <div class="grid-3">
    <div class="card">
      <h4>Layer A — Lõi Tài chính Tất định</h4>
      <p><code>src/core/</code>: Dòng tiền 26 tuần <code>B(k)</code>, 10 luật Phụ lục A, tối ưu ghép kênh <code>R-18</code> (SciPy MILP), Monte Carlo CFaR (P50/P90/P95), kiểm soát <code>R-19/R-19b</code> và What-If theo <code>invoice_id/bill_id</code>. <strong>0 LLM</strong> tham gia tính toán.</p>
    </div>
    <div class="card layer-b">
      <h4>Layer B — D-13 Cold-Start ML &amp; AI Flow</h4>
      <p><code>src/ml/</code>: Mùa vụ lịch sử 12 tháng, Cashflow Health Score 0–100 (không dùng CIC/BCTC), lọc bất thường quá khứ (<code>robust_mad</code>/<code>isolation_forest</code>). <code>src/agent/</code>: 8 read-only tools, Advisory/Critic, Legal RAG hiệu lực theo ngày.</p>
    </div>
    <div class="card layer-c">
      <h4>Layer C — Quản trị &amp; Tuân thủ (B1–B5)</h4>
      <p><code>backend/</code>: Consent tách rời C1/C2, Right-to-Withdraw &amp; Monotonic Re-Masking, Maker ≠ Checker (<code>403</code>), Pre-Decision Lock (<code>409</code>), PII-First Masking, <code>verify_numbers()</code> và Audit SHA-256 nối chuỗi.</p>
    </div>
  </div>

  <h2>2. Bảo mật, Phân quyền, HTTP Headers &amp; 6 Nhóm NFR</h2>
  <h3>2.1. HTTP Headers Chuẩn</h3>
  <table>
    <thead><tr><th style="width:21%;">Header</th><th style="width:10%;text-align:center;">Hướng</th><th style="width:69%;">Chức năng &amp; Quy tắc thực thi</th></tr></thead>
    <tbody>
      <tr><td><code>X-Actor-SME-ID</code></td><td class='center'>Request</td><td>Định danh mô phỏng Vòng 2 (<code>O-12</code>; production thay bằng JWT/SSO). Trên <code>GET /cases</code> lọc đúng hồ sơ; trên các endpoint <code>{{sme_id}}</code> nếu lệch hoặc toàn khoảng trắng → <strong>chặn cứng HTTP 403</strong> và ghi audit <code>IDOR_CROSS_TENANT_BLOCKED</code>.</td></tr>
      <tr><td><code>Idempotency-Key</code></td><td class='center'>Request</td><td>Hỗ trợ trên <code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code> (bộ nhớ FIFO tối đa 256 khóa). Gửi lại cùng payload trả nguyên phản hồi cũ; khác payload → <strong>HTTP 409</strong>. Cache tự hủy khi rút consent, trình vòng mới hoặc Reject/Request Changes.</td></tr>
      <tr><td><code>X-Request-ID</code></td><td class='center'>Response</td><td>Mã truy vết gắn vào mọi response <code>/api/v1/*</code> (tự sinh UUID rút gọn 12 ký tự nếu client không truyền).</td></tr>
      <tr><td><code>X-Process-Time-Ms</code></td><td class='center'>Response</td><td>Thời gian xử lý server (ms) do middleware observability đo và gắn trên cả phản hồi thành công lẫn <code>HTTP 429</code>.</td></tr>
    </tbody>
  </table>

  <h3>2.2. Ma trận Phân quyền &amp; Tường lửa Dữ liệu</h3>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Chủ thể / Trạng thái</th>
        <th style="width:16%;text-align:center;"><code>/analyze</code> &amp; <code>/report</code></th>
        <th style="width:14%;text-align:center;"><code>/what-if</code> &amp; <code>/call-note</code></th>
        <th style="width:18%;text-align:center;"><code>break_even_rate_pct</code> (9.77%)</th>
        <th style="width:30%;">Giới hạn &amp; Ghi chú bảo vệ</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong><code>role=rm</code> / <code>credit_checker</code></strong></td><td class='center'>Đầy đủ</td><td class='center'>Cho phép</td><td class='center'>Hiển thị (nội bộ)</td><td>Toàn quyền rà soát, so sánh Benchmark VPBank; bắt buộc tuân thủ 4 mắt <code>Maker ≠ Checker</code>.</td></tr>
      <tr><td><strong><code>role=sme</code> (Trước duyệt)</strong></td><td class='center'><code>decision=null</code> / <strong>403</strong></td><td class='center'><strong>403 Forbidden</strong></td><td class='center'>Ẩn hoàn toàn</td><td>Xóa trường tín dụng nội bộ (<code>nhom_no_cic</code>, <code>loai_tsbd</code>…); chặn credit tools trong <code>/chat</code>.</td></tr>
      <tr><td><strong><code>role=sme</code> (Sau duyệt)</strong></td><td class='center'>Đầy đủ (đã lọc)</td><td class='center'>Cho phép</td><td class='center'><code>null</code> (đã xóa)</td><td><code>mask_sme_decision()</code> xóa <code>9.77%</code> và câu chứa <em>"lãi suất hòa vốn"</em> trong <code>notes</code>.</td></tr>
      <tr><td><strong><code>role=sme</code> + <code>self_service_consent</code></strong></td><td class='center'>Theo trạng thái duyệt</td><td class='center'>Theo trạng thái duyệt</td><td class='center'>Ẩn hoàn toàn</td><td>Chỉ mở ngữ cảnh giải thích trên <code>POST /chat</code>, stateless (không ghi đè governance/audit).</td></tr>
    </tbody>
  </table>

  <h3>2.3. 6 Nhóm Yêu cầu Phi chức năng (NFR — Có ngưỡng đo)</h3>
  <table style="break-inside:avoid;page-break-inside:avoid;">
    <thead><tr><th style="width:19%;">Nhóm NFR</th><th style="width:27%;">Ngưỡng / Mục tiêu Vòng 2</th><th style="width:54%;">Cơ chế thực thi trong Mã nguồn</th></tr></thead>
    <tbody>
      <tr><td><strong>1. Bảo mật</strong></td><td>0 PII thô ra LLM · 0 IDOR leak</td><td>PII-First Masking, <code>store=False</code> trên Gemini, <code>X-Actor-SME-ID</code> (403), quét Multi-Turn Injection, VPBank Red Line #3/#4, kiểm tra RAROC &amp; pre-approval firewall.</td></tr>
      <tr><td><strong>2. Độ tin cậy</strong></td><td>0 xử lý trùng · Fail-closed</td><td><code>Idempotency-Key</code> chống bấm đúp, fallback 3 tầng (Gemini → OpenAI → Deterministic Safety Net), fallback 4 ca demo khi thiếu SQLite.</td></tr>
      <tr><td><strong>3. Giới hạn / Quota</strong></td><td><code>120</code> req/phút/IP (<code>RATE_LIMIT_PER_MIN</code>)</td><td>Sliding-window 60s trong middleware → vượt ngưỡng trả <strong>HTTP 429</strong> kèm header đo latency.</td></tr>
      <tr><td><strong>4. Hiệu năng</strong></td><td>Core &lt; 2s · ML &lt; 50ms · AI &lt; 3s</td><td>Tính toán tất định in-memory + timeout LLM <code>{cfg.timeout_seconds}s</code> (retry <code>{cfg.max_retries}</code>) trước khi chuyển Safety Net.</td></tr>
      <tr><td><strong>5. Quan sát</strong></td><td>100% response có mã truy vết</td><td>Mọi endpoint <code>/api/v1/*</code> trả <code>X-Request-ID</code> và <code>X-Process-Time-Ms</code>.</td></tr>
      <tr><td><strong>6. Toàn vẹn Audit</strong></td><td><code>chain_valid = true</code> (100%)</td><td>Nhật ký SHA-256 hash-chained; che PII trước khi băm; ghi nhận cả câu trả lời hợp lệ lẫn câu bị từ chối / thiếu dữ liệu SoR.</td></tr>
    </tbody>
  </table>

  <div class="callout">
    <strong>Phạm vi HITL theo rủi ro (BRD v3.0 / Business Flow v3.3):</strong> Mô hình đích tách luồng <strong>Standard</strong> (VPBank, CIC-1, 0 quá hạn, ≤ 5 tỷ, dư SLA &gt; 3 ngày, đúng r0 → RM phát hành kèm hậu kiểm QA) và <strong>Enhanced</strong> (Thị trường, CIC ≥ 2, &gt; 5 tỷ, R-19/R-19b, khẩn/cờ cảnh báo → bắt buộc Checker 4 mắt). Sandbox hiện tại áp dụng mặc định cổng <strong>4 mắt (Maker ≠ Checker)</strong> cho mọi hồ sơ; tuyệt đối không tự duyệt vay hay giải ngân (Luật TCTD 32/2024 Điều 102(4)).
  </div>

  <h2>3. Máy Trạng thái Quản trị &amp; Nhật ký Truy vết SHA-256</h2>
  <h3>3.1. Chuyển đổi Trạng thái <code>ReviewStatusEnum</code></h3>
  <table>
    <thead>
      <tr>
        <th style="width:17%;">Trạng thái đích</th>
        <th style="width:20%;">Endpoint kích hoạt</th>
        <th style="width:27%;">Điều kiện tiên quyết</th>
        <th style="width:11%;text-align:center;"><code>advice_visible</code></th>
        <th style="width:25%;">Tác động khóa &amp; Monotonic Re-Masking</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>DRAFT</code></td><td>Khởi tạo / <code>/consent</code></td><td>Mặc định của 4 ca demo</td><td class='center'><code>false</code></td><td><code>revision=1</code>, <code>authority_generation=1</code>; SME chỉ thấy dòng tiền.</td></tr>
      <tr><td><code>PENDING_REVIEW</code></td><td><code>POST /review/submit</code></td><td>Đủ <code>customer_data</code> + <code>cic_app_c1</code>; R-19b verified; narrative hợp lệ</td><td class='center'><code>false</code></td><td>Đóng băng <code>frozen_fingerprint_sha256</code>; trình lại vòng mới → tăng <code>revision</code> &amp; <code>generation</code>, xóa cache idempotency.</td></tr>
      <tr><td><code>APPROVED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code>; khớp FP/gen; SLA <code>AC-08-03</code>; R-19b; không backdate</td><td class='center'><code>true</code></td><td>Mở báo cáo SME (vẫn ẩn RAROC <code>9.77%</code>). Có hiệu lực tới khi rút consent hoặc trình lại.</td></tr>
      <tr><td><code>REJECTED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code> + lý do bắt buộc (<code>AC-08-01b</code>)</td><td class='center'><code>false</code></td><td>Khóa hiển thị, xóa cache idempotency, ghi nhận <code>prior_maker_ids</code>.</td></tr>
      <tr><td><code>CHANGES_REQUESTED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code> + lý do bắt buộc (<code>AC-08-01b</code>)</td><td class='center'><code>false</code></td><td>Khóa hiển thị, xóa cache idempotency, chờ RM chỉnh sửa &amp; trình vòng mới.</td></tr>
      <tr><td><code>CONSENT_WITHDRAWN</code></td><td><code>POST /consent</code> (<code>false</code>)</td><td>Rút <code>customer_data</code> hoặc <code>cic_app_c1</code></td><td class='center'><code>false</code></td><td>Tăng <code>authority_generation</code>, xóa idempotency; cấp lại consent <strong>không</strong> khôi phục phê duyệt cũ.</td></tr>
    </tbody>
  </table>

  <h3>3.2. Cấu trúc Chuỗi Băm Audit SHA-256 &amp; 13 Sự kiện Ghi vết</h3>
  <div class="formula-box">
    prev_hash(1) = "0" × 64 &nbsp;|&nbsp; entry_hash(n) = SHA256(canonical_json({{seq, timestamp, actor_id, action, sme_id, payload_summary, prev_hash}}))
  </div>
  <p style="font-size:7pt;">
    <strong>Nhóm Quản trị (8):</strong>
    <code>CONSENT_GRANTED</code> · <code>CONSENT_WITHDRAWN</code> · <code>WHAT_IF_SIMULATED</code> · <code>CALL_NOTE_PARSED</code> ·
    <code>REVIEW_SUBMITTED</code> · <code>REVIEW_APPROVE</code> · <code>REVIEW_REJECT</code> · <code>REVIEW_REQUEST_CHANGES</code><br/>
    <strong>Nhóm Bảo mật &amp; AI Flow (5):</strong>
    <code>AI_CHAT_ANSWERED</code> · <code>AI_CHAT_REFUSED_INJECTION</code> · <code>AI_CHAT_REFUSED_CROSS_TENANT</code> ·
    <code>AI_QUERY_UNANSWERED_LOGGED</code> · <code>IDOR_CROSS_TENANT_BLOCKED</code>
  </p>

  <div class="page-break"></div>
  <h2>4. Danh mục Tổng hợp {endpoint_count} Endpoints (Master Endpoint Index)</h2>
  <table class="compact-tbl">
    <thead>
      <tr>
        <th style="width:4%;text-align:center;">Mục</th>
        <th style="width:6%;text-align:center;">Verb</th>
        <th style="width:27%;">Path</th>
        <th style="width:8%;">Tag</th>
        <th style="width:18%;">Mô tả ngắn</th>
        <th style="width:12%;">Request</th>
        <th style="width:12%;">Response 200</th>
        <th style="width:13%;">Mã lỗi</th>
      </tr>
    </thead>
    <tbody>
      {master_rows}
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>5. Đặc tả Chi tiết Từng Endpoint (5.1 – 5.{endpoint_count})</h2>
  <p class="muted-note">Toàn bộ bảng đầu vào, ràng buộc validation và kiểu trả về được trích tự động từ <code>app.openapi()</code>; các ví dụ JSON phản ánh trực tiếp dữ liệu chạy thật trên 4 ca chuẩn BTC (<code>SME0009</code>, <code>SME1091</code>, <code>SME0007</code>, <code>SME1338</code>).</p>
  {detail_sections}

  <h2>6. Quy chuẩn Mã Lỗi HTTP &amp; Cấu trúc Phản hồi Lỗi</h2>
  <div class="json-pair">
    <div class="json-col">
      <div class="json-label">Mẫu lỗi nghiệp vụ / bảo mật (403 · 404 · 409 · 422 · 429)</div>
      <pre class="json-pre">{html.escape(sample_409_sla)}</pre>
    </div>
    <div class="json-col">
      <div class="json-label">Mẫu lỗi kiểm tra schema Pydantic (HTTPValidationError · 422)</div>
      <pre class="json-pre">{html.escape(sample_422_pydantic)}</pre>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:8%;text-align:center;">Mã</th>
        <th style="width:24%;">Nhóm Endpoints</th>
        <th style="width:44%;">Nguyên nhân &amp; Quy tắc kích hoạt chính xác</th>
        <th style="width:24%;">Khuyến nghị xử lý phía Client</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class='center'><span class='err-pill e-403'>403</span></td>
        <td><code>/analyze</code>, <code>/report</code>, <code>/what-if</code>, <code>/call-note</code>, <code>/chat</code>, <code>/audit</code>, <code>/consent</code>, <code>/review/decide</code></td>
        <td>IDOR (<code>X-Actor-SME-ID != sme_id</code> hoặc rỗng); <code>Maker = Checker</code> (chuẩn hóa NFKC/zero-width/casefold trên cả <code>prior_maker_ids</code>); hoặc <code>role=sme</code> truy cập <code>/report</code>, <code>/what-if</code>, <code>/call-note</code> khi <code>advice_visible=false</code>.</td>
        <td>Không retry tự động. Hiển thị thông báo khóa quyền / yêu cầu Checker độc lập hoặc chờ duyệt.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-404'>404</span></td>
        <td>Mọi endpoint có <code>{{sme_id}}</code> hoặc <code>scenario_id</code></td>
        <td>Không tồn tại <code>sme_id</code> trong SQLite / bộ 4 ca demo fallback, hoặc <code>scenario_id</code> không tồn tại trong bộ nhớ phiên.</td>
        <td>Kiểm tra lại mã hồ sơ / tạo lại kịch bản qua <code>POST /what-if</code>.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-409'>409</span></td>
        <td><code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code></td>
        <td>Xung đột <code>Idempotency-Key</code>; thiếu consent <code>customer_data + cic_app_c1</code>; chưa xác nhận <code>r19b_a01_verified=true</code> (cờ R-19b); sai trạng thái ≠ <code>PENDING_REVIEW</code>; backdate <code>review_date &lt; reference_date</code>; thiếu lý do Reject/Request Changes (<strong>AC-08-01b</strong>); lệch fingerprint/generation; vi phạm SLA cứng <strong>AC-08-03</strong>.</td>
        <td>Tải lại <code>GET /analyze</code> để lấy fingerprint/trạng thái mới; hiển thị rõ điều kiện khóa SLA/R-19b cho RM/Checker.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-422'>422</span></td>
        <td>Endpoints có query/body; <code>/what-if</code>; <code>/review/submit</code></td>
        <td>Lỗi Pydantic (biên số, độ dài chuỗi, enum); <code>maker_id/checker_id</code> rỗng hoặc chỉ chứa ký tự vô hình; <code>invoice_id/bill_id</code> sai (<code>selector_error</code>); narrative chứa ngôn ngữ khẳng định duyệt vay hoặc số liệu lệch Engine (<strong>AC-08-04a</strong> / <code>verify_numbers()</code>).</td>
        <td>Hiển thị chi tiết <code>detail</code> để người dùng sửa lại tham số hoặc văn bản trình duyệt.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-429'>429</span></td>
        <td>Mọi endpoint <code>/api/v1/*</code></td>
        <td>Vượt giới hạn sliding-window 60 giây theo IP (<code>RATE_LIMIT_PER_MIN</code>, mặc định <code>120</code>).</td>
        <td>Áp dụng backoff/chờ 60s trước khi thử lại; giữ nguyên <code>X-Request-ID</code> khi báo lỗi.</td>
      </tr>
    </tbody>
  </table>

  <h2>7. Giao diện Hệ thống Ngoài &amp; Mô phỏng (Case §6.1 &amp; Deliverable #6)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:21%;">Hệ thống / Thành phần</th>
        <th style="width:14%;text-align:center;">Trạng thái MVP</th>
        <th style="width:24%;">Module / Nguồn dữ liệu</th>
        <th style="width:41%;">Hành vi, Ràng buộc &amp; Lộ trình Production</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Core Banking / SoR Dữ liệu</strong></td>
        <td class='center'>Giả lập (Local)</td>
        <td><code>working_capital.sqlite</code> + <code>src/core/fallback_fixtures.py</code></td>
        <td>1.350 hồ sơ tổng hợp BTC (26 tuần dòng tiền, AR/AP, sao kê). Thiếu file SQLite tự phục vụ 4 ca demo chuẩn mà không sập API. Production: tích hợp T24/Way4 VPBank.</td>
      </tr>
      <tr>
        <td><strong>CIC (Cổng C1 &amp; C2)</strong></td>
        <td class='center'>Giả lập theo Gate</td>
        <td>Dữ liệu CIC trong SQLite + <code>ConsentState</code></td>
        <td><code>cic_app_c1</code> bắt buộc trước khi trình duyệt phân tích; <code>cic_legal_c2</code> mô phỏng ủy quyền pháp lý cho Stage 6 thẩm định giải ngân (hoãn kết nối CIC thật tới pilot).</td>
      </tr>
      <tr>
        <td><strong>LLM Gateway (3 tầng)</strong></td>
        <td class='center'>Live + Fallback</td>
        <td><code>src/agent/llm_gateway.py</code></td>
        <td>Primary: <code>{html.escape(cfg.gemini_model)}</code> (<code>store=False</code>); Fallback: <code>{html.escape(cfg.openai_model)}</code>; Safety Net: <code>deterministic_fallback</code> (hoặc <code>CASHCOMPASS_LLM_MODE=deterministic</code>). Mọi prompt qua PII-First Masking; Production cần DPIA/TIA theo Luật PDPL 91/2025 Điều 20–21 (Cục A05).</td>
      </tr>
      <tr>
        <td><strong>Versioned Legal RAG</strong></td>
        <td class='center'>Local Corpus</td>
        <td><code>knowledge/legal_corpus.json</code> (<code>{html.escape(corpus_ver)}</code>)</td>
        <td>Lọc hiệu lực theo <code>effective_from / effective_to</code> (gồm NĐ 254/2026 thay NĐ 70/2025 từ <code>01/07/2026</code>); không fine-tune LLM học luật; chỉ miễn trừ exact <code>doc_id</code> trong <code>verify_numbers()</code>.</td>
      </tr>
      <tr>
        <td><strong>Local Cold-Start ML</strong></td>
        <td class='center'>Live (Cold-Start)</td>
        <td><code>src/ml/</code> (<code>D-13</code>, §9.3C)</td>
        <td>Không ghi đè <code>B(k)</code> hay luật Phụ lục A (bất biến P0). 0 nhãn vỡ nợ thật → không tuyên bố PD/AUC/SHAP giả. Adaptive ML khóa sau Data Sufficiency &amp; Champion–Challenger Gate.</td>
      </tr>
    </tbody>
  </table>

  <div class="callout danger">
    <strong>Tuyên bố Trách nhiệm &amp; Giới hạn (Case §6.4 · O-12):</strong> Toàn bộ số liệu trong đặc tả này được lấy từ <strong>dữ liệu tổng hợp (synthetic dataset)</strong> của Hack4Biz 2026. Header <code>X-Actor-SME-ID</code> và <code>reference_date</code> cố định là cơ chế mô phỏng cho Vòng 2 (production bắt buộc dùng JWT/SSO và business clock từ server). API chỉ hỗ trợ phân tích &amp; ghi nhận phê duyệt phát hành tư vấn — <strong>không bao giờ</strong> tự duyệt vay, cam kết lãi suất, ký hợp đồng hay giải ngân.
  </div>

  <div class="page-break"></div>
  <h2>8. Phụ lục Từ điển Dữ liệu — OpenAPI Component Schemas ({schema_count} mô hình)</h2>
  <p class="muted-note">Sinh tự động 100% từ <code>components.schemas</code> của <code>backend.main.app.openapi()</code> (sắp xếp theo alphabet). Cột <strong>BB</strong> = Bắt buộc (Required).</p>
  {schema_appendix}
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    spec = enrich_openapi_spec(app.openapi())
    OUT_JSON.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_YAML.write_text(
        yaml.safe_dump(spec, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    _, endpoint_count = _render_master_endpoint_table(spec)
    schema_count = len(spec.get("components", {}).get("schemas", {}))
    commit_hash = _git_short_hash()
    TMP_HTML.write_text(build_html(spec, endpoint_count, commit_hash), encoding="utf-8")

    browser = _find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(
            f"Xuất PDF thất bại (code={res.returncode}): {res.stderr or res.stdout}"
        )

    print(f"ENDPOINTS: {endpoint_count} | SCHEMAS: {schema_count}")
    print(f"COMMIT: {commit_hash} | PROMPT: {PROMPT_VERSION} | CORPUS: {load_legal_corpus_meta().get('corpus_version')}")
    print(f"OK: {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")
    print(f"OK: {OUT_YAML} ({OUT_YAML.stat().st_size} bytes)")
    print(f"OK: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
