import logging
from celery import Task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.core.bid_parser import extract_bid_values
from app.core.evaluator import evaluate_bidder
from app.core.report_generator import build_report
from app.db.models import BidderModel, EvaluationReportModel, TenderModel
from app.models.bidder import Bidder, BidDocument, DocumentType, ExtractedValue
from app.models.evaluation import EvaluationReport, BidderEvaluation
from app.models.tender import TenderDocument, Criterion
from app.services.audit_service import AuditService
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

_sync_url = settings.database_url.replace(
    "postgresql+asyncpg://", "postgresql+psycopg2://"
)
_sync_engine = create_engine(_sync_url, pool_pre_ping=True)
SyncSession = sessionmaker(_sync_engine, expire_on_commit=False)


def _get_sync_db() -> Session:
    """Sync DB session do."""
    return SyncSession()


def _row_to_tender(row: TenderModel) -> TenderDocument:
    return TenderDocument(
        id=row.id, filename=row.filename, title=row.title,
        issuing_authority=row.issuing_authority,
        tender_number=row.tender_number, raw_text=row.raw_text,
        criteria=[Criterion(**c) for c in (row.criteria or [])],
        extraction_confidence=row.extraction_confidence,
    )


def _row_to_bidder(row: BidderModel) -> Bidder:
    return Bidder(
        id=row.id, name=row.name,
        documents=[BidDocument(**d) for d in (row.documents or [])],
        extracted_values=[ExtractedValue(**v) for v in (row.extracted_values or [])],
    )


@celery_app.task(
    bind=True,        # "self" milega → task object access kar sakte hain
    name="evaluate",
    max_retries=2,
    default_retry_delay=30,
)
def run_evaluation_task(
    self: Task,
    tender_id: str,
    bidder_ids: list[str],
    triggered_by: str,
) -> dict:
    """
    Background evaluation task.
    
    USAGE (from route):
      task = run_evaluation_task.delay(tender_id, bidder_ids, user.email)
      return {"task_id": task.id}
    
    "delay()" → task ko queue mein daal do, turant return karo
    Worker ye function background mein chalayega
    """

    def progress(percent: int, message: str):
        self.update_state(
            state="PROGRESS",
            meta={"percent": percent, "message": message}
        )
        logger.info(f"[Task {self.request.id}] {percent}% — {message}")

    db = _get_sync_db()
    try:
        progress(5, "Loading tender from database...")

        tender_row = db.execute(
            select(TenderModel).where(TenderModel.id == tender_id)
        ).scalar_one_or_none()

        if not tender_row:
            raise ValueError(f"Tender '{tender_id}' not found")

        tender = _row_to_tender(tender_row)
        audit = AuditService(report_id=tender_id)
        audit.log(
            action=f"Background evaluation started by {triggered_by}",
            actor=triggered_by,
            details={"tender_id": tender_id, "bidder_count": len(bidder_ids)},
        )

        progress(15, f"Loaded tender: {tender.title or tender.filename}")

        bidder_rows = db.execute(
            select(BidderModel).where(BidderModel.id.in_(bidder_ids))
        ).scalars().all()

        bidder_map = {row.id: _row_to_bidder(row) for row in bidder_rows}
        evaluations = []
        total = len(bidder_ids)

        for i, bidder_id in enumerate(bidder_ids):
            bidder = bidder_map.get(bidder_id)
            if not bidder:
                continue

            pct = 15 + int((i / total) * 60)
            progress(pct, f"Processing bidder {i+1}/{total}: {bidder.name}")

            if not bidder.extracted_values:
                try:
                    extracted = extract_bid_values(bidder, tender.criteria)
                    bidder.extracted_values = extracted

                    bidder_row = db.execute(
                        select(BidderModel).where(BidderModel.id == bidder_id)
                    ).scalar_one_or_none()
                    if bidder_row:
                        bidder_row.extracted_values = [v.model_dump() for v in extracted]
                        db.commit()

                except Exception as e:
                    audit.log(action=f"Extraction failed for {bidder.name}: {e}", actor="system")
                    continue

            try:
                evaluation = evaluate_bidder(bidder, tender)
                evaluations.append(evaluation)
                audit.log(
                    action=f"[{bidder.name}] {evaluation.overall_status.value.upper()}",
                    actor="ai",
                )
            except Exception as e:
                audit.log(action=f"Evaluation error for {bidder.name}: {e}", actor="system")

        progress(80, "Building final report...")

        if not evaluations:
            raise ValueError("No bidders could be evaluated.")

        report = build_report(tender, evaluations, audit)

        progress(90, "Saving report to database...")

        report_row = EvaluationReportModel(
            id=report.id,
            tender_id=report.tender_id,
            tender_title=report.tender_title,
            total_bidders=report.total_bidders,
            eligible_count=report.eligible_count,
            not_eligible_count=report.not_eligible_count,
            manual_review_count=report.manual_review_count,
            bidder_evaluations=[e.model_dump() for e in report.bidder_evaluations],
            audit_log=report.audit_log,
        )
        db.add(report_row)
        db.commit()

        try:
            audit.save_to_disk()
        except Exception:
            pass

        progress(100, "Evaluation complete!")

        try:
            from app.tasks.email_tasks import send_evaluation_email_task
            send_evaluation_email_task.delay(
                to_email=triggered_by,
                to_name=triggered_by,
                tender_title=tender.title or tender.filename,
                report_id=report.id,
                eligible=report.eligible_count,
                not_eligible=report.not_eligible_count,
                manual_review=report.manual_review_count,
            )
        except Exception as e:
            logger.warning(f"Could not queue email task: {e}")

        logger.info(f"Task {self.request.id} complete. Report: {report.id}")

        return {
            "report_id": report.id,
            "eligible": report.eligible_count,
            "not_eligible": report.not_eligible_count,
            "manual_review": report.manual_review_count,
        }

    except Exception as exc:
        logger.error(f"Task {self.request.id} failed: {exc}")
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            raise
    finally:
        db.close()