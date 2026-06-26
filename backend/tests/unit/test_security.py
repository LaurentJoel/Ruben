"""Unit tests for security functions."""

import pytest
import jwt

from app.core.security import hash_password, verify_password, create_access_token, decode_token


def test_hash_deterministic():
    assert hash_password("hello") == hash_password("hello")


def test_hash_different_inputs():
    assert hash_password("hello") != hash_password("world")


def test_verify_correct():
    h = hash_password("mysecret")
    assert verify_password("mysecret", h) is True


def test_verify_wrong():
    h = hash_password("mysecret")
    assert verify_password("wrong", h) is False


def test_token_valid():
    token = create_access_token({"sub": "user-123"})
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert "exp" in payload


def test_token_expired():
    from datetime import timedelta
    import time
    import jwt as pyjwt
    from app.core.config import settings

    past_payload = {"sub": "user-123", "exp": int(time.time()) - 1}
    expired_token = pyjwt.encode(past_payload, settings.JWT_SECRET, algorithm="HS256")

    with pytest.raises(pyjwt.ExpiredSignatureError):
        decode_token(expired_token)
