import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.core.bid_parser import extract_bid_values
from app.core.conflict_detector import detect_conflicts
from app.core.evaluator import evaluate_bidder
from app.core.fraud_detector import detect_fraud
from app.core.report_generator import build_report
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import BidderRepository, EvaluationReportRepository, TenderRepository
from app.models.evaluation import EvaluationReport
from app.services.audit_service import AuditService

router = APIRouter(prefix="/evaluate", tags=["evaluation"])
logger = logging.getLogger(__name__)


class EvaluationRequest(BaseModel):
    tender_id: str
    bidder_ids: list[str]
    run_fraud_detection: bool = True
    run_conflict_detection: bool = True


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
    audit.log(action=f"Evaluation started by {current_user.email}", actor=current_user.email,
               details={"tender_id": tender.id, "bidder_count": len(request.bidder_ids)})

    conflicts = []
    if request.run_conflict_detection and tender.criteria:
        conflicts = detect_conflicts(tender)
        if conflicts:
            audit.log(action=f"Conflict detection found {len(conflicts)} issue(s)", actor="system",
                       details={"conflict_count": len(conflicts)})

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
                audit.log(action=f"LLM extracted {len(extracted)} values from {bidder.name}", actor="ai")
            except Exception as e:
                audit.log(action=f"Extraction failed for {bidder.name}: {e}", actor="system")
                continue

        try:
            evaluation = evaluate_bidder(bidder, tender)
            evaluations.append(evaluation)
            audit.log(
                action=f"[{bidder.name}] {evaluation.overall_status.value.upper()} — Score: {evaluation.score:.1f}/100 — Risk: {evaluation.risk_level.value}",
                actor="ai",
                details={"bidder_id": bidder_id, "score": evaluation.score},
            )
        except Exception as e:
            audit.log(action=f"Evaluation error for {bidder.name}: {e}", actor="system")

    if not evaluations:
        raise HTTPException(422, "No bidders could be evaluated.")

    fraud_flags = []
    if request.run_fraud_detection and len(bidders) >= 2:
        fraud_flags = detect_fraud(list(bidder_map.values()))
        if fraud_flags:
            audit.log(action=f"Fraud detection flagged {len(fraud_flags)} potential issue(s)", actor="system",
                       details={"flag_count": len(fraud_flags)})

    report = build_report(tender, evaluations, audit)
    report.conflicts = conflicts
    report.fraud_flags = fraud_flags

    eligible = [e for e in evaluations if e.overall_status.value == "eligible"]
    if eligible:
        top = max(eligible, key=lambda e: e.score)
        report.top_bidder_id = top.bidder_id
        report.top_bidder_score = top.score

    saved = await EvaluationReportRepository.create(db, report)

    try:
        audit.save_to_disk()
    except Exception as e:
        logger.warning(f"Audit disk save failed: {e}")

    logger.info(f"[{current_user.email}] Evaluation done. Report: {saved.id} | Score top: {report.top_bidder_score:.1f}")
    return saved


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
    return {"task_id": task.id, "message": "Evaluation queued.", "poll_url": f"/tasks/{task.id}/status"}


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
