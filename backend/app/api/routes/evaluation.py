import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.core.bid_parser import extract_bid_values
from app.core.evaluator import evaluate_bidder
from app.core.report_generator import build_report
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import (
    BidderRepository, EvaluationReportRepository, TenderRepository,
)
from app.models.evaluation import EvaluationReport
from app.services.audit_service import AuditService

router = APIRouter(prefix="/evaluate", tags=["evaluation"])
logger = logging.getLogger(__name__)


class EvaluationRequest(BaseModel):
    tender_id: str
    bidder_ids: list[str]


@router.post("/", response_model=EvaluationReport)
async def run_evaluation(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(require_role("admin", "evaluator")),
):
    tender = await TenderRepository.get_by_id(db, request.tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{request.tender_id}' not found")

    audit = AuditService(report_id=request.tender_id)
    audit.log(
        action=f"Evaluation started by {current_user.email}",
        actor=current_user.email,
        details={"tender_id": tender.id, "bidder_count": len(request.bidder_ids)},
    )

    bidders = await BidderRepository.get_many_by_ids(db, request.bidder_ids)
    bidder_map = {b.id: b for b in bidders}
    evaluations = []

    for bidder_id in request.bidder_ids:
        bidder = bidder_map.get(bidder_id)
        if not bidder:
            audit.log(action=f"Bidder {bidder_id} not found — skipped", actor="system")
            continue

        if not bidder.extracted_values:
            try:
                extracted = extract_bid_values(bidder, tender.criteria)
                await BidderRepository.update_extracted_values(db, bidder_id, extracted)
                bidder.extracted_values = extracted
            except Exception as e:
                audit.log(action=f"Extraction failed for {bidder.name}: {e}", actor="system")
                continue

        try:
            evaluation = evaluate_bidder(bidder, tender)
            evaluations.append(evaluation)
            audit.log(
                action=f"[{bidder.name}] Overall: {evaluation.overall_status.value.upper()}",
                actor="ai",
                details={"bidder_id": bidder_id},
            )
        except Exception as e:
            audit.log(action=f"Evaluation failed for {bidder.name}: {e}", actor="system")

    if not evaluations:
        raise HTTPException(422, "No bidders could be evaluated.")

    report = build_report(tender, evaluations, audit)
    saved = await EvaluationReportRepository.create(db, report)

    try:
        audit.save_to_disk()
    except Exception as e:
        logger.warning(f"Audit disk save failed: {e}")
        
    logger.info(
        f"[{current_user.email}] Evaluation complete. "
        f"Report: {saved.id} | "
        f"Eligible: {saved.eligible_count} | "
        f"Not Eligible: {saved.not_eligible_count} | "
        f"Review: {saved.manual_review_count}"
    )
    return saved


@router.get("/", response_model=list[EvaluationReport])
async def list_reports(
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    return await EvaluationReportRepository.get_all(db)


@router.get("/{report_id}", response_model=EvaluationReport)
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")
    return report


@router.post("/async", status_code=202)
async def run_evaluation_async(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(require_role("admin", "evaluator")),
):
    tender = await TenderRepository.get_by_id(db, request.tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{request.tender_id}' not found")

    from app.tasks.evaluation_tasks import run_evaluation_task
    task = run_evaluation_task.delay(
        tender_id=request.tender_id,
        bidder_ids=request.bidder_ids,
        triggered_by=current_user.email,
    )
    logger.info(f"[{current_user.email}] Async evaluation queued. Task: {task.id}")
    return {
        "task_id": task.id,
        "message": "Evaluation queued. Poll /tasks/{task_id}/status for progress.",
        "poll_url": f"/tasks/{task.id}/status",
    }