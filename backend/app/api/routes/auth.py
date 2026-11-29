from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.db.seed import DEMO_USERS_META
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import DemoAccountHint, LoginRequest, TokenResponse, UserOut
from app.schemas.common import MessageResponse
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    settings = get_settings()
    identifier = payload.username.strip().lower()
    try:
        user = (
            db.query(User)
            .filter(
                (func.lower(User.username) == identifier)
                | (func.lower(User.email) == identifier)
            )
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed while verifying credentials.",
        ) from exc

    if not user or not verify_password(payload.password, user.hashed_password):
        try:
            record_audit_log(
                db,
                actor=None,
                actor_username_override=payload.username.strip(),
                actor_role_override="ANONYMOUS",
                action="LOGIN_FAILED",
                entity_type="AUTH",
                entity_id=payload.username.strip(),
                summary=f"Failed login attempt for '{payload.username.strip()}'",
                ip_address=request.client.host if request.client else None,
            )
            db.commit()
        except SQLAlchemyError:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    token = create_access_token(subject=user.username, role=user.role)
    record_audit_log(
        db,
        actor=user,
        action="LOGIN_SUCCESS",
        entity_type="AUTH",
        entity_id=str(user.id),
        summary=f"User {user.username} ({user.role}) signed in.",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserOut.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    record_audit_log(
        db,
        actor=current_user,
        action="LOGOUT",
        entity_type="AUTH",
        entity_id=str(current_user.id),
        summary=f"User {current_user.username} signed out.",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return MessageResponse(message="Signed out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get("/demo-accounts", response_model=list[DemoAccountHint])
def get_demo_accounts() -> list[DemoAccountHint]:
    """Return clearly labelled synthetic demo credentials in non-production environments."""
    settings = get_settings()
    if settings.ENVIRONMENT == "production":
        return []
    return [
        DemoAccountHint(
            username=m["username"],
            role=m["role"],
            full_name=m["full_name"],
            description=m["description"],
            demo_password=m["password"],
        )
        for m in DEMO_USERS_META
    ]
