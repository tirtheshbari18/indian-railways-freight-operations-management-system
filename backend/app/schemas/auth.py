from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.core.security import UserRole
from app.schemas.common import ORMModel


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    role: UserRole
    password: str = Field(min_length=8, max_length=128)
    party_id: int | None = None
    assigned_terminal_id: int | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    role: UserRole | None = None
    is_active: bool | None = None
    party_id: int | None = None
    assigned_terminal_id: int | None = None


class UserOut(ORMModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    party_id: int | None
    assigned_terminal_id: int | None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


class DemoAccountHint(BaseModel):
    username: str
    role: str
    full_name: str
    description: str
    demo_password: str
