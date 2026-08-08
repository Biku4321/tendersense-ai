import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import TenderRepository
from app.models.tender import CriteriaTemplate
from app.services.template_service import TemplateRepository

router = APIRouter(prefix="/templates", tags=["templates"])
logger = logging.getLogger(__name__)


class CreateTemplateRequest(BaseModel):
    name: str
    description: str = ""
    category: str = "general"
    tender_id: str


class TemplateResponse(BaseModel):
    id: str
    name: str
    description: str | None
    category: str
    criteria_count: int
    usage_count: int


@router.post("/", response_model=TemplateResponse, status_code=201)
async def create_template(
    body: CreateTemplateRequest,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(require_role("admin", "evaluator")),
):
    tender = await TenderRepository.get_by_id(db, body.tender_id)
    if not tender:
        raise HTTPException(404, "Tender not found")
    if not tender.criteria:
        raise HTTPException(422, "This tender has no extracted criteria to save as template.")

    template = await TemplateRepository.create(
        db, name=body.name, description=body.description,
        category=body.category, criteria=tender.criteria,
    )
    return TemplateResponse(
        id=template.id, name=template.name, description=template.description,
        category=template.category, criteria_count=len(template.criteria),
        usage_count=template.usage_count,
    )


@router.get("/", response_model=list[TemplateResponse])
async def list_templates(
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    templates = await TemplateRepository.get_all(db)
    return [
        TemplateResponse(id=t.id, name=t.name, description=t.description,
                         category=t.category, criteria_count=len(t.criteria),
                         usage_count=t.usage_count)
        for t in templates
    ]


@router.get("/{template_id}", response_model=CriteriaTemplate)
async def get_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    t = await TemplateRepository.get_by_id(db, template_id)
    if not t:
        raise HTTPException(404, "Template not found")
    await TemplateRepository.increment_usage(db, template_id)
    return t


@router.delete("/{template_id}", status_code=204)
async def delete_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(require_role("admin")),
):
    deleted = await TemplateRepository.delete(db, template_id)
    if not deleted:
        raise HTTPException(404, "Template not found")
