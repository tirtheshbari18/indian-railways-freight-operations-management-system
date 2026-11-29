from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DfcCorridor(Base):
    """Dedicated Freight Corridor & Conventional IR Network definition."""

    __tablename__ = "dfc_corridors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    total_length_km: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    traction_system: Mapped[str] = mapped_column(String(64), nullable=False)
    max_axle_load_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    signalling_system: Mapped[str] = mapped_column(String(120), nullable=False)
    funding_partner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_operational: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class DfcStation(Base):
    """DFC / Junction / Interchange station with chainage and yard infrastructure."""

    __tablename__ = "dfc_stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    corridor_id: Mapped[int] = mapped_column(
        ForeignKey("dfc_corridors.id", ondelete="CASCADE"), index=True, nullable=False
    )
    station_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    station_name: Mapped[str] = mapped_column(String(140), nullable=False)
    chainage_km: Mapped[float] = mapped_column(Float, nullable=False)
    station_type: Mapped[str] = mapped_column(String(32), nullable=False)
    section_status: Mapped[str] = mapped_column(String(32), default="OPERATIONAL", nullable=False)
    loop_lines_count: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    max_train_length_m: Mapped[int] = mapped_column(Integer, default=1500, nullable=False)
    has_ohe_substation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_maintenance_depot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ir_interchange_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    yard_layout_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    corridor = relationship("DfcCorridor", lazy="joined")


class TrackSection(Base):
    """Block section between two stations with speed, axle-load, and occupancy limits."""

    __tablename__ = "track_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    corridor_id: Mapped[int] = mapped_column(
        ForeignKey("dfc_corridors.id", ondelete="CASCADE"), index=True, nullable=False
    )
    from_station_id: Mapped[int] = mapped_column(ForeignKey("dfc_stations.id"), nullable=False)
    to_station_id: Mapped[int] = mapped_column(ForeignKey("dfc_stations.id"), nullable=False)
    section_name: Mapped[str] = mapped_column(String(160), nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    section_status: Mapped[str] = mapped_column(String(32), default="OPERATIONAL", nullable=False)
    max_speed_kmph: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    max_axle_load_tonnes: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    max_train_length_m: Mapped[int] = mapped_column(Integer, default=1500, nullable=False)
    track_config: Mapped[str] = mapped_column(
        String(64), default="Double Line 2x25kV OHE", nullable=False
    )
    signalling: Mapped[str] = mapped_column(String(64), default="Automatic Block", nullable=False)
    current_occupancy_trains: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    congestion_level: Mapped[str] = mapped_column(String(24), default="LOW", nullable=False)
    speed_restriction_kmph: Mapped[int | None] = mapped_column(Integer, nullable=True)

    corridor = relationship("DfcCorridor", lazy="joined")
    from_station = relationship("DfcStation", foreign_keys=[from_station_id], lazy="joined")
    to_station = relationship("DfcStation", foreign_keys=[to_station_id], lazy="joined")
