import logging
import re
from typing import Optional

from app.models.bidder import Bidder, ExtractedValue
from app.models.evaluation import (
    BidderEvaluation,
    CriterionVerdict,
    OverallStatus,
    RiskLevel,
    VerdictStatus,
)
from app.models.tender import Criterion, TenderDocument

logger = logging.getLogger(__name__)

LOW_CONFIDENCE_THRESHOLD = 0.55
OCR_REVIEW_THRESHOLD = 0.60


def _parse_number(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    cleaned = re.sub(r"[₹$,\s]", "", str(value))
    match = re.search(r"[\d]+\.?[\d]*", cleaned)
    return float(match.group()) if match else None


def _compute_score(verdicts: list[CriterionVerdict], criteria: list[Criterion]) -> float:
    if not verdicts:
        return 0.0
    crit_map = {c.id: c for c in criteria}
    total_weight = sum(crit_map.get(v.criterion_id, Criterion(
        id=v.criterion_id, label=v.criterion_label,
        type="other", raw_text="", mandatory=True
    )).weight for v in verdicts)
    if total_weight == 0:
        return 0.0
    earned = 0.0
    for v in verdicts:
        crit = crit_map.get(v.criterion_id)
        weight = crit.weight if crit else 1.0
        if v.status == VerdictStatus.PASS:
            val = _parse_number(v.extracted_value)
            threshold = _parse_number(v.expected_value)
            if val and threshold and threshold > 0:
                ratio = min(val / threshold, 3.0)
                contribution = weight * (0.7 + 0.3 * min(ratio - 1.0, 1.0))
            else:
                contribution = weight
            v.score_contribution = round(contribution / total_weight * 100, 1)
            earned += contribution
        elif v.status == VerdictStatus.MANUAL_REVIEW:
            contribution = weight * 0.5
            v.score_contribution = round(contribution / total_weight * 100, 1)
            earned += contribution
    return round((earned / total_weight) * 100, 1)


def _compute_risk(score: float, verdicts: list[CriterionVerdict], criteria: list[Criterion]) -> RiskLevel:
    mandatory_fails = sum(
        1 for v in verdicts
        if v.status == VerdictStatus.FAIL
        and any(c.id == v.criterion_id and c.mandatory for c in criteria)
    )
    review_count = sum(1 for v in verdicts if v.status == VerdictStatus.MANUAL_REVIEW)
    if mandatory_fails > 0:
        return RiskLevel.HIGH
    if score >= 80 and review_count == 0:
        return RiskLevel.LOW
    if score >= 60 and review_count <= 1:
        return RiskLevel.LOW
    if score >= 40:
        return RiskLevel.MEDIUM
    return RiskLevel.HIGH


def _build_recommendation(status: OverallStatus, score: float, risk: RiskLevel) -> str:
    if status == OverallStatus.NOT_ELIGIBLE:
        return "Do not shortlist. Fails mandatory eligibility requirements."
    if status == OverallStatus.MANUAL_REVIEW:
        return "Requires human review before decision. Do not auto-shortlist."
    if score >= 85 and risk == RiskLevel.LOW:
        return "Strongly recommend. Exceeds requirements with low risk."
    if score >= 70:
        return "Recommend. Meets all requirements adequately."
    return "Eligible but marginal. Consider with caution."


def _evaluate_criterion(
    criterion: Criterion,
    extracted: Optional[ExtractedValue],
) -> CriterionVerdict:
    base = dict(
        criterion_id=criterion.id,
        criterion_label=criterion.label,
        expected_value=criterion.threshold or "Required",
        source_document=extracted.source_document if extracted else "not found",
        extracted_value=extracted.parsed_value if extracted else None,
        ocr_confidence=extracted.ocr_confidence if extracted else None,
        extraction_confidence=extracted.extraction_confidence if extracted else 0.0,
        score_contribution=0.0,
    )

    if not extracted or not extracted.parsed_value:
        if criterion.mandatory:
            return CriterionVerdict(
                **base,
                status=VerdictStatus.FAIL,
                reason=f"No evidence found for '{criterion.label}'. Document not submitted or value not extractable.",
            )
        return CriterionVerdict(
            **base,
            status=VerdictStatus.PASS,
            reason=f"'{criterion.label}' is optional and was not provided — treated as not applicable.",
        )

    if extracted.extraction_confidence < LOW_CONFIDENCE_THRESHOLD:
        return CriterionVerdict(
            **base,
            status=VerdictStatus.MANUAL_REVIEW,
            reason=f"Value found ('{extracted.parsed_value}') but extraction confidence is low ({extracted.extraction_confidence:.0%}). Human verification required.",
            review_reason=f"Extraction confidence {extracted.extraction_confidence:.0%} below threshold {LOW_CONFIDENCE_THRESHOLD:.0%}",
        )

    if extracted.ocr_confidence is not None and extracted.ocr_confidence < OCR_REVIEW_THRESHOLD:
        return CriterionVerdict(
            **base,
            status=VerdictStatus.MANUAL_REVIEW,
            reason=f"Document was scanned and OCR confidence is low ({extracted.ocr_confidence:.0%}). Value may be '{extracted.parsed_value}' but cannot be confirmed.",
            review_reason=f"OCR confidence {extracted.ocr_confidence:.0%} below threshold {OCR_REVIEW_THRESHOLD:.0%}",
        )

    val = extracted.parsed_value
    threshold = criterion.threshold or ""
    comparison = criterion.comparison or "exists"

    if comparison == "exists":
        if val and val.lower() not in ("false", "no", "not found", "none", ""):
            return CriterionVerdict(**base, status=VerdictStatus.PASS, reason=f"'{criterion.label}' is present and valid: '{val}'.")
        return CriterionVerdict(**base, status=VerdictStatus.FAIL, reason=f"'{criterion.label}' was not found or is marked invalid.")

    if comparison in ("gte", "lte", "equals"):
        bidder_num = _parse_number(val)
        threshold_num = _parse_number(threshold)
        if bidder_num is None or threshold_num is None:
            return CriterionVerdict(
                **base, status=VerdictStatus.MANUAL_REVIEW,
                reason=f"Could not numerically compare '{val}' against '{threshold}'. Manual verification required.",
                review_reason="Numeric parsing failed",
            )
        if comparison == "gte":
            passed = bidder_num >= threshold_num
            return CriterionVerdict(**base, status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=f"Bidder value {val} {'meets' if passed else 'is below'} minimum requirement of {threshold}.")
        if comparison == "lte":
            passed = bidder_num <= threshold_num
            return CriterionVerdict(**base, status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=f"Bidder value {val} {'is within' if passed else 'exceeds'} maximum limit of {threshold}.")
        if comparison == "equals":
            passed = abs(bidder_num - threshold_num) < 0.01
            return CriterionVerdict(**base, status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=f"Bidder value {val} {'matches' if passed else 'does not match'} required value {threshold}.")

    if comparison == "contains":
        passed = threshold.lower() in val.lower()
        return CriterionVerdict(**base, status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
            reason=f"'{val}' {'contains' if passed else 'does not contain'} required value '{threshold}'.")

    return CriterionVerdict(
        **base, status=VerdictStatus.MANUAL_REVIEW,
        reason=f"Comparison type '{comparison}' could not be automatically evaluated.",
        review_reason=f"Unsupported operator: {comparison}",
    )


def evaluate_bidder(bidder: Bidder, tender: TenderDocument) -> BidderEvaluation:
    value_map = {ev.criterion_id: ev for ev in bidder.extracted_values}
    verdicts = []
    for criterion in tender.criteria:
        verdict = _evaluate_criterion(criterion, value_map.get(criterion.id))
        verdicts.append(verdict)

    mandatory_fails = [
        v for v in verdicts
        if v.status == VerdictStatus.FAIL
        and any(c.id == v.criterion_id and c.mandatory for c in tender.criteria)
    ]
    reviews = [v for v in verdicts if v.status == VerdictStatus.MANUAL_REVIEW]
    passes = [v for v in verdicts if v.status == VerdictStatus.PASS]

    if mandatory_fails:
        labels = ", ".join(v.criterion_label for v in mandatory_fails)
        overall = OverallStatus.NOT_ELIGIBLE
        overall_reason = f"Failed {len(mandatory_fails)} mandatory criterion/criteria: {labels}."
    elif reviews:
        labels = ", ".join(v.criterion_label for v in reviews)
        overall = OverallStatus.MANUAL_REVIEW
        overall_reason = f"{len(reviews)} criterion/criteria require manual review: {labels}."
    else:
        overall = OverallStatus.ELIGIBLE
        overall_reason = "All mandatory criteria passed with sufficient confidence."

    score = _compute_score(verdicts, tender.criteria)
    risk = _compute_risk(score, verdicts, tender.criteria)
    recommendation = _build_recommendation(overall, score, risk)

    return BidderEvaluation(
        bidder_id=bidder.id,
        bidder_name=bidder.name,
        overall_status=overall,
        overall_reason=overall_reason,
        criteria_verdicts=verdicts,
        score=score,
        risk_level=risk,
        recommendation=recommendation,
        pass_count=len(passes),
        fail_count=len(mandatory_fails),
        review_count=len(reviews),
    )
