"""
Report Routes
-------------
GET /report/{report_id}/json — download full report as JSON
GET /report/{report_id}/csv  — download summary as CSV
"""

import csv
import io
import json
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, StreamingResponse

router = APIRouter(prefix="/report", tags=["report"])
logger = logging.getLogger(__name__)


def _get_report_store():
    from app.api.routes.evaluation import _report_store
    return _report_store


@router.get("/{report_id}/json")
def download_json(report_id: str):
    """Download the full evaluation report as a JSON file."""
    store = _get_report_store()
    report = store.get(report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")

    content = report.model_dump_json(indent=2)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="report_{report_id}.json"'},
    )


@router.get("/{report_id}/csv")
def download_csv(report_id: str):
    """
    Download a criterion-level evaluation matrix as CSV.
    Rows = bidders, columns = overall status + one column per criterion.
    """
    store = _get_report_store()
    report = store.get(report_id)
    if not report:
        raise HTTPException(404, f"Report '{report_id}' not found")

    output = io.StringIO()
    writer = csv.writer(output)

    if not report.bidder_evaluations:
        writer.writerow(["No evaluations available"])
        output.seek(0)
        return StreamingResponse(output, media_type="text/csv")

    # Build header from first bidder's criteria
    sample = report.bidder_evaluations[0]
    criterion_labels = [v.criterion_label for v in sample.criteria_verdicts]
    header = ["Bidder Name", "Overall Status", "Overall Reason"] + criterion_labels
    writer.writerow(header)

    for evaluation in report.bidder_evaluations:
        row = [
            evaluation.bidder_name,
            evaluation.overall_status.value,
            evaluation.overall_reason,
        ]
        for verdict in evaluation.criteria_verdicts:
            cell = verdict.status.value
            if verdict.extracted_value:
                cell += f" ({verdict.extracted_value})"
            row.append(cell)
        writer.writerow(row)

    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="evaluation_{report_id}.csv"'
        },
    )
