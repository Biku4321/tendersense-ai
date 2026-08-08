import re
from app.models.tender import Criterion, TenderDocument
from app.models.evaluation import TenderConflict, ConflictSeverity


def _parse_num(val: str) -> float | None:
    if not val:
        return None
    m = re.search(r"[\d]+\.?[\d]*", re.sub(r"[₹$,\s]", "", val))
    return float(m.group()) if m else None


def detect_conflicts(tender: TenderDocument) -> list[TenderConflict]:
    conflicts: list[TenderConflict] = []
    criteria = tender.criteria

    for i, a in enumerate(criteria):
        for j, b in enumerate(criteria):
            if i >= j:
                continue

            if a.type == b.type and a.label.lower() == b.label.lower():
                an = _parse_num(a.threshold or "")
                bn = _parse_num(b.threshold or "")
                if an and bn and abs(an - bn) / max(an, bn) > 0.1:
                    conflicts.append(TenderConflict(
                        criteria_ids=[a.id, b.id],
                        criteria_labels=[a.label, b.label],
                        severity=ConflictSeverity.CRITICAL,
                        description=f"Duplicate criterion '{a.label}' with conflicting thresholds: '{a.threshold}' vs '{b.threshold}'.",
                        suggestion="Remove duplicate or clarify which threshold applies.",
                    ))

            if a.type.value == "financial" and b.type.value == "financial":
                an = _parse_num(a.threshold or "")
                bn = _parse_num(b.threshold or "")
                if an and bn:
                    if "turnover" in a.label.lower() and "emd" in b.label.lower():
                        ratio = bn / an if an > 0 else 0
                        if ratio > 0.15:
                            conflicts.append(TenderConflict(
                                criteria_ids=[a.id, b.id],
                                criteria_labels=[a.label, b.label],
                                severity=ConflictSeverity.WARNING,
                                description=f"EMD ({b.threshold}) is {ratio:.0%} of turnover requirement ({a.threshold}). This ratio is unusually high and may deter bidders.",
                                suggestion="Consider reducing EMD to 2-5% of turnover requirement per standard procurement guidelines.",
                            ))

            if a.mandatory and b.mandatory:
                a_text = (a.raw_text + " " + (a.notes or "")).lower()
                b_text = (b.raw_text + " " + (b.notes or "")).lower()
                startup_keywords = ["startup", "new company", "registered after", "incorporated after"]
                experience_keywords = ["years of experience", "completed projects", "prior work"]
                a_startup = any(k in a_text for k in startup_keywords)
                b_experience = any(k in b_text for k in experience_keywords)
                if a_startup and b_experience:
                    conflicts.append(TenderConflict(
                        criteria_ids=[a.id, b.id],
                        criteria_labels=[a.label, b.label],
                        severity=ConflictSeverity.CRITICAL,
                        description=f"Contradiction: '{a.label}' favors startups/new companies but '{b.label}' requires prior experience that startups cannot have.",
                        suggestion="Clarify whether new companies are eligible. Consider adding a waiver clause.",
                    ))

            neg_keywords = ["not required", "no certification", "waived", "exempted"]
            pos_keywords = ["mandatory", "required", "compulsory", "must have"]
            if a.id != b.id and a.label.lower() in b.raw_text.lower():
                b_lower = b.raw_text.lower()
                if any(k in b_lower for k in neg_keywords) and a.mandatory:
                    conflicts.append(TenderConflict(
                        criteria_ids=[a.id, b.id],
                        criteria_labels=[a.label, b.label],
                        severity=ConflictSeverity.WARNING,
                        description=f"'{b.label}' appears to waive '{a.label}' which is marked mandatory elsewhere.",
                        suggestion="Reconcile mandatory status of '{a.label}' across all clauses.",
                    ))

    return conflicts
