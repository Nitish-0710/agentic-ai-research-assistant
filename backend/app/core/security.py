from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import get_settings

try:
    import bcrypt  # type: ignore

    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False

try:
    import jwt  # type: ignore

    _HAS_PYJWT = True
except ImportError:
    _HAS_PYJWT = False


def hash_password(password: str) -> str:
    """Hash a plaintext password securely. Never returns plaintext."""
    if _HAS_BCRYPT:
        pwd_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")
    else:
        salt = os.urandom(16)
        pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return f"pbkdf2:{salt.hex()}:{pwd_hash.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a stored password hash."""
    if not plain_password or not hashed_password:
        return False

    if _HAS_BCRYPT and not hashed_password.startswith("pbkdf2:"):
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"), hashed_password.encode("utf-8")
            )
        except Exception:
            return False

    if hashed_password.startswith("pbkdf2:"):
        try:
            _, salt_hex, hash_hex = hashed_password.split(":")
            salt = bytes.fromhex(salt_hex)
            pwd_hash = hashlib.pbkdf2_hmac(
                "sha256", plain_password.encode("utf-8"), salt, 100000
            )
            return hmac.compare_digest(pwd_hash.hex(), hash_hex)
        except Exception:
            return False

    return False


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token containing identity claims."""
    settings = get_settings()
    to_encode = data.copy()

    now = datetime.now(UTC)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.access_token_expire_minutes)

    to_encode.update({"exp": expire, "iat": now})

    if _HAS_PYJWT:
        return jwt.encode(
            to_encode,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
    else:
        # Fallback minimal token representation when PyJWT is not installed
        import base64
        import json

        header = {"alg": "HS256", "typ": "JWT"}
        payload_copy = dict(to_encode)
        payload_copy["exp"] = int(expire.timestamp())
        payload_copy["iat"] = int(now.timestamp())

        b64_header = (
            base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
        )
        b64_payload = (
            base64.urlsafe_b64encode(json.dumps(payload_copy).encode())
            .decode()
            .rstrip("=")
        )

        sig_input = f"{b64_header}.{b64_payload}"
        signature = hmac.new(
            settings.jwt_secret_key.encode(), sig_input.encode(), hashlib.sha256
        ).digest()
        b64_sig = base64.urlsafe_b64encode(signature).decode().rstrip("=")

        return f"{sig_input}.{b64_sig}"


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a signed JWT access token."""
    settings = get_settings()

    if _HAS_PYJWT:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    else:
        import base64
        import json

        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token format")

        b64_header, b64_payload, b64_sig = parts
        sig_input = f"{b64_header}.{b64_payload}"
        expected_sig = hmac.new(
            settings.jwt_secret_key.encode(), sig_input.encode(), hashlib.sha256
        ).digest()
        expected_b64_sig = base64.urlsafe_b64encode(expected_sig).decode().rstrip("=")

        if not hmac.compare_digest(b64_sig, expected_b64_sig):
            raise ValueError("Signature verification failed")

        # Padding recovery for base64
        padding = "=" * (4 - len(b64_payload) % 4)
        payload_bytes = base64.urlsafe_b64decode(b64_payload + padding)
        payload = json.loads(payload_bytes)

        exp = payload.get("exp")
        if exp and datetime.now(UTC).timestamp() > exp:
            raise ValueError("Token has expired")

        return payload
