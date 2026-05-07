"""
Tests for text utilities and file helpers — no external dependencies.
Run with: pytest tests/test_utils.py -v
"""

from app.utils.text_utils import normalise_whitespace, extract_inr_amount, truncate
from app.utils.file_utils import is_allowed_file, file_sha256, human_readable_size


class TestTextUtils:

    def test_normalise_whitespace(self):
        assert normalise_whitespace("hello   world\n\nfoo") == "hello world foo"

    def test_extract_inr_crore(self):
        assert extract_inr_amount("₹8.2 crore") == 8.2

    def test_extract_inr_cr(self):
        assert extract_inr_amount("Rs. 5 Cr") == 5.0

    def test_extract_inr_lakh(self):
        result = extract_inr_amount("50 lakh")
        assert result == 0.5  # 50 lakh = 0.5 crore

    def test_extract_inr_none(self):
        assert extract_inr_amount("not a number") is None

    def test_truncate_short(self):
        assert truncate("hello", 100) == "hello"

    def test_truncate_long(self):
        result = truncate("a" * 300, 200)
        assert result.endswith("…")
        assert len(result) == 201


class TestFileUtils:

    def test_allowed_pdf(self):
        assert is_allowed_file("tender.pdf") is True

    def test_allowed_image(self):
        assert is_allowed_file("certificate.jpg") is True

    def test_disallowed_exe(self):
        assert is_allowed_file("malware.exe") is False

    def test_sha256_deterministic(self):
        data = b"test content"
        assert file_sha256(data) == file_sha256(data)
        assert len(file_sha256(data)) == 64

    def test_human_readable_size(self):
        assert human_readable_size(1024) == "1.0 KB"
        assert human_readable_size(1024 * 1024) == "1.0 MB"
