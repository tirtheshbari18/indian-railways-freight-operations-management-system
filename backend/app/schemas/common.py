from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str
    detail: str | None = None


class AuditLogOut(ORMModel):
    id: int
    actor_id: int | None
    actor_username: str
    actor_role: str
    action: str
    entity_type: str
    entity_id: str
    summary: str
    details_json: str | None
    ip_address: str | None
    created_at: datetime


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
