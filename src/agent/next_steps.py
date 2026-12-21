"""Deterministic Next-Step Playbook builder for CashCompass (Decision-Robust Advisory).

Design invariants:
- Purely deterministic mapping derived from existing engine outputs (DecisionPackage,
  GapMetrics, GovernanceState). Zero LLM calls, zero core formula modifications, zero
  mutation of `input_fingerprint_sha256` or `ContractStore`.
- Zero arbitrary numeric literals inside Vietnamese prose strings so output safely
  passes `verify_numbers()` without widening the allowlist.
- Strict pre-approval SME isolation (`pre_approval_sme=True`): exposes ONLY safe
  status-specific guidance with zero product codes, recommendation types, buffered
  credit need, or SLA dates.
- Strict post-approval SME firewall: applies `mask_sme_decision()` and never mentions
  internal RAROC / break-even pricing terms.
- Zero approval/disbursement guarantees, zero rule-bypass coaching, zero cross-tenant
  comparisons, and zero fraud accusations (VPBank 4 Red Lines & SoR Honesty).
"""

from __future__ import annotations

from typing import Any

from backend.schemas import (
    DecisionPackage,
    GapMetrics,
    GovernanceState,
    RecommendationTypeEnum,
    ReviewStatusEnum,
    RoleEnum,
)
from backend.state import mask_sme_decision

_GUARDRAIL_NOTE_VI = (
    "Đây là gợi ý bước tiếp theo hỗ trợ ra quyết định từ dữ liệu đã xác minh trên hệ thống, "
    "không phải cam kết phê duyệt tín dụng hay lãi suất; mọi giả định What-If cần RM xác minh trước khi trình."
)

_PRE_APPROVAL_GUARDRAIL_VI = (
    "Hệ thống chỉ hiển thị trạng thái hồ sơ và thông tin dòng tiền đã xác minh; "
    "khuyến nghị sản phẩm tín dụng chi tiết chỉ hiển thị sau khi Credit Checker phê duyệt."
)


def summarize_rejection_reasons(decision: DecisionPackage | None, limit: int = 5) -> list[str]:
    """Return deduplicated concise unmet-eligibility reasons from rejected products."""
    if decision is None:
        return []
    seen: set[str] = set()
    summary: list[str] = []
    for prod in decision.rejected_products:
        for reason in prod.rejection_reasons:
            cleaned = str(reason).strip()
            if not cleaned or cleaned in seen:
                continue
            seen.add(cleaned)
            summary.append(cleaned)
            if len(summary) >= limit:
                return summary
    return summary


def _build_pre_approval_status_summary(sme_id: str, status: ReviewStatusEnum) -> str:
    if status == ReviewStatusEnum.REJECTED:
        return f"Hồ sơ {sme_id} hiện chưa được phê duyệt phương án tín dụng ({status.value})."
    if status == ReviewStatusEnum.CHANGES_REQUESTED:
        return (
            f"Hồ sơ {sme_id} đang được yêu cầu bổ sung hoặc điều chỉnh thông tin thẩm định ({status.value})."
        )
    if status == ReviewStatusEnum.CONSENT_WITHDRAWN:
        return (
            f"Hồ sơ {sme_id} đã tạm ẩn tư vấn do khách hàng rút quyền xử lý dữ liệu ({status.value})."
        )
    return f"Hồ sơ {sme_id} đang chờ thẩm định ({status.value})."


