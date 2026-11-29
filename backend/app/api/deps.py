from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import UserRole, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services.audit_service import record_audit_log

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.username == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or deactivated.",
        )
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    allowed_set = {r.value for r in allowed_roles}

    def dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if current_user.role not in allowed_set:
            record_audit_log(
                db,
                actor=current_user,
                action="PERMISSION_DENIED",
                entity_type="ENDPOINT",
                entity_id=request.url.path,
                summary=(
                    f"Role {current_user.role} denied access to {request.method} {request.url.path}"
                ),
                ip_address=request.client.host if request.client else None,
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied for role '{current_user.role}'. "
                    f"Required role(s): {', '.join(sorted(allowed_set))}."
                ),
            )
        return current_user

    return dependency
