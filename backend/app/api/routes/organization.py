import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import DateTime, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.auth.dependencies import get_current_user, require_role
from app.db.database import Base, get_db
from app.db.models import UserModel

router = APIRouter(prefix="/organizations", tags=["organizations"])


class OrganizationModel(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    org_type: Mapped[str] = mapped_column(String(100), default="government")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)


class OrgCreate(BaseModel):
    name: str
    org_type: str = "government"
    slug: str


class OrgResponse(BaseModel):
    id: str
    name: str
    org_type: str
    slug: str
    created_at: datetime


@router.post("/", response_model=OrgResponse, status_code=201)
async def create_organization(
    data: OrgCreate,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(require_role("admin")),
):
    existing = await db.execute(select(OrganizationModel).where(OrganizationModel.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(409, f"Organization with slug '{data.slug}' already exists.")

    org = OrganizationModel(
        name=data.name,
        org_type=data.org_type,
        slug=data.slug.lower().replace(" ", "-"),
    )
    db.add(org)
    await db.flush()
    return OrgResponse(id=org.id, name=org.name, org_type=org.org_type, slug=org.slug, created_at=org.created_at)


@router.get("/", response_model=list[OrgResponse])
async def list_organizations(
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(require_role("admin")),
):
    result = await db.execute(select(OrganizationModel).order_by(OrganizationModel.name))
    orgs = result.scalars().all()
    return [OrgResponse(id=o.id, name=o.name, org_type=o.org_type, slug=o.slug, created_at=o.created_at) for o in orgs]


@router.get("/{slug}", response_model=OrgResponse)
async def get_organization(
    slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    result = await db.execute(select(OrganizationModel).where(OrganizationModel.slug == slug))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(404, f"Organization '{slug}' not found.")
    return OrgResponse(id=org.id, name=org.name, org_type=org.org_type, slug=org.slug, created_at=org.created_at)
