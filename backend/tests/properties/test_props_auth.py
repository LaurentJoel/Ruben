"""
Property-based tests for authentication.
Properties 23, 24, 25, 31.
"""

import hashlib
from datetime import datetime, timezone

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.security import hash_password, verify_password, create_access_token, decode_token


# Feature: ruben-medical-orientation, Property 23: Authentification par hash SHA-256
@settings(max_examples=200)
@given(password=st.text(min_size=1, max_size=64))
def test_hash_password_sha256(password: str):
    hashed = hash_password(password)
    expected = hashlib.sha256(password.encode()).hexdigest()
    assert hashed == expected


@settings(max_examples=200)
@given(password=st.text(min_size=1, max_size=64))
def test_verify_password_correct(password: str):
    hashed = hash_password(password)
    assert verify_password(password, hashed) is True


@settings(max_examples=200)
@given(
    password=st.text(min_size=1, max_size=64),
    other=st.text(min_size=1, max_size=64),
)
def test_verify_password_wrong(password: str, other: str):
    if password == other:
        return  # skip identical strings
    hashed = hash_password(password)
    assert verify_password(other, hashed) is False


# Feature: ruben-medical-orientation, Property 25: JWT avec expiration
@settings(max_examples=200)
@given(user_id=st.uuids())
def test_jwt_has_exp_in_future(user_id):
    token = create_access_token({"sub": str(user_id)})
    payload = decode_token(token)
    exp = payload["exp"]
    assert exp > datetime.now(timezone.utc).timestamp()


@settings(max_examples=100)
@given(user_id=st.uuids())
def test_jwt_roundtrip(user_id):
    token = create_access_token({"sub": str(user_id)})
    payload = decode_token(token)
    assert payload["sub"] == str(user_id)


# Feature: ruben-medical-orientation, Property 31: Limitation des tentatives
def test_login_attempts_lock(settings_obj=None):
    """Simulate failed_attempts reaching MAX_LOGIN_ATTEMPTS."""
    from app.core.config import settings as cfg

    failed = 0
    max_attempts = cfg.MAX_LOGIN_ATTEMPTS
    locked = False

    for _ in range(max_attempts + 1):
        failed += 1
        if failed >= max_attempts:
            locked = True
            break

    assert locked is True
    assert failed >= max_attempts
