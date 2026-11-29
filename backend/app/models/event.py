from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class OperationalEvent(Base):
    __tablename__ = "operational_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    consignment_id: Mapped[int | None] = mapped_column(
        ForeignKey("consignments.id", ondelete="CASCADE"), index=True, nullable=True
    )
    rake_id: Mapped[int | None] = mapped_column(
        ForeignKey("rakes.id", ondelete="SET NULL"), index=True, nullable=True
    )
    terminal_id: Mapped[int | None] = mapped_column(
        ForeignKey("terminals.id", ondelete="SET NULL"), index=True, nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    delay_reason_code: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    location_note: Mapped[str | None] = mapped_column(String(120), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True, nullable=False
    )

    consignment = relationship("Consignment", back_populates="events")
    terminal = relationship("Terminal", lazy="joined")
    recorded_by = relationship("User", lazy="joined")
