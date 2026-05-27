"""认证模块测试。"""
import pytest
from app.auth import hash_password, verify_password, create_access_token, decode_access_token


def test_hash_and_verify_password():
    plain = "my-secret-password"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_token():
    token = create_access_token(data={"sub": "testuser"})
    payload = decode_access_token(token)
    assert payload["sub"] == "testuser"


def test_decode_invalid_token():
    assert decode_access_token("not.a.valid.token") is None
