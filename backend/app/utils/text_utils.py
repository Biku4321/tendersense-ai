"""Text normalisation helpers used across the pipeline."""

import re


def normalise_whitespace(text: str) -> str:
    """Collapse multiple spaces/newlines into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def extract_inr_amount(text: str) -> float | None:
    """
    Parse Indian currency amounts from strings.
    Handles: ₹5 crore, Rs. 8.2 Cr, INR 50 lakh, 5,00,000
    Returns value normalised to crore.
    """
    text = text.lower().replace(",", "")
    crore_match = re.search(r"([\d]+\.?[\d]*)\s*cr(?:ore)?", text)
    if crore_match:
        return float(crore_match.group(1))
    lakh_match = re.search(r"([\d]+\.?[\d]*)\s*lakh", text)
    if lakh_match:
        return round(float(lakh_match.group(1)) / 100, 4)
    plain_match = re.search(r"[\d]+\.?[\d]*", text)
    if plain_match:
        return float(plain_match.group())
    return None


def truncate(text: str, max_chars: int = 200) -> str:
    return text[:max_chars] + "…" if len(text) > max_chars else text