def _build_pre_approval_playbook(
    *,
    sme_id: str,
    gov: GovernanceState,
) -> dict[str, Any]:
    status = gov.review_status
    summary_vi = _build_pre_approval_status_summary(sme_id, status)

    if status == ReviewStatusEnum.REJECTED:
        priority_actions = [
            "Liên hệ cán bộ phụ trách để trao đổi lý do hồ sơ chưa được duyệt và cập nhật kế hoạch dòng tiền nội bộ.",
            "Rà soát lại nguồn thu chi, công nợ phải thu và khả năng tự cân đối trong kỳ tới.",
        ]
        fallback_options = [
            "Ưu tiên các biện pháp phi tín dụng như theo dõi thu hồi công nợ hoặc thương lượng lịch thanh toán nhà cung cấp.",
        ]
        recheck_triggers = [
            "Đề nghị đánh giá lại khi hồ sơ bổ sung được dữ liệu mới và hoàn tất quy trình thẩm định lại.",
        ]
    elif status == ReviewStatusEnum.CHANGES_REQUESTED:
        priority_actions = [
            "Phối hợp với cán bộ phụ trách để bổ sung hoặc làm rõ các thông tin và chứng từ theo yêu cầu thẩm định.",
            "Kiểm tra lại tính đầy đủ của dữ liệu dòng tiền và giao dịch đã cung cấp trên hệ thống.",
        ]
        fallback_options = [
            "Chủ động duy trì đệm tiền mặt an toàn trong thời gian chờ hoàn tất bổ sung hồ sơ.",
        ]
        recheck_triggers = [
            "Hệ thống sẽ cập nhật lại luồng đánh giá sau khi thông tin bổ sung được xác minh và trình lại.",
        ]
    elif status == ReviewStatusEnum.CONSENT_WITHDRAWN:
        priority_actions = [
            "Quyền xử lý dữ liệu đã được rút nên phần tư vấn chi tiết đang tạm khóa để bảo vệ quyền riêng tư.",
            "Chỉ cấp lại quyền khi doanh nghiệp sẵn sàng tiếp tục quy trình đánh giá mới.",
        ]
        fallback_options = [
            "Doanh nghiệp vẫn có thể tự quản trị thu chi nội bộ ngoài hệ thống trong thời gian tạm khóa.",
        ]
        recheck_triggers = [
            "Lưu ý việc cấp lại quyền không tự động khôi phục kết quả phê duyệt trước đó mà cần thẩm định lại.",
        ]
    else:
        priority_actions = [
            "Chờ cán bộ tín dụng hoàn tất thẩm định và phê duyệt theo đúng quy trình kiểm soát nội bộ.",
            "Chủ động rà soát trước các chứng từ và thông tin giao dịch còn thiếu để sẵn sàng bổ sung khi cần.",
        ]
        fallback_options = [
            "Duy trì theo dõi đệm tiền mặt và lịch thu chi dự kiến trong lúc chờ kết quả.",
        ]
        recheck_triggers = [
            "Nội dung tư vấn chi tiết chỉ được mở sau khi có quyết định phê duyệt hợp lệ.",
        ]

    return {
        "capability": "decision_robust_next_steps",
        "review_status": status.value,
        "outcome": None,
        "status_summary_vi": summary_vi,
        "option_labels_vi": [],
        "priority_actions_vi": priority_actions,
        "fallback_options_vi": fallback_options,
        "recheck_triggers_vi": recheck_triggers,
        "guardrail_note_vi": _PRE_APPROVAL_GUARDRAIL_VI,
    }


def _build_option_labels(
    dec: DecisionPackage,
    *,
    is_sme: bool,
) -> list[dict[str, str]]:
    labels: list[dict[str, str]] = []
    if dec.primary_product is not None:
        labels.append(
            {
                "role": "primary",
                "product_id": dec.primary_product.product_id,
                "label_vi": "Phương án ưu tiên (tối ưu chi phí trong nhóm đạt điều kiện)",
            }
        )
    elif dec.blended_plan.is_blended:
        labels.append(
            {
                "role": "blended",
                "product_id": "BLENDED",
                "label_vi": "Phương án ghép ưu tiên (tối ưu chi phí trong nhóm đạt điều kiện)",
            }
        )

    if dec.secondary_product is not None:
        labels.append(
            {
                "role": "secondary",
                "product_id": dec.secondary_product.product_id,
                "label_vi": "Phương án dự phòng / đủ dùng",
            }
        )
    if dec.vpbank_alternative is not None:
        alt_label = (
            "Phương án dự phòng / đủ dùng tại VPBank"
            if is_sme
            else "Phương án thay thế / đủ dùng nội bộ VPBank (xem đối chiếu RM)"
        )
        labels.append(
            {
                "role": "vpbank_alternative",
                "product_id": dec.vpbank_alternative.product_id,
                "label_vi": alt_label,
            }
        )
    return labels


