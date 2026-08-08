import hashlib
import re
from difflib import SequenceMatcher
from app.models.bidder import Bidder
from app.models.evaluation import FraudFlag


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _extract_phones(text: str) -> set[str]:
    return set(re.findall(r"\b(?:\+91|0)?[6-9]\d{9}\b", re.sub(r"[\s\-]", "", text)))


def _extract_emails(text: str) -> set[str]:
    return set(re.findall(r"[\w.\-+]+@[\w\-]+\.[a-z]{2,}", text.lower()))


def _extract_reg_numbers(text: str) -> set[str]:
    patterns = [
        r"\b[A-Z]{2}\d{5,}\b",
        r"\bCIN[:\s]*[A-Z0-9]{21}\b",
        r"\bGST[:\s]*[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}\b",
        r"\bPAN[:\s]*[A-Z]{5}[0-9]{4}[A-Z]{1}\b",
    ]
    found = set()
    for p in patterns:
        found.update(re.findall(p, text.upper()))
    return found


def _doc_fingerprint(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text.lower().strip())
    normalized = re.sub(r"\b\d{4,}\b", "NUM", normalized)
    return hashlib.sha256(normalized[:2000].encode()).hexdigest()


def detect_fraud(bidders: list[Bidder]) -> list[FraudFlag]:
    flags: list[FraudFlag] = []
    n = len(bidders)

    all_texts = []
    for b in bidders:
        combined = " ".join(d.raw_text for d in b.documents)
        all_texts.append(combined)

    for i in range(n):
        for j in range(i + 1, n):
            a, b = bidders[i], bidders[j]
            ta, tb = all_texts[i], all_texts[j]

            phones_a = _extract_phones(ta)
            phones_b = _extract_phones(tb)
            common_phones = phones_a & phones_b
            if common_phones:
                flags.append(FraudFlag(
                    bidder_ids=[a.id, b.id],
                    bidder_names=[a.name, b.name],
                    flag_type="shared_contact",
                    description=f"Bidders '{a.name}' and '{b.name}' share phone number(s): {', '.join(common_phones)}. Possible bid coordination.",
                    similarity_score=1.0,
                ))

            emails_a = _extract_emails(ta)
            emails_b = _extract_emails(tb)
            common_emails = emails_a & emails_b
            if common_emails:
                flags.append(FraudFlag(
                    bidder_ids=[a.id, b.id],
                    bidder_names=[a.name, b.name],
                    flag_type="shared_email",
                    description=f"Bidders '{a.name}' and '{b.name}' share email address(es): {', '.join(common_emails)}.",
                    similarity_score=1.0,
                ))

            regs_a = _extract_reg_numbers(ta)
            regs_b = _extract_reg_numbers(tb)
            common_regs = regs_a & regs_b
            if common_regs:
                flags.append(FraudFlag(
                    bidder_ids=[a.id, b.id],
                    bidder_names=[a.name, b.name],
                    flag_type="shared_registration",
                    description=f"Bidders '{a.name}' and '{b.name}' share registration/GST/PAN number(s): {', '.join(common_regs)}. Possible shell companies.",
                    similarity_score=1.0,
                ))

            fp_a = _doc_fingerprint(ta)
            fp_b = _doc_fingerprint(tb)
            if fp_a == fp_b and ta:
                flags.append(FraudFlag(
                    bidder_ids=[a.id, b.id],
                    bidder_names=[a.name, b.name],
                    flag_type="identical_documents",
                    description=f"Documents from '{a.name}' and '{b.name}' appear to be identical (same content fingerprint). Possible document fabrication.",
                    similarity_score=1.0,
                ))
            else:
                sim = _similarity(ta[:3000], tb[:3000])
                if sim > 0.85 and ta:
                    flags.append(FraudFlag(
                        bidder_ids=[a.id, b.id],
                        bidder_names=[a.name, b.name],
                        flag_type="highly_similar_documents",
                        description=f"Documents from '{a.name}' and '{b.name}' are {sim:.0%} similar. Possible coordinated bid.",
                        similarity_score=round(sim, 3),
                    ))

            name_sim = _similarity(a.name, b.name)
            if 0.7 < name_sim < 1.0:
                flags.append(FraudFlag(
                    bidder_ids=[a.id, b.id],
                    bidder_names=[a.name, b.name],
                    flag_type="similar_company_names",
                    description=f"Company names '{a.name}' and '{b.name}' are {name_sim:.0%} similar. Verify these are distinct entities.",
                    similarity_score=round(name_sim, 3),
                ))

    return flags
