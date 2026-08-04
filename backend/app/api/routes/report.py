import csv
import io
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import EvaluationReportRepository

router = APIRouter(prefix="/report", tags=["report"])
logger = logging.getLogger(__name__)


@router.get("/{report_id}/json")
async def download_json(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")

    logger.info(f"[{current_user.email}] Downloaded JSON report {report_id}")
    return Response(
        content=report.model_dump_json(indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="report_{report_id}.json"'},
    )


@router.get("/{report_id}/csv")
async def download_csv(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    report = await EvaluationReportRepository.get_by_id(db, report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")

    output = io.StringIO()
    writer = csv.writer(output)

    if not report.bidder_evaluations:
        writer.writerow(["No evaluations available"])
        output.seek(0)
        return StreamingResponse(output, media_type="text/csv")

    sample = report.bidder_evaluations[0]
    criterion_labels = [v.criterion_label for v in sample.criteria_verdicts]
    writer.writerow(["Bidder Name", "Overall Status", "Overall Reason"] + criterion_labels)

    for ev in report.bidder_evaluations:
        row = [ev.bidder_name, ev.overall_status.value, ev.overall_reason]
        for v in ev.criteria_verdicts:
            cell = v.status.value
            if v.extracted_value:
                cell += f" ({v.extracted_value})"
            row.append(cell)
        writer.writerow(row)

    output.seek(0)
    logger.info(f"[{current_user.email}] Downloaded CSV report {report_id}")
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="evaluation_{report_id}.csv"'},
    )