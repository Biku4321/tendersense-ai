"""
Evaluation Route
----------------
POST /evaluate   — run the full evaluation pipeline for a tender + set of bidders
GET  /evaluate/{report_id} — retrieve a completed report
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.bid_parser import extract_bid_values
from app.core.evaluator import evaluate_bidder
from app.core.report_generator import build_report
from app.models.evaluation import EvaluationReport
from app.services.audit_service import AuditService

router = APIRouter(prefix="/evaluate", tags=["evaluation"])
logger = logging.getLogger(__name__)

# In-memory report store (replace with DB in production)
_report_store: dict[str, EvaluationReport] = {}

# References to tender and bidder stores — populated lazily from other routers
# In production these would be proper DB queries
def _get_tender_store():
    from app.api.routes.tender import _tender_store
    return _tender_store

def _get_bidder_store():
    from app.api.routes.bidder import _bidder_store
    return _bidder_store


class EvaluationRequest(BaseModel):
    tender_id: str
    bidder_ids: list[str]   # IDs of bidders to evaluate


@router.post("/", response_model=EvaluationReport)
def run_evaluation(request: EvaluationRequest):
    """
    Full evaluation pipeline:
    1. Load tender + criteria
    2. For each bidder: extract values (if not already done) + evaluate
    3. Build consolidated report with audit trail
    """
    tender_store = _get_tender_store()
    bidder_store = _get_bidder_store()

    tender = tender_store.get(request.tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{request.tender_id}' not found")

    audit = AuditService(report_id=request.tender_id)
    audit.log(
        action=f"Evaluation started for tender '{tender.title or tender.filename}'",
        actor="system",
        details={"tender_id": tender.id, "bidder_count": len(request.bidder_ids)},
    )
    audit.log(
        action=f"{len(tender.criteria)} criteria loaded from tender",
        actor="ai",
        details={"criteria": [c.label for c in tender.criteria]},
    )

    evaluations = []

    for bidder_id in request.bidder_ids:
        bidder = bidder_store.get(bidder_id)
        if not bidder:
            logger.warning(f"Bidder {bidder_id} not found — skipping")
            audit.log(
                action=f"Bidder {bidder_id} not found — skipped",
                actor="system",
            )
            continue

        audit.log(
            action=f"Processing bidder: {bidder.name} ({len(bidder.documents)} documents)",
            actor="system",
            details={"bidder_id": bidder_id, "docs": [d.filename for d in bidder.documents]},
        )

        # Extract bid values if not already done
        if not bidder.extracted_values:
            try:
                bidder.extracted_values = extract_bid_values(bidder, tender.criteria)
                audit.log(
                    action=f"LLM extracted {len(bidder.extracted_values)} values from {bidder.name}'s documents",
                    actor="ai",
                    details={"bidder_id": bidder_id},
                )
            except Exception as e:
                logger.error(f"Extraction failed for {bidder.name}: {e}")
                audit.log(
                    action=f"Value extraction failed for {bidder.name}: {str(e)}",
                    actor="system",
                )
                continue

        # Evaluate
        try:
            evaluation = evaluate_bidder(bidder, tender)
            evaluations.append(evaluation)

            # Log each criterion verdict to audit trail
            for v in evaluation.criteria_verdicts:
                audit.log(
                    action=(
                        f"[{bidder.name}] {v.criterion_label}: "
                        f"{v.status.value.upper()} — {v.reason}"
                    ),
                    actor="ai",
                    details={
                        "bidder_id": bidder_id,
                        "criterion_id": v.criterion_id,
                        "status": v.status.value,
                        "extracted_value": v.extracted_value,
                        "source_document": v.source_document,
                    },
                )

            audit.log(
                action=f"[{bidder.name}] Overall: {evaluation.overall_status.value.upper()} — {evaluation.overall_reason}",
                actor="ai",
                details={"bidder_id": bidder_id, "overall": evaluation.overall_status.value},
            )

        except Exception as e:
            logger.error(f"Evaluation failed for {bidder.name}: {e}")
            audit.log(
                action=f"Evaluation failed for {bidder.name}: {str(e)}",
                actor="system",
            )

    if not evaluations:
        raise HTTPException(422, "No bidders could be evaluated. Check bidder IDs and documents.")

    report = build_report(tender, evaluations, audit)
    _report_store[report.id] = report

    # Persist audit log to disk
    try:
        audit.save_to_disk()
    except Exception as e:
        logger.warning(f"Could not save audit log to disk: {e}")

    logger.info(f"Evaluation complete. Report ID: {report.id}")
    return report


@router.get("/{report_id}", response_model=EvaluationReport)
def get_report(report_id: str):
    report = _report_store.get(report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")
    return report


@router.get("/", response_model=list[EvaluationReport])
def list_reports():
    return list(_report_store.values())
