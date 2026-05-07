"""
Evaluator
---------
Matches each bidder's extracted values against the tender criteria.
Produces criterion-level verdicts (PASS / FAIL / MANUAL_REVIEW) and
an overall eligibility decision.

Non-negotiable rules:
- Never silently disqualify. Any ambiguity → MANUAL_REVIEW with a reason.
- Every verdict must be explainable: criterion, document, value, reason.
- Low OCR or extraction confidence → MANUAL_REVIEW, never silent FAIL.
"""

import logging
import re
from typing import Optional

from app.models.bidder import Bidder, ExtractedValue
from app.models.evaluation import (
    BidderEvaluation,
    CriterionVerdict,
    OverallStatus,
    VerdictStatus,
)
from app.models.tender import Criterion, TenderDocument

logger = logging.getLogger(__name__)

# Thresholds
LOW_CONFIDENCE_THRESHOLD = 0.55   # Below this → MANUAL_REVIEW regardless of value
OCR_REVIEW_THRESHOLD = 0.60       # Below this on an OCR'd doc → MANUAL_REVIEW


def _parse_number(value: str) -> Optional[float]:
    """Extract the first numeric value from a string."""
    if not value:
        return None
    # Remove commas, currency symbols, units
    cleaned = re.sub(r"[₹$,\s]", "", value)
    match = re.search(r"[\d]+\.?[\d]*", cleaned)
    return float(match.group()) if match else None


def _evaluate_criterion(
    criterion: Criterion,
    extracted: Optional[ExtractedValue],
) -> CriterionVerdict:
    """
    Evaluate a single criterion for a single bidder.
    Returns a CriterionVerdict with full explainability.
    """

    base = dict(
        criterion_id=criterion.id,
        criterion_label=criterion.label,
        expected_value=criterion.threshold or "Required",
        source_document=extracted.source_document if extracted else "not found",
        extracted_value=extracted.parsed_value if extracted else None,
        ocr_confidence=extracted.ocr_confidence if extracted else None,
        extraction_confidence=extracted.extraction_confidence if extracted else 0.0,
    )

    # ── Case 1: No value found at all ────────────────────────────────────────
    if not extracted or not extracted.parsed_value:
        if criterion.mandatory:
            return CriterionVerdict(
                **base,
                status=VerdictStatus.FAIL,
                reason=f"No evidence found for '{criterion.label}'. Document not submitted or value not extractable.",
            )
        else:
            return CriterionVerdict(
                **base,
                status=VerdictStatus.PASS,
                reason=f"'{criterion.label}' is optional and was not provided — treated as not applicable.",
            )

    # ── Case 2: Low confidence → Manual Review (never silent fail) ───────────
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
            reason=f"Document was scanned and OCR confidence is low ({extracted.ocr_confidence:.0%}). Value may be '{extracted.parsed_value}' but cannot be confirmed. Human verification required.",
            review_reason=f"OCR confidence {extracted.ocr_confidence:.0%} below threshold {OCR_REVIEW_THRESHOLD:.0%}",
        )

    val = extracted.parsed_value
    threshold = criterion.threshold or ""
    comparison = criterion.comparison or "exists"

    # ── Case 3: Existence check ───────────────────────────────────────────────
    if comparison == "exists":
        if val and val.lower() not in ("false", "no", "not found", "none", ""):
            return CriterionVerdict(
                **base,
                status=VerdictStatus.PASS,
                reason=f"'{criterion.label}' is present and valid: '{val}' (from {extracted.source_document}).",
            )
        return CriterionVerdict(
            **base,
            status=VerdictStatus.FAIL,
            reason=f"'{criterion.label}' was not found or is marked as invalid in the submission.",
        )

    # ── Case 4: Numeric comparison ────────────────────────────────────────────
    if comparison in ("gte", "lte", "equals"):
        bidder_num = _parse_number(val)
        threshold_num = _parse_number(threshold)

        if bidder_num is None or threshold_num is None:
            # Can't compare numerically → flag for review
            return CriterionVerdict(
                **base,
                status=VerdictStatus.MANUAL_REVIEW,
                reason=f"Could not numerically compare bidder value '{val}' against threshold '{threshold}'. Manual verification required.",
                review_reason="Numeric parsing failed — non-standard format",
            )

        if comparison == "gte":
            passed = bidder_num >= threshold_num
            return CriterionVerdict(
                **base,
                status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=(
                    f"Bidder value {val} meets the minimum requirement of {threshold}."
                    if passed else
                    f"Bidder value {val} is below the required minimum of {threshold}."
                ),
            )
        elif comparison == "lte":
            passed = bidder_num <= threshold_num
            return CriterionVerdict(
                **base,
                status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=(
                    f"Bidder value {val} is within the maximum limit of {threshold}."
                    if passed else
                    f"Bidder value {val} exceeds the maximum allowed of {threshold}."
                ),
            )
        elif comparison == "equals":
            passed = abs(bidder_num - threshold_num) < 0.01
            return CriterionVerdict(
                **base,
                status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
                reason=(
                    f"Bidder value {val} matches required value {threshold}."
                    if passed else
                    f"Bidder value {val} does not match required value {threshold}."
                ),
            )

    # ── Case 5: Contains check ────────────────────────────────────────────────
    if comparison == "contains":
        passed = threshold.lower() in val.lower()
        return CriterionVerdict(
            **base,
            status=VerdictStatus.PASS if passed else VerdictStatus.FAIL,
            reason=(
                f"'{val}' contains the required value '{threshold}'."
                if passed else
                f"'{val}' does not contain the required value '{threshold}'."
            ),
        )

    # ── Fallback: flag for review if no comparison logic matched ─────────────
    return CriterionVerdict(
        **base,
        status=VerdictStatus.MANUAL_REVIEW,
        reason=f"Comparison type '{comparison}' could not be automatically evaluated. Manual review required.",
        review_reason=f"Unsupported comparison operator: {comparison}",
    )


