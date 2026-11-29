from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Wagon(Base):
    __tablename__ = "wagons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    wagon_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    wagon_type: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    tare_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    carrying_capacity_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(24), index=True, default="AVAILABLE", nullable=False)
    current_terminal_id: Mapped[int | None] = mapped_column(
        ForeignKey("terminals.id"), nullable=True
    )
    assigned_rake_id: Mapped[int | None] = mapped_column(
        ForeignKey("rakes.id"), nullable=True, index=True
    )
    fitness_valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    wagon_type_id: Mapped[int | None] = mapped_column(
        ForeignKey("wagon_types.id"), nullable=True, index=True
    )
    ownership: Mapped[str] = mapped_column(String(40), default="INDIAN_RAILWAYS", nullable=False)
    tank_cert_valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    current_terminal = relationship("Terminal", lazy="joined")
    assigned_rake = relationship("Rake", back_populates="wagons", lazy="joined")
