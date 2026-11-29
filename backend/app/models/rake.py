from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Rake(Base):
    __tablename__ = "rakes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rake_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    traction_type: Mapped[str] = mapped_column(String(24), default="ELECTRIC", nullable=False)
    loco_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(24), index=True, default="FORMING", nullable=False)
    origin_terminal_id: Mapped[int] = mapped_column(ForeignKey("terminals.id"), nullable=False)
    destination_terminal_id: Mapped[int] = mapped_column(ForeignKey("terminals.id"), nullable=False)
    current_terminal_id: Mapped[int | None] = mapped_column(
        ForeignKey("terminals.id"), nullable=True
    )
    target_wagon_count: Mapped[int] = mapped_column(Integer, default=42, nullable=False)
    scheduled_departure: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    actual_departure: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    eta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_arrival: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    origin_terminal = relationship("Terminal", foreign_keys=[origin_terminal_id], lazy="joined")
    destination_terminal = relationship(
        "Terminal", foreign_keys=[destination_terminal_id], lazy="joined"
    )
    current_terminal = relationship("Terminal", foreign_keys=[current_terminal_id], lazy="joined")
    wagons = relationship("Wagon", back_populates="assigned_rake", lazy="selectin")