def evaluate_bidder(
    bidder: Bidder,
    tender: TenderDocument,
) -> BidderEvaluation:
    """
    Evaluate all criteria for a single bidder.
    Returns BidderEvaluation with criterion-level verdicts and overall status.
    """
    # Index extracted values by criterion_id for quick lookup
    value_map = {ev.criterion_id: ev for ev in bidder.extracted_values}

    verdicts = []
    for criterion in tender.criteria:
        extracted = value_map.get(criterion.id)
        verdict = _evaluate_criterion(criterion, extracted)
        verdicts.append(verdict)
        logger.debug(
            f"[{bidder.name}] {criterion.label}: {verdict.status.value} — {verdict.reason}"
        )

    # ── Overall decision ──────────────────────────────────────────────────────
    failed = [v for v in verdicts if v.status == VerdictStatus.FAIL and
              next((c for c in tender.criteria if c.id == v.criterion_id), None) and
              next(c for c in tender.criteria if c.id == v.criterion_id).mandatory]

    review = [v for v in verdicts if v.status == VerdictStatus.MANUAL_REVIEW]

    if failed:
        failed_labels = ", ".join(v.criterion_label for v in failed)
        overall = OverallStatus.NOT_ELIGIBLE
        overall_reason = f"Failed {len(failed)} mandatory criterion/criteria: {failed_labels}."
    elif review:
        review_labels = ", ".join(v.criterion_label for v in review)
        overall = OverallStatus.MANUAL_REVIEW
        overall_reason = (
            f"{len(review)} criterion/criteria require manual review: {review_labels}. "
            "Bidder cannot be automatically classified as eligible or ineligible."
        )
    else:
        overall = OverallStatus.ELIGIBLE
        overall_reason = "All mandatory criteria passed with sufficient confidence."

    logger.info(f"[{bidder.name}] Overall: {overall.value}")

    return BidderEvaluation(
        bidder_id=bidder.id,
        bidder_name=bidder.name,
        overall_status=overall,
        overall_reason=overall_reason,
        criteria_verdicts=verdicts,
    )
