from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime


class VerdictStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    MANUAL_REVIEW = "manual_review"


class OverallStatus(str, Enum):
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"
    MANUAL_REVIEW = "manual_review"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class CriterionVerdict(BaseModel):
    criterion_id: str
    criterion_label: str
    status: VerdictStatus
    source_document: str
    extracted_value: Optional[str]
    expected_value: str
    reason: str
    ocr_confidence: Optional[float] = None
    extraction_confidence: float = 1.0
    review_reason: Optional[str] = None
    score_contribution: float = 0.0


class BidderEvaluation(BaseModel):
    bidder_id: str
    bidder_name: str
    overall_status: OverallStatus
    overall_reason: str
    criteria_verdicts: list[CriterionVerdict]
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)
    score: float = 0.0
    risk_level: RiskLevel = RiskLevel.MEDIUM
    recommendation: str = ""
    pass_count: int = 0
    fail_count: int = 0
    review_count: int = 0


class ConflictSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class TenderConflict(BaseModel):
    criteria_ids: list[str]
    criteria_labels: list[str]
    severity: ConflictSeverity
    description: str
    suggestion: str


class FraudFlag(BaseModel):
    bidder_ids: list[str]
    bidder_names: list[str]
    flag_type: str
    description: str
    similarity_score: float


class EvaluationReport(BaseModel):
    id: str
    tender_id: str
    tender_title: Optional[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    total_bidders: int
    eligible_count: int
    not_eligible_count: int
    manual_review_count: int
    bidder_evaluations: list[BidderEvaluation]
    audit_log: list[dict] = Field(default_factory=list)
    conflicts: list[TenderConflict] = Field(default_factory=list)
    fraud_flags: list[FraudFlag] = Field(default_factory=list)
    top_bidder_id: Optional[str] = None
    top_bidder_score: float = 0.0
