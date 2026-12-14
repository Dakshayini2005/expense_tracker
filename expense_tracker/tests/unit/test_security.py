"""Password hashing and JWT tests."""

from datetime import timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_is_not_plain_text_and_verifies():
    hashed = hash_password("Secret123")
    assert "Secret123" not in hashed
    assert hashed.startswith("$argon2")
    assert verify_password("Secret123", hashed) is True
    assert verify_password("secret123", hashed) is False


def test_same_password_gets_different_hashes():
    assert hash_password("Secret123") != hash_password("Secret123")


def test_verify_handles_garbage_hash():
    assert verify_password("anything", "not-a-hash") is False


def test_token_round_trip():
    assert decode_access_token(create_access_token(42)) == "42"


def test_expired_token_is_rejected():
    token = create_access_token(1, expires_delta=timedelta(seconds=-1))
    with pytest.raises(AuthenticationError):
        decode_access_token(token)


def test_tampered_or_foreign_tokens_are_rejected():
    token = create_access_token(1)
    with pytest.raises(AuthenticationError):
        decode_access_token(token[:-2] + "xx")

    forged = jwt.encode(
        {"sub": "1", "exp": 9999999999}, "a-different-secret-key-of-32-chars!!", algorithm="HS256"
    )
    with pytest.raises(AuthenticationError):
        decode_access_token(forged)

    unsigned = jwt.encode({"sub": "1"}, get_settings().secret_key, algorithm="HS256")
    with pytest.raises(AuthenticationError):  # no expiry claim
        decode_access_token(unsigned)
