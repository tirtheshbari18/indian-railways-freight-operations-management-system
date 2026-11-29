from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class FreightTrain(Base):
    """End-to-end Freight Service linking Locomotives, Wagon Formation, Commodity & Route."""

    __tablename__ = "freight_trains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    train_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    train_name: Mapped[str] = mapped_column(String(140), nullable=False)
    freight_category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    commodity_id: Mapped[int] = mapped_column(ForeignKey("commodities.id"), nullable=False)
    corridor_id: Mapped[int] = mapped_column(ForeignKey("dfc_corridors.id"), nullable=False)
    origin_station_id: Mapped[int] = mapped_column(ForeignKey("dfc_stations.id"), nullable=False)
    destination_station_id: Mapped[int] = mapped_column(
        ForeignKey("dfc_stations.id"), nullable=False
    )
    current_station_id: Mapped[int | None] = mapped_column(
        ForeignKey("dfc_stations.id"), nullable=True
    )
    next_station_id: Mapped[int | None] = mapped_column(
        ForeignKey("dfc_stations.id"), nullable=True
    )
    lead_locomotive_id: Mapped[int | None] = mapped_column(
        ForeignKey("locomotives.id"), nullable=True
    )
    banking_locomotive_id: Mapped[int | None] = mapped_column(
        ForeignKey("locomotives.id"), nullable=True
    )
    multi_unit_mode: Mapped[str] = mapped_column(String(24), default="SINGLE", nullable=False)
    rake_id: Mapped[int | None] = mapped_column(ForeignKey("rakes.id"), nullable=True)
    rake_preset_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    wagon_type_code: Mapped[str] = mapped_column(String(32), nullable=False)
    wagon_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_length_m: Mapped[float] = mapped_column(Float, nullable=False)
    total_tare_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    total_cargo_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    gross_weight_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    calculated_axle_load_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    required_hp: Mapped[int] = mapped_column(Integer, nullable=False)
    available_hp: Mapped[int] = mapped_column(Integer, nullable=False)
    brake_continuity_pct: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), index=True, default="PLANNED", nullable=False)
    current_speed_kmph: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    direction: Mapped[str] = mapped_column(String(12), default="UP", nullable=False)
    distance_travelled_km: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    scheduled_departure: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    actual_departure: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    eta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    loading_terminal_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    unloading_terminal_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    scheduled_route_note: Mapped[str | None] = mapped_column(String(240), nullable=True)
    actual_route_note: Mapped[str | None] = mapped_column(String(240), nullable=True)
    interchange_handover_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_warnings_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_simulation: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    commodity = relationship("Commodity", lazy="joined")
    corridor = relationship("DfcCorridor", lazy="joined")
    origin_station = relationship("DfcStation", foreign_keys=[origin_station_id], lazy="joined")
    destination_station = relationship(
        "DfcStation", foreign_keys=[destination_station_id], lazy="joined"
    )
    current_station = relationship("DfcStation", foreign_keys=[current_station_id], lazy="joined")
    next_station = relationship("DfcStation", foreign_keys=[next_station_id], lazy="joined")
    lead_locomotive = relationship("Locomotive", foreign_keys=[lead_locomotive_id], lazy="joined")
    banking_locomotive = relationship(
        "Locomotive", foreign_keys=[banking_locomotive_id], lazy="joined"
    )
    formation_items = relationship(
        "TrainFormationItem",
        back_populates="train",
        order_by="TrainFormationItem.position.asc()",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    movements = relationship(
        "TrainMovement",
        back_populates="train",
        order_by="TrainMovement.occurred_at.desc()",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class TrainFormationItem(Base):
    __tablename__ = "train_formation_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    train_id: Mapped[int] = mapped_column(
        ForeignKey("freight_trains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    wagon_id: Mapped[int | None] = mapped_column(ForeignKey("wagons.id"), nullable=True)
    wagon_number_label: Mapped[str] = mapped_column(String(48), nullable=False)
    wagon_type_code: Mapped[str] = mapped_column(String(32), nullable=False)
    tare_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    cargo_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    length_m: Mapped[float] = mapped_column(Float, nullable=False)
    brake_operative: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    train = relationship("FreightTrain", back_populates="formation_items")


class TrainMovement(Base):
    __tablename__ = "train_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    train_id: Mapped[int] = mapped_column(
        ForeignKey("freight_trains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    station_id: Mapped[int | None] = mapped_column(ForeignKey("dfc_stations.id"), nullable=True)
    movement_type: Mapped[str] = mapped_column(String(40), nullable=False)
    speed_kmph: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True, nullable=False
    )

    train = relationship("FreightTrain", back_populates="movements")
    station = relationship("DfcStation", lazy="joined")
