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


class CriterionVerdict(BaseModel):
    criterion_id: str
    criterion_label: str
    status: VerdictStatus

    # Explainability — every field here is mandatory (non-negotiable requirement)
    source_document: str
    extracted_value: Optional[str]
    expected_value: str                 # The threshold / requirement from the tender
    reason: str                         # Plain-English explanation of the decision
    ocr_confidence: Optional[float] = None
    extraction_confidence: float = 1.0
    review_reason: Optional[str] = None  # Only set when status == MANUAL_REVIEW


class BidderEvaluation(BaseModel):
    bidder_id: str
    bidder_name: str
    overall_status: OverallStatus
    overall_reason: str
    criteria_verdicts: list[CriterionVerdict]
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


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
