import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class UserModel(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_uuid)
    email: Mapped[str] = mapped_column(String(300), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(300), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="evaluator", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TenderModel(Base):
    __tablename__ = "tenders"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_uuid)
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    issuing_authority: Mapped[str | None] = mapped_column(String(500), nullable=True)
    tender_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, default="")
    criteria: Mapped[list] = mapped_column(JSON, default=list)
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    extraction_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deadlines: Mapped[list] = mapped_column(JSON, default=list)
    estimated_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
    category: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    bidders: Mapped[list["BidderModel"]] = relationship("BidderModel", back_populates="tender", cascade="all, delete-orphan")
    evaluations: Mapped[list["EvaluationReportModel"]] = relationship("EvaluationReportModel", back_populates="tender", cascade="all, delete-orphan")


class BidderModel(Base):
    __tablename__ = "bidders"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_uuid)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    tender_id: Mapped[str] = mapped_column(String, ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    documents: Mapped[list] = mapped_column(JSON, default=list)
    extracted_values: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    tender: Mapped["TenderModel"] = relationship("TenderModel", back_populates="bidders")


class EvaluationReportModel(Base):
    __tablename__ = "evaluation_reports"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_uuid)
    tender_id: Mapped[str] = mapped_column(String, ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    tender_title: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    total_bidders: Mapped[int] = mapped_column(Integer, default=0)
    eligible_count: Mapped[int] = mapped_column(Integer, default=0)
    not_eligible_count: Mapped[int] = mapped_column(Integer, default=0)
    manual_review_count: Mapped[int] = mapped_column(Integer, default=0)
    bidder_evaluations: Mapped[list] = mapped_column(JSON, default=list)
    audit_log: Mapped[list] = mapped_column(JSON, default=list)
    conflicts: Mapped[list] = mapped_column(JSON, default=list)
    fraud_flags: Mapped[list] = mapped_column(JSON, default=list)
    top_bidder_id: Mapped[str | None] = mapped_column(String, nullable=True)
    top_bidder_score: Mapped[float] = mapped_column(Float, default=0.0)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    tender: Mapped["TenderModel"] = relationship("TenderModel", back_populates="evaluations")


class CriteriaTemplateModel(Base):
    __tablename__ = "criteria_templates"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_uuid)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="general")
    criteria: Mapped[list] = mapped_column(JSON, default=list)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
