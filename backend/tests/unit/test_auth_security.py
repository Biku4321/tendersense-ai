import time
import pytest
from jose import jwt

from app.auth.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
)
from app.config import settings


class TestPasswordHashing:

    def test_hash_is_not_plain_text(self):
        hashed = hash_password("mypassword")
        assert hashed != "mypassword"
        assert len(hashed) > 20

    def test_correct_password_verifies(self):
        hashed = hash_password("secret123")
        assert verify_password("secret123", hashed) is True

    def test_wrong_password_fails(self):
        hashed = hash_password("secret123")
        assert verify_password("wrong", hashed) is False

    def test_empty_password_verifies(self):
        hashed = hash_password("")
        assert verify_password("", hashed) is True

    def test_same_password_different_hashes(self):
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2
        assert verify_password("same", h1)
        assert verify_password("same", h2)

    def test_unicode_password(self):
        password = "पासवर्ड🔒"
        hashed = hash_password(password)
        assert verify_password(password, hashed)


class TestJWTTokens:

    def test_access_token_structure(self):
        token = create_access_token("user-123", "evaluator")
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm]
        )
        assert payload["sub"] == "user-123"
        assert payload["role"] == "evaluator"
        assert payload["type"] == "access"
        assert "exp" in payload

    def test_refresh_token_type(self):
        token = create_refresh_token("user-456")
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm]
        )
        assert payload["type"] == "refresh"
        assert payload["sub"] == "user-456"
        assert "role" not in payload  

    def test_decode_token_valid(self):
        """Valid token decode hona chahiye."""
        token = create_access_token("user-789", "admin")
        payload = decode_token(token)
        assert payload["sub"] == "user-789"
        assert payload["role"] == "admin"

    def test_decode_tampered_token_fails(self):
        """Tampered token → ValueError."""
        token = create_access_token("user-1", "admin")
        tampered = token[:-5] + "XXXXX"  
        with pytest.raises(ValueError, match="Invalid token"):
            decode_token(tampered)

    def test_decode_wrong_secret_fails(self):
        bad_token = jwt.encode(
            {"sub": "user-1", "role": "admin", "type": "access"},
            "wrong-secret",
            algorithm="HS256"
        )
        with pytest.raises(ValueError):
            decode_token(bad_token)

    def test_access_token_expires_later_than_refresh(self):
        access = create_access_token("u", "evaluator")
        refresh = create_refresh_token("u")

        access_exp = jwt.decode(access, settings.secret_key, algorithms=[settings.jwt_algorithm])["exp"]
        refresh_exp = jwt.decode(refresh, settings.secret_key, algorithms=[settings.jwt_algorithm])["exp"]

        assert refresh_exp > access_exp

    def test_different_users_different_tokens(self):
        t1 = create_access_token("user-A", "evaluator")
        t2 = create_access_token("user-B", "evaluator")
        assert t1 != t2