def build_next_step_playbook(
    *,
    sme_id: str,
    role: RoleEnum,
    pre_approval_sme: bool,
    gov: GovernanceState,
    gap: GapMetrics,
    decision: DecisionPackage | None,
) -> dict[str, Any]:
    """Build a deterministic, role-scoped Next-Step Playbook without touching core logic."""
    if pre_approval_sme or decision is None:
        return _build_pre_approval_playbook(sme_id=sme_id, gov=gov)

    is_sme = role == RoleEnum.SME
    safe_dec = mask_sme_decision(decision) if is_sme else decision
    outcome = safe_dec.recommendation_type
    missing_doc_count = sum(1 for item in safe_dec.merged_document_checklist if item.status == "missing")
    has_alt = safe_dec.secondary_product is not None or safe_dec.vpbank_alternative is not None

    option_labels = _build_option_labels(safe_dec, is_sme=is_sme)
    priority_actions: list[str] = []
    fallback_options: list[str] = []
    recheck_triggers: list[str] = []

    if outcome in (RecommendationTypeEnum.FINANCE, RecommendationTypeEnum.USE_EXISTING_LIMIT):
        if outcome == RecommendationTypeEnum.USE_EXISTING_LIMIT:
            summary_vi = f"Hồ sơ {sme_id} có thể ưu tiên sử dụng hạn mức hiện hữu theo đánh giá từ Engine."
            priority_actions.append(
                "Xác minh điều kiện giải ngân của hạn mức hiện hữu, nguồn trả nợ và tiến độ thời gian chi cần thiết."
            )
        else:
            summary_vi = f"Hồ sơ {sme_id} có phương án tài trợ đủ điều kiện theo đánh giá từ Engine."
            priority_actions.append(
                "Xác minh tính khả thi của tiến độ giải ngân, nguồn trả nợ và rà soát đầy đủ chứng từ mục đích sử dụng vốn."
            )
        if missing_doc_count > 0:
            priority_actions.append(
                "Hoàn tất bổ sung các chứng từ còn thiếu trong danh mục hồ sơ trước khi trình hoặc giải ngân."
            )
        if has_alt:
            fallback_options.append(
                "Đối chiếu phương án dự phòng đã đạt điều kiện để sẵn sàng chuyển hướng nếu phương án ưu tiên không đáp ứng kịp tiến độ."
            )
        else:
            fallback_options.append(
                "Kết hợp đòn bẩy phi tín dụng như thương lượng giãn hạn nhà cung cấp hoặc chủ động phần vốn tự có nếu dòng tiền chịu áp lực."
            )
        recheck_triggers.append(
            "Chạy lại mô phỏng What-If và đánh giá lại phương án nếu khách hàng chậm thanh toán hoặc doanh thu suy giảm."
        )
    elif outcome == RecommendationTypeEnum.PARTIAL_PLUS_OWNER:
        summary_vi = f"Hồ sơ {sme_id} chỉ đáp ứng một phần nhu cầu và cần bổ sung nguồn lực tự có."
        priority_actions.append(
            "Xác minh năng lực góp vốn thực tế của chủ doanh nghiệp trước khi xác nhận phương án kết hợp."
        )
        if missing_doc_count > 0:
            priority_actions.append(
                "Hoàn tất bổ sung các chứng từ còn thiếu trong danh mục hồ sơ thẩm định."
            )
        fallback_options.append(
            "Thử nghiệm mô phỏng giãn thanh toán nhà cung cấp hoặc ưu tiên các khoản chi thiết yếu để thu hẹp khoảng thiếu hụt."
        )
        recheck_triggers.append(
            "Đánh giá lại phương án nếu mức góp vốn thực tế thấp hơn dự kiến hoặc công nợ phải thu phát sinh chậm trễ."
        )
    elif outcome == RecommendationTypeEnum.NOT_ELIGIBLE:
        summary_vi = f"Hồ sơ {sme_id} hiện chưa đạt điều kiện của các sản phẩm xét duyệt trên hệ thống."
        priority_actions.append(
            "Rà soát các điều kiện chưa đạt đã ghi nhận để xác minh lại dữ liệu thực tế trên hồ sơ nguồn mà không cam kết duyệt vay."
        )
        fallback_options.append(
            "Ưu tiên các giải pháp phi tín dụng như đôn đốc thu hồi công nợ, giãn kỳ thanh toán nhà cung cấp và cân đối vốn tự có."
        )
        recheck_triggers.append(
            "Chỉ trình đánh giá lại khi các dữ liệu hoặc điều kiện thiếu được cập nhật và xác minh đầy đủ."
        )
    elif outcome == RecommendationTypeEnum.DO_NOT_BORROW_STRUCTURAL:
        summary_vi = f"Hồ sơ {sme_id} thuộc nhóm khuyến nghị không nên vay bổ sung do dòng tiền chưa tự phục hồi."
        priority_actions.append(
            "Tạm dừng kế hoạch vay mới và tập trung rà soát cơ cấu chi phí, biên lợi nhuận cùng các khoản chi định kỳ."
        )
        fallback_options.append(
            "Ưu tiên thương lượng lại kỳ hạn nhà cung cấp, cơ cấu tồn kho hoặc bổ sung vốn chủ sở hữu để ổn định dòng tiền nền."
        )
        recheck_triggers.append(
            "Chỉ đánh giá lại nhu cầu tín dụng khi dòng tiền dự phóng cho thấy khả năng tự phục hồi vững chắc."
        )
    else:  # NO_NEED or NON_CREDIT
        summary_vi = f"Hồ sơ {sme_id} hiện chưa phát sinh nhu cầu vay tín dụng mới theo đánh giá từ Engine."
        priority_actions.append(
            "Duy trì theo dõi đệm tiền mặt an toàn và cân đối lịch thu chi định kỳ để hạn chế chi phí vay không cần thiết."
        )
        fallback_options.append(
            "Chủ động giữ phương án thương lượng kỳ hạn thanh toán nhà cung cấp hoặc thu sớm công nợ nếu xuất hiện biến động ngắn hạn."
        )
        recheck_triggers.append(
            "Chạy lại mô phỏng What-If khi doanh thu mùa vụ suy giảm hoặc các khoản phải thu bị chậm tiến độ."
        )

    # Dynamic operational triggers derived strictly from current governance/risk flags
    if not gov.sla_deadline_ok:
        priority_actions.insert(
            0,
            "Kiểm tra ràng buộc tiến độ giải ngân đang không kịp hạn chi; thử mô phỏng giãn thanh toán hóa đơn nhà cung cấp và xác minh với đối tác trước khi trình lại.",
        )
        recheck_triggers.insert(
            0,
            "Cập nhật lại hồ sơ sau khi có xác nhận giãn hạn thanh toán hoặc điều chỉnh lịch chi hợp lệ.",
        )

    if safe_dec.r19b_flag and not is_sme:
        priority_actions.insert(
            0,
            "Xác minh nguồn trả nợ bổ sung cho trường hợp dòng tiền chưa phục hồi trên đệm an toàn trước khi trình duyệt.",
        )
        recheck_triggers.insert(
            0,
            "Chỉ chuyển bước trình duyệt sau khi cán bộ quản lý hoàn tất xác minh cổng kiểm soát bắt buộc.",
        )

    if gap.persistent_gap_flag and not is_sme and outcome != RecommendationTypeEnum.DO_NOT_BORROW_STRUCTURAL:
        recheck_triggers.append(
            "Lưu ý dấu hiệu thâm hụt kéo dài trên dòng tiền dự phóng để ưu tiên rà soát nguồn trả nợ thực tế."
        )

    return {
        "capability": "decision_robust_next_steps",
        "review_status": gov.review_status.value,
        "outcome": outcome.value,
        "status_summary_vi": summary_vi,
        "option_labels_vi": option_labels,
        "priority_actions_vi": priority_actions,
        "fallback_options_vi": fallback_options,
        "recheck_triggers_vi": recheck_triggers,
        "guardrail_note_vi": _GUARDRAIL_NOTE_VI,
    }
