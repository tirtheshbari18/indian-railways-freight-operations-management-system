from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WagonType(Base):
    """Master specification catalogue for Indian Railways / RDSO freight wagon designs."""

    __tablename__ = "wagon_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    type_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    tare_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    permissible_payload_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    gross_weight_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    axle_load_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    length_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    width_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    height_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    num_axles: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    bogie_type: Mapped[str] = mapped_column(String(64), nullable=False)
    coupler_type: Mapped[str] = mapped_column(String(64), nullable=False)
    brake_system: Mapped[str] = mapped_column(String(80), nullable=False)
    loading_unloading_mechanism: Mapped[str] = mapped_column(String(120), nullable=False)
    compatible_commodities: Mapped[str] = mapped_column(String(240), nullable=False)
    ownership_type: Mapped[str] = mapped_column(String(40), default="IR_OWNED", nullable=False)
    route_compatibility: Mapped[str] = mapped_column(
        String(120), default="IR_BG_CONVENTIONAL", nullable=False
    )
    dfc_compatible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_speed_kmph: Mapped[int] = mapped_column(Integer, default=75, nullable=False)
    hazmat_class: Mapped[str | None] = mapped_column(String(64), nullable=True)
    spec_provenance: Mapped[str] = mapped_column(String(220), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
