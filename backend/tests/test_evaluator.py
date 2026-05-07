"""
Tests for the evaluator — pure logic, no LLM or file I/O needed.
Run with: pytest tests/test_evaluator.py -v
"""

import pytest
from app.core.evaluator import _evaluate_criterion, evaluate_bidder
from app.models.bidder import Bidder, BidDocument, ExtractedValue, DocumentType
from app.models.evaluation import VerdictStatus, OverallStatus
from app.models.tender import Criterion, CriterionType, TenderDocument


def make_criterion(
    id="c1",
    label="Min Turnover",
    ctype=CriterionType.FINANCIAL,
    mandatory=True,
    threshold="5",
    comparison="gte",
) -> Criterion:
    return Criterion(
        id=id, label=label, type=ctype, mandatory=mandatory,
        raw_text="", threshold=threshold, comparison=comparison,
    )


def make_extracted(
    criterion_id="c1",
    parsed_value="8.2",
    source_document="annual_report.pdf",
    extraction_confidence=0.95,
    ocr_confidence=None,
) -> ExtractedValue:
    return ExtractedValue(
        criterion_id=criterion_id,
        raw_text="Annual turnover: ₹8.2 crore",
        parsed_value=parsed_value,
        source_document=source_document,
        extraction_confidence=extraction_confidence,
        ocr_confidence=ocr_confidence,
    )


# ── Criterion-level tests ─────────────────────────────────────────────────────

class TestEvaluateCriterion:

    def test_pass_gte(self):
        c = make_criterion(threshold="5", comparison="gte")
        ev = make_extracted(parsed_value="8.2")
        verdict = _evaluate_criterion(c, ev)
        assert verdict.status == VerdictStatus.PASS

    def test_fail_gte(self):
        c = make_criterion(threshold="5", comparison="gte")
        ev = make_extracted(parsed_value="3.1")
        verdict = _evaluate_criterion(c, ev)
        assert verdict.status == VerdictStatus.FAIL

    def test_pass_exists(self):
        c = make_criterion(threshold="valid", comparison="exists")
        ev = make_extracted(parsed_value="Valid till 2026")
        verdict = _evaluate_criterion(c, ev)
        assert verdict.status == VerdictStatus.PASS

    def test_fail_exists_missing(self):
        c = make_criterion(threshold="valid", comparison="exists", mandatory=True)
        verdict = _evaluate_criterion(c, None)
        assert verdict.status == VerdictStatus.FAIL

    def test_optional_missing_is_pass(self):
        c = make_criterion(mandatory=False, threshold="valid", comparison="exists")
        verdict = _evaluate_criterion(c, None)
        assert verdict.status == VerdictStatus.PASS

    def test_low_extraction_confidence_triggers_review(self):
        c = make_criterion(threshold="5", comparison="gte")
        ev = make_extracted(parsed_value="5.5", extraction_confidence=0.30)
        verdict = _evaluate_criterion(c, ev)
        assert verdict.status == VerdictStatus.MANUAL_REVIEW
        assert verdict.review_reason is not None

    def test_low_ocr_confidence_triggers_review(self):
        c = make_criterion(threshold="5", comparison="gte")
        ev = make_extracted(parsed_value="5.5", ocr_confidence=0.40)
        verdict = _evaluate_criterion(c, ev)
        assert verdict.status == VerdictStatus.MANUAL_REVIEW

    def test_verdict_has_explainability_fields(self):
        c = make_criterion()
        ev = make_extracted()
        verdict = _evaluate_criterion(c, ev)
        assert verdict.criterion_id
        assert verdict.criterion_label
        assert verdict.source_document
        assert verdict.reason
        assert verdict.expected_value


# ── Overall bidder evaluation tests ──────────────────────────────────────────

def make_tender(criteria: list[Criterion]) -> TenderDocument:
    return TenderDocument(
        id="t1", filename="tender.pdf",
        raw_text="", criteria=criteria,
    )


def make_bidder(name: str, values: list[ExtractedValue]) -> Bidder:
    return Bidder(
        id="b1", name=name,
        documents=[BidDocument(filename="doc.pdf", doc_type=DocumentType.PDF_TEXT, raw_text="")],
        extracted_values=values,
    )


class TestEvaluateBidder:

    def test_all_pass_is_eligible(self):
        criteria = [
            make_criterion("c1", threshold="5", comparison="gte"),
            make_criterion("c2", label="GST", threshold="valid", comparison="exists"),
        ]
        values = [
            make_extracted("c1", "8.0"),
            make_extracted("c2", "Valid", source_document="gst.pdf"),
        ]
        tender = make_tender(criteria)
        bidder = make_bidder("Good Bidder", values)
        result = evaluate_bidder(bidder, tender)
        assert result.overall_status == OverallStatus.ELIGIBLE

    def test_one_mandatory_fail_is_not_eligible(self):
        criteria = [
            make_criterion("c1", threshold="5", comparison="gte"),
            make_criterion("c2", label="GST", threshold="valid", comparison="exists"),
        ]
        values = [
            make_extracted("c1", "2.0"),   # below threshold
            make_extracted("c2", "Valid", source_document="gst.pdf"),
        ]
        tender = make_tender(criteria)
        bidder = make_bidder("Weak Bidder", values)
        result = evaluate_bidder(bidder, tender)
        assert result.overall_status == OverallStatus.NOT_ELIGIBLE

    def test_low_confidence_triggers_manual_review(self):
        criteria = [make_criterion("c1", threshold="5", comparison="gte")]
        values = [make_extracted("c1", "5.1", extraction_confidence=0.30)]
        tender = make_tender(criteria)
        bidder = make_bidder("Ambiguous Bidder", values)
        result = evaluate_bidder(bidder, tender)
        assert result.overall_status == OverallStatus.MANUAL_REVIEW

    def test_report_has_all_criterion_verdicts(self):
        criteria = [
            make_criterion("c1", threshold="5", comparison="gte"),
            make_criterion("c2", label="GST", threshold="valid", comparison="exists"),
        ]
        values = [
            make_extracted("c1", "7.0"),
            make_extracted("c2", "Valid", source_document="gst.pdf"),
        ]
        tender = make_tender(criteria)
        bidder = make_bidder("Full Bidder", values)
        result = evaluate_bidder(bidder, tender)
        assert len(result.criteria_verdicts) == len(criteria)
