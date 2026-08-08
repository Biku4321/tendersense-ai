import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import EvaluationReportRepository, TenderRepository

router = APIRouter(prefix="/intelligence", tags=["intelligence"])
logger = logging.getLogger(__name__)


class QuestionRequest(BaseModel):
    question: str


class ConflictResponse(BaseModel):
    tender_id: str
    conflict_count: int
    conflicts: list


class FraudResponse(BaseModel):
    report_id: str
    flag_count: int
    flags: list


class CompareRequest(BaseModel):
    report_id: str
    bidder_ids: list[str]


@router.post("/tender/{tender_id}/ask")
async def ask_tender(
    tender_id: str,
    body: QuestionRequest,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, "Tender not found")
    if not tender.raw_text:
        raise HTTPException(422, "Tender has no text content to search.")

    try:
        from app.services.rag_service import answer_question, ensure_pgvector, index_tender
        await ensure_pgvector(db)
        result = await db.execute(
            __import__("sqlalchemy", fromlist=["text"]).text(
                "SELECT COUNT(*) FROM tender_chunks WHERE tender_id = :tid"
            ),
            {"tid": tender_id}
        )
        count = result.scalar()
        if count == 0:
            logger.info(f"Indexing tender {tender_id} for RAG...")
            await index_tender(db, tender_id, tender.raw_text)
        response = await answer_question(db, tender_id, body.question)
        return {
            "tender_id": tender_id,
            "question": body.question,
            **response
        }
    except Exception as e:
        logger.error(f"RAG query failed: {e}")
        raise HTTPException(500, f"RAG query failed: {str(e)}")


@router.post("/tender/{tender_id}/index-rag")
async def index_tender_rag(
    tender_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(require_role("admin", "evaluator")),
):
    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, "Tender not found")
    if not tender.raw_text:
        raise HTTPException(422, "No text content to index.")
    try:
        from app.services.rag_service import ensure_pgvector, index_tender
        await ensure_pgvector(db)
        await index_tender(db, tender_id, tender.raw_text)
        return {"tender_id": tender_id, "status": "indexed", "message": "Tender indexed for semantic search."}
    except Exception as e:
        raise HTTPException(500, f"Indexing failed: {str(e)}")


@router.get("/tender/{tender_id}/conflicts", response_model=ConflictResponse)
async def get_conflicts(
    tender_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, "Tender not found")
    from app.core.conflict_detector import detect_conflicts
    conflicts = detect_conflicts(tender)
    return ConflictResponse(
        tender_id=tender_id,
        conflict_count=len(conflicts),
        conflicts=[c.model_dump() for c in conflicts],
    )


@router.get("/report/{report_id}/fraud", response_model=FraudResponse)
async def get_fraud_flags(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, "Report not found")
    return FraudResponse(
        report_id=report_id,
        flag_count=len(report.fraud_flags),
        flags=[f.model_dump() for f in report.fraud_flags],
    )


@router.post("/report/{report_id}/compare")
async def compare_bidders(
    report_id: str,
    body: CompareRequest,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, "Report not found")

    selected = [e for e in report.bidder_evaluations if e.bidder_id in body.bidder_ids]
    if len(selected) < 2:
        raise HTTPException(422, "Select at least 2 bidders to compare.")

    criteria_labels = [v.criterion_label for v in selected[0].criteria_verdicts] if selected else []
    radar_data = []
    for ev in selected:
        point = {"bidder": ev.bidder_name, "score": ev.score, "risk": ev.risk_level.value}
        for v in ev.criteria_verdicts:
            score_val = {"pass": 100, "fail": 0, "manual_review": 50}.get(v.status.value, 50)
            point[v.criterion_label] = score_val
        radar_data.append(point)

    return {
        "report_id": report_id,
        "bidders_compared": len(selected),
        "criteria_labels": criteria_labels,
        "radar_data": radar_data,
        "rankings": sorted(
            [{"bidder_id": e.bidder_id, "name": e.bidder_name, "score": e.score,
              "status": e.overall_status.value, "risk": e.risk_level.value,
              "recommendation": e.recommendation} for e in selected],
            key=lambda x: x["score"], reverse=True
        ),
    }


@router.get("/report/{report_id}/excel")
async def download_excel(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, "Report not found")
    try:
        from app.services.excel_service import generate_excel_report
        excel_bytes = generate_excel_report(report, report.tender_title or "")
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="tendersense_{report_id[:8]}.xlsx"'},
        )
    except RuntimeError as e:
        raise HTTPException(500, str(e))
