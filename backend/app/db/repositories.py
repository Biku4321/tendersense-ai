from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import BidderModel, EvaluationReportModel, TenderModel
from app.models.bidder import Bidder
from app.models.evaluation import EvaluationReport, TenderConflict, FraudFlag
from app.models.tender import TenderDocument, TenderDeadline


def _tender_to_pydantic(db_tender: TenderModel) -> TenderDocument:
    from app.models.tender import Criterion
    return TenderDocument(
        id=db_tender.id,
        filename=db_tender.filename,
        title=db_tender.title,
        issuing_authority=db_tender.issuing_authority,
        tender_number=db_tender.tender_number,
        raw_text=db_tender.raw_text,
        criteria=[Criterion(**c) for c in (db_tender.criteria or [])],
        extraction_confidence=db_tender.extraction_confidence,
        extraction_notes=db_tender.extraction_notes,
        deadlines=[TenderDeadline(**d) for d in (db_tender.deadlines or [])],
        estimated_value=db_tender.estimated_value,
        category=db_tender.category,
    )


def _bidder_to_pydantic(db_bidder: BidderModel) -> Bidder:
    from app.models.bidder import BidDocument, ExtractedValue
    return Bidder(
        id=db_bidder.id,
        name=db_bidder.name,
        documents=[BidDocument(**d) for d in (db_bidder.documents or [])],
        extracted_values=[ExtractedValue(**v) for v in (db_bidder.extracted_values or [])],
    )


def _report_to_pydantic(db_report: EvaluationReportModel) -> EvaluationReport:
    from app.models.evaluation import BidderEvaluation
    return EvaluationReport(
        id=db_report.id,
        tender_id=db_report.tender_id,
        tender_title=db_report.tender_title,
        generated_at=db_report.generated_at,
        total_bidders=db_report.total_bidders,
        eligible_count=db_report.eligible_count,
        not_eligible_count=db_report.not_eligible_count,
        manual_review_count=db_report.manual_review_count,
        bidder_evaluations=[BidderEvaluation(**e) for e in (db_report.bidder_evaluations or [])],
        audit_log=db_report.audit_log or [],
        conflicts=[TenderConflict(**c) for c in (db_report.conflicts or [])],
        fraud_flags=[FraudFlag(**f) for f in (db_report.fraud_flags or [])],
        top_bidder_id=db_report.top_bidder_id,
        top_bidder_score=db_report.top_bidder_score or 0.0,
    )


class TenderRepository:
    @staticmethod
    async def create(db: AsyncSession, tender: TenderDocument) -> TenderDocument:
        db_tender = TenderModel(
            id=tender.id,
            filename=tender.filename,
            title=tender.title,
            issuing_authority=tender.issuing_authority,
            tender_number=tender.tender_number,
            raw_text=tender.raw_text,
            criteria=[c.model_dump() for c in tender.criteria],
            extraction_confidence=tender.extraction_confidence,
            extraction_notes=tender.extraction_notes,
            deadlines=[d.model_dump() for d in tender.deadlines],
            estimated_value=tender.estimated_value,
            category=tender.category,
        )
        db.add(db_tender)
        await db.flush()
        return _tender_to_pydantic(db_tender)

    @staticmethod
    async def get_by_id(db: AsyncSession, tender_id: str) -> TenderDocument | None:
        result = await db.execute(select(TenderModel).where(TenderModel.id == tender_id))
        t = result.scalar_one_or_none()
        return _tender_to_pydantic(t) if t else None

    @staticmethod
    async def get_all(db: AsyncSession) -> list[TenderDocument]:
        result = await db.execute(select(TenderModel).order_by(TenderModel.created_at.desc()))
        return [_tender_to_pydantic(t) for t in result.scalars().all()]


class BidderRepository:
    @staticmethod
    async def create(db: AsyncSession, bidder: Bidder, tender_id: str) -> Bidder:
        db_bidder = BidderModel(
            id=bidder.id, name=bidder.name, tender_id=tender_id,
            documents=[d.model_dump() for d in bidder.documents],
            extracted_values=[],
        )
        db.add(db_bidder)
        await db.flush()
        return _bidder_to_pydantic(db_bidder)

    @staticmethod
    async def get_by_id(db: AsyncSession, bidder_id: str) -> Bidder | None:
        result = await db.execute(select(BidderModel).where(BidderModel.id == bidder_id))
        b = result.scalar_one_or_none()
        return _bidder_to_pydantic(b) if b else None

    @staticmethod
    async def update_extracted_values(db: AsyncSession, bidder_id: str, extracted_values: list) -> Bidder | None:
        result = await db.execute(select(BidderModel).where(BidderModel.id == bidder_id))
        db_bidder = result.scalar_one_or_none()
        if not db_bidder:
            return None
        db_bidder.extracted_values = [v.model_dump() for v in extracted_values]
        await db.flush()
        return _bidder_to_pydantic(db_bidder)

    @staticmethod
    async def get_many_by_ids(db: AsyncSession, bidder_ids: list[str]) -> list[Bidder]:
        result = await db.execute(select(BidderModel).where(BidderModel.id.in_(bidder_ids)))
        return [_bidder_to_pydantic(b) for b in result.scalars().all()]


class EvaluationReportRepository:
    @staticmethod
    async def create(db: AsyncSession, report: EvaluationReport) -> EvaluationReport:
        eligible_evals = [e for e in report.bidder_evaluations if e.overall_status.value == "eligible"]
        top = max(eligible_evals, key=lambda e: e.score, default=None)
        db_report = EvaluationReportModel(
            id=report.id,
            tender_id=report.tender_id,
            tender_title=report.tender_title,
            total_bidders=report.total_bidders,
            eligible_count=report.eligible_count,
            not_eligible_count=report.not_eligible_count,
            manual_review_count=report.manual_review_count,
            bidder_evaluations=[e.model_dump() for e in report.bidder_evaluations],
            audit_log=report.audit_log,
            conflicts=[c.model_dump() for c in report.conflicts],
            fraud_flags=[f.model_dump() for f in report.fraud_flags],
            top_bidder_id=top.bidder_id if top else None,
            top_bidder_score=top.score if top else 0.0,
        )
        db.add(db_report)
        await db.flush()
        return _report_to_pydantic(db_report)

    @staticmethod
    async def get_by_id(db: AsyncSession, report_id: str) -> EvaluationReport | None:
        result = await db.execute(select(EvaluationReportModel).where(EvaluationReportModel.id == report_id))
        r = result.scalar_one_or_none()
        return _report_to_pydantic(r) if r else None

    @staticmethod
    async def get_all(db: AsyncSession) -> list[EvaluationReport]:
        result = await db.execute(select(EvaluationReportModel).order_by(EvaluationReportModel.generated_at.desc()))
        return [_report_to_pydantic(r) for r in result.scalars().all()]
