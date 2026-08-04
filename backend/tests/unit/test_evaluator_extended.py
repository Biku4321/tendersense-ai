import pytest
from app.core.evaluator import _evaluate_criterion, evaluate_bidder, _parse_number
from app.models.bidder import Bidder, BidDocument, ExtractedValue, DocumentType
from app.models.evaluation import VerdictStatus, OverallStatus
from app.models.tender import Criterion, CriterionType, TenderDocument


def criterion(
    id="c1", label="Turnover", mandatory=True,
    threshold="50", comparison="gte",
    ctype=CriterionType.FINANCIAL,
) -> Criterion:
    return Criterion(
        id=id, label=label, type=ctype,
        mandatory=mandatory, raw_text="",
        threshold=threshold, comparison=comparison,
    )


def extracted(
    cid="c1", value="75", confidence=0.92, ocr=None,
    source="doc.pdf",
) -> ExtractedValue:
    return ExtractedValue(
        criterion_id=cid, raw_text="",
        parsed_value=value, source_document=source,
        extraction_confidence=confidence, ocr_confidence=ocr,
    )


def tender_with(*criteria) -> TenderDocument:
    return TenderDocument(id="t1", filename="t.pdf", raw_text="", criteria=list(criteria))


def bidder_with(*values, name="Bidder Co") -> Bidder:
    return Bidder(
        id="b1", name=name,
        documents=[BidDocument(filename="d.pdf", doc_type=DocumentType.PDF_TEXT, raw_text="")],
        extracted_values=list(values),
    )


class TestParseNumber:

    def test_plain_integer(self):
        assert _parse_number("50") == 50.0

    def test_decimal(self):
        assert _parse_number("5.25") == 5.25

    def test_with_rupee_symbol(self):
        assert _parse_number("₹50 lakh") == 50.0

    def test_with_commas(self):
        assert _parse_number("1,50,000") == 150000.0

    def test_none_input(self):
        assert _parse_number(None) is None

    def test_empty_string(self):
        assert _parse_number("") is None

    def test_no_numbers(self):
        assert _parse_number("valid certificate") is None

    def test_crore_text(self):
        assert _parse_number("5 crore") == 5.0



class TestCriterionEdgeCases:

    def test_lte_pass(self):
        c = criterion(threshold="100", comparison="lte")
        e = extracted(value="80")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.PASS

    def test_lte_fail(self):
        c = criterion(threshold="100", comparison="lte")
        e = extracted(value="150")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.FAIL

    def test_equals_pass(self):
        c = criterion(threshold="3", comparison="equals")
        e = extracted(value="3")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.PASS

    def test_equals_fail(self):
        c = criterion(threshold="3", comparison="equals")
        e = extracted(value="2")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.FAIL

    def test_contains_pass(self):
        c = criterion(threshold="ISO 9001", comparison="contains")
        e = extracted(value="Certified ISO 9001:2015")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.PASS

    def test_contains_fail(self):
        c = criterion(threshold="ISO 9001", comparison="contains")
        e = extracted(value="ISO 14001 certified")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.FAIL

    def test_boundary_exactly_equal_gte(self):
        c = criterion(threshold="50", comparison="gte")
        e = extracted(value="50")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.PASS

    def test_confidence_exactly_at_threshold(self):
        c = criterion(threshold="50", comparison="gte")
        e = extracted(value="75", confidence=0.55)
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.PASS  

    def test_confidence_just_below_threshold(self):
        c = criterion(threshold="50", comparison="gte")
        e = extracted(value="75", confidence=0.54)
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.MANUAL_REVIEW

    def test_non_parseable_values_go_to_review(self):
        c = criterion(threshold="five crore", comparison="gte")
        e = extracted(value="seven crore")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.MANUAL_REVIEW

    def test_exists_with_false_value(self):
        c = criterion(threshold="valid", comparison="exists")
        e = extracted(value="false")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.FAIL

    def test_exists_with_none_value(self):
        """'none' string → FAIL for exists check."""
        c = criterion(threshold="valid", comparison="exists")
        e = extracted(value="none")
        v = _evaluate_criterion(c, e)
        assert v.status == VerdictStatus.FAIL

    def test_verdict_always_has_reason(self):
        c = criterion()
        e = extracted()
        v = _evaluate_criterion(c, e)
        assert v.reason
        assert len(v.reason) > 10  

    def test_verdict_has_expected_value(self):
        c = criterion(threshold="50", comparison="gte")
        e = extracted(value="75")
        v = _evaluate_criterion(c, e)
        assert v.expected_value == "50"



class TestEvaluateBidderOverall:

    def test_optional_fail_does_not_block_eligibility(self):
        c_mandatory = criterion("c1", mandatory=True, threshold="50", comparison="gte")
        c_optional = criterion("c2", label="Bonus", mandatory=False,
                               threshold="valid", comparison="exists")
        t = tender_with(c_mandatory, c_optional)
        b = bidder_with(
            extracted("c1", "75"),
            extracted("c2", None),  
        )
        result = evaluate_bidder(b, t)
        assert result.overall_status == OverallStatus.ELIGIBLE

    def test_multiple_mandatory_fails(self):
        c1 = criterion("c1", label="Turnover", mandatory=True, threshold="50", comparison="gte")
        c2 = criterion("c2", label="GST", mandatory=True, threshold="valid", comparison="exists")
        t = tender_with(c1, c2)
        b = bidder_with(
            extracted("c1", "20"),   
            extracted("c2", None),   
        )
        result = evaluate_bidder(b, t)
        assert result.overall_status == OverallStatus.NOT_ELIGIBLE
        assert "Turnover" in result.overall_reason or "GST" in result.overall_reason

    def test_review_overrides_pass_but_not_fail(self):
        c1 = criterion("c1", threshold="50", comparison="gte")
        c2 = criterion("c2", label="GST", threshold="valid", comparison="exists")
        t = tender_with(c1, c2)
        b = bidder_with(
            extracted("c1", "75", confidence=0.30),  
            extracted("c2", "Valid"),                 
        )
        result = evaluate_bidder(b, t)
        assert result.overall_status == OverallStatus.MANUAL_REVIEW

    def test_verdict_count_matches_criteria_count(self):
        criteria = [criterion(f"c{i}", label=f"C{i}") for i in range(5)]
        values = [extracted(f"c{i}", "75") for i in range(5)]
        t = tender_with(*criteria)
        b = bidder_with(*values)
        result = evaluate_bidder(b, t)
        assert len(result.criteria_verdicts) == 5

    def test_empty_criteria_is_eligible(self):
        t = tender_with()  
        b = bidder_with()
        result = evaluate_bidder(b, t)
        assert result.overall_status == OverallStatus.ELIGIBLE

    def test_bidder_name_in_result(self):
        t = tender_with(criterion())
        b = bidder_with(extracted(), name="ACME Corp")
        result = evaluate_bidder(b, t)
        assert result.bidder_name == "ACME Corp"
