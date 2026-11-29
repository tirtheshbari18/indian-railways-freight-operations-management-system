import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

from jose import JWTError, jwt

from app.core.config import get_settings


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    OPERATIONS_CONTROLLER = "OPERATIONS_CONTROLLER"
    YARD_MASTER = "YARD_MASTER"
    COMMERCIAL_CLERK = "COMMERCIAL_CLERK"
    AUDITOR = "AUDITOR"
    CUSTOMER_VIEWER = "CUSTOMER_VIEWER"


# Roles permitted to view sensitive commercial rates and customer PII (GSTIN, email, phone)
COMMERCIAL_PRIVILEGED_ROLES: set[UserRole] = {
    UserRole.ADMIN,
    UserRole.COMMERCIAL_CLERK,
    UserRole.AUDITOR,
}

# Roles permitted to operate rakes, wagons, and loading/unloading milestones
OPERATIONAL_ROLES: set[UserRole] = {
    UserRole.ADMIN,
    UserRole.OPERATIONS_CONTROLLER,
    UserRole.YARD_MASTER,
}

# Roles permitted to create or edit bookings and party records
BOOKING_ROLES: set[UserRole] = {
    UserRole.ADMIN,
    UserRole.OPERATIONS_CONTROLLER,
    UserRole.COMMERCIAL_CLERK,
}


def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256 with a 16-byte random salt."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify plaintext password against stored PBKDF2 hash."""
    try:
        scheme, salt, expected = stored_hash.split("$", 2)
    except ValueError:
        return False
    if scheme != "pbkdf2_sha256":
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return hmac.compare_digest(actual, expected)


def create_access_token(subject: str, role: str, extra: dict[str, Any] | None = None) -> str:
    """Generate signed JWT access token."""
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate JWT access token."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def mask_gstin(gstin: str | None) -> str | None:
    if not gstin:
        return gstin
    if len(gstin) <= 4:
        return "****"
    return f"{gstin[:2]}**********{gstin[-3:]}"


def mask_contact(value: str | None) -> str | None:
    if not value:
        return value
    return "***PROTECTED***"
