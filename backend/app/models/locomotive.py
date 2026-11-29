from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class LocomotiveClass(Base):
    """Reference master for Indian Railways freight, mixed-duty, shunting, and legacy classes."""

    __tablename__ = "locomotive_classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    class_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    family_name: Mapped[str] = mapped_column(String(80), nullable=False)
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True)
    service_category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    traction_type: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(120), nullable=False)
    horsepower: Mapped[int] = mapped_column(Integer, nullable=False)
    max_speed_kmph: Mapped[int] = mapped_column(Integer, nullable=False)
    starting_tractive_effort_kn: Mapped[float] = mapped_column(Float, nullable=False)
    continuous_tractive_effort_kn: Mapped[float] = mapped_column(Float, nullable=False)
    axle_load_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    total_weight_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    traction_motors: Mapped[int] = mapped_column(Integer, nullable=False)
    wheel_arrangement: Mapped[str] = mapped_column(String(32), nullable=False)
    gauge: Mapped[str] = mapped_column(String(24), default="BG 1676 mm", nullable=False)
    brake_system: Mapped[str] = mapped_column(String(80), nullable=False)
    default_livery: Mapped[str] = mapped_column(String(100), nullable=False)
    dfc_compatible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    permitted_corridors: Mapped[str] = mapped_column(
        String(120), default="CONVENTIONAL", nullable=False
    )
    signalling_compatibility: Mapped[str] = mapped_column(
        String(100), default="ABS / Conventional", nullable=False
    )
    operating_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_retired_class: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_provenance: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class Locomotive(Base):
    """Individual locomotive unit roster."""

    __tablename__ = "locomotives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    loco_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("locomotive_classes.id"), index=True, nullable=False
    )
    railway_zone: Mapped[str] = mapped_column(String(16), nullable=False)
    loco_shed: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), index=True, default="OPERATIONAL", nullable=False
    )
    current_terminal_id: Mapped[int | None] = mapped_column(
        ForeignKey("terminals.id"), nullable=True
    )
    dfc_authorized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    livery: Mapped[str] = mapped_column(String(100), nullable=False)
    last_poh_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    next_schedule_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    loco_class = relationship("LocomotiveClass", lazy="joined")
    current_terminal = relationship("Terminal", lazy="joined")
    maintenance_logs = relationship(
        "LocomotiveMaintenanceLog",
        back_populates="locomotive",
        order_by="LocomotiveMaintenanceLog.performed_at.desc()",
        lazy="selectin",
    )


class LocomotiveMaintenanceLog(Base):
    __tablename__ = "locomotive_maintenance_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    locomotive_id: Mapped[int] = mapped_column(
        ForeignKey("locomotives.id", ondelete="CASCADE"), index=True, nullable=False
    )
    schedule_type: Mapped[str] = mapped_column(String(24), nullable=False)
    shed_code: Mapped[str] = mapped_column(String(40), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    cleared_for_service: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    performed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    locomotive = relationship("Locomotive", back_populates="maintenance_logs")
