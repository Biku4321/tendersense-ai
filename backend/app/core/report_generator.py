"""
Report Generator
----------------
Assembles the final EvaluationReport from individual BidderEvaluations.
Attaches the audit log and computes summary statistics.
"""

import uuid
from datetime import datetime, timezone

from app.models.evaluation import EvaluationReport, OverallStatus
from app.models.evaluation import BidderEvaluation
from app.models.tender import TenderDocument
from app.services.audit_service import AuditService


def build_report(
    tender: TenderDocument,
    evaluations: list[BidderEvaluation],
    audit: AuditService,
) -> EvaluationReport:
    eligible = sum(1 for e in evaluations if e.overall_status == OverallStatus.ELIGIBLE)
    not_eligible = sum(1 for e in evaluations if e.overall_status == OverallStatus.NOT_ELIGIBLE)
    manual = sum(1 for e in evaluations if e.overall_status == OverallStatus.MANUAL_REVIEW)

    audit.log(
        action=(
            f"Report generated: {eligible} eligible, "
            f"{not_eligible} not eligible, {manual} flagged for manual review"
        ),
        actor="system",
        details={
            "tender_id": tender.id,
            "total_bidders": len(evaluations),
            "eligible": eligible,
            "not_eligible": not_eligible,
            "manual_review": manual,
            "audit_hash": audit.compute_hash(),
        },
    )

    return EvaluationReport(
        id=str(uuid.uuid4()),
        tender_id=tender.id,
        tender_title=tender.title,
        generated_at=datetime.now(timezone.utc),
        total_bidders=len(evaluations),
        eligible_count=eligible,
        not_eligible_count=not_eligible,
        manual_review_count=manual,
        bidder_evaluations=evaluations,
        audit_log=audit.get_log(),
    )
