import uuid
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import CriteriaTemplateModel
from app.models.tender import CriteriaTemplate, Criterion

logger = logging.getLogger(__name__)


def _model_to_pydantic(m: CriteriaTemplateModel) -> CriteriaTemplate:
    return CriteriaTemplate(
        id=m.id,
        name=m.name,
        description=m.description,
        category=m.category,
        criteria=[Criterion(**c) for c in (m.criteria or [])],
        created_at=m.created_at,
        usage_count=m.usage_count,
    )


class TemplateRepository:
    @staticmethod
    async def create(db: AsyncSession, name: str, description: str,
                     category: str, criteria: list[Criterion]) -> CriteriaTemplate:
        m = CriteriaTemplateModel(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            category=category,
            criteria=[c.model_dump() for c in criteria],
        )
        db.add(m)
        await db.flush()
        logger.info(f"Template created: {name} ({len(criteria)} criteria)")
        return _model_to_pydantic(m)

    @staticmethod
    async def get_all(db: AsyncSession) -> list[CriteriaTemplate]:
        result = await db.execute(
            select(CriteriaTemplateModel).order_by(
                CriteriaTemplateModel.usage_count.desc()
            )
        )
        return [_model_to_pydantic(m) for m in result.scalars().all()]

    @staticmethod
    async def get_by_id(db: AsyncSession, template_id: str) -> CriteriaTemplate | None:
        result = await db.execute(
            select(CriteriaTemplateModel).where(CriteriaTemplateModel.id == template_id)
        )
        m = result.scalar_one_or_none()
        return _model_to_pydantic(m) if m else None

    @staticmethod
    async def increment_usage(db: AsyncSession, template_id: str):
        result = await db.execute(
            select(CriteriaTemplateModel).where(CriteriaTemplateModel.id == template_id)
        )
        m = result.scalar_one_or_none()
        if m:
            m.usage_count += 1
            await db.flush()

    @staticmethod
    async def delete(db: AsyncSession, template_id: str) -> bool:
        result = await db.execute(
            select(CriteriaTemplateModel).where(CriteriaTemplateModel.id == template_id)
        )
        m = result.scalar_one_or_none()
        if not m:
            return False
        await db.delete(m)
        await db.flush()
        return True
