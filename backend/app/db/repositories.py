from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BidderModel, EvaluationReportModel, TenderModel
from app.models.bidder import Bidder
from app.models.evaluation import EvaluationReport
from app.models.tender import TenderDocument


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
    )


def _bidder_to_pydantic(db_bidder: BidderModel) -> Bidder:
    from app.models.bidder import BidDocument, ExtractedValue, DocumentType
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
        )
        db.add(db_tender)
        await db.flush()
        return _tender_to_pydantic(db_tender)

    @staticmethod
    async def get_by_id(db: AsyncSession, tender_id: str) -> TenderDocument | None:
        result = await db.execute(select(TenderModel).where(TenderModel.id == tender_id))
        db_tender = result.scalar_one_or_none()
        return _tender_to_pydantic(db_tender) if db_tender else None

    @staticmethod
    async def get_all(db: AsyncSession) -> list[TenderDocument]:
        result = await db.execute(select(TenderModel).order_by(TenderModel.created_at.desc()))
        return [_tender_to_pydantic(t) for t in result.scalars().all()]


class BidderRepository:
    @staticmethod
    async def create(db: AsyncSession, bidder: Bidder, tender_id: str) -> Bidder:
        db_bidder = BidderModel(
            id=bidder.id,
            name=bidder.name,
            tender_id=tender_id,
            documents=[d.model_dump() for d in bidder.documents],
            extracted_values=[],
        )
        db.add(db_bidder)
        await db.flush()
        return _bidder_to_pydantic(db_bidder)

    @staticmethod
    async def get_by_id(db: AsyncSession, bidder_id: str) -> Bidder | None:
        result = await db.execute(select(BidderModel).where(BidderModel.id == bidder_id))
        db_bidder = result.scalar_one_or_none()
        return _bidder_to_pydantic(db_bidder) if db_bidder else None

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
        db_report = EvaluationReportModel(
            id=report.id,
            tender_id=report.tender_id,
            tender_title=report.tender_title,
            total_bidders=report.total_bidders,
            eligible_count=report.eligible_count,
            not_eligible_count=report.not_eligible_count,
            manual_review_count=report.manual_review_count,
            bidder_evaluations=[e.model_dump(mode='json') for e in report.bidder_evaluations],
            audit_log=report.audit_log,
        )
        db.add(db_report)
        await db.flush()
        return _report_to_pydantic(db_report)

    @staticmethod
    async def get_by_id(db: AsyncSession, report_id: str) -> EvaluationReport | None:
        result = await db.execute(select(EvaluationReportModel).where(EvaluationReportModel.id == report_id))
        db_report = result.scalar_one_or_none()
        return _report_to_pydantic(db_report) if db_report else None

    @staticmethod
    async def get_all(db: AsyncSession) -> list[EvaluationReport]:
        result = await db.execute(select(EvaluationReportModel).order_by(EvaluationReportModel.generated_at.desc()))
        return [_report_to_pydantic(r) for r in result.scalars().all()]
