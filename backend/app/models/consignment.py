from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Consignment(Base):
    __tablename__ = "consignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rr_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    consignor_id: Mapped[int] = mapped_column(ForeignKey("parties.id"), index=True, nullable=False)
    consignee_id: Mapped[int] = mapped_column(ForeignKey("parties.id"), index=True, nullable=False)
    origin_terminal_id: Mapped[int] = mapped_column(
        ForeignKey("terminals.id"), index=True, nullable=False
    )
    destination_terminal_id: Mapped[int] = mapped_column(
        ForeignKey("terminals.id"), index=True, nullable=False
    )
    commodity_id: Mapped[int] = mapped_column(
        ForeignKey("commodities.id"), index=True, nullable=False
    )
    rake_id: Mapped[int | None] = mapped_column(ForeignKey("rakes.id"), index=True, nullable=True)
    wagon_count_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    freight_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="STANDARD", nullable=False)
    status: Mapped[str] = mapped_column(String(24), index=True, default="BOOKED", nullable=False)
    delay_reason_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    total_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    booked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    expected_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    consignor = relationship("Party", foreign_keys=[consignor_id], lazy="joined")
    consignee = relationship("Party", foreign_keys=[consignee_id], lazy="joined")
    origin_terminal = relationship("Terminal", foreign_keys=[origin_terminal_id], lazy="joined")
    destination_terminal = relationship(
        "Terminal", foreign_keys=[destination_terminal_id], lazy="joined"
    )
    commodity = relationship("Commodity", lazy="joined")
    rake = relationship("Rake", lazy="joined")
    events = relationship(
        "OperationalEvent",
        back_populates="consignment",
        order_by="OperationalEvent.occurred_at.desc()",
        lazy="selectin",
    )
    documents = relationship(
        "DocumentMetadata",
        back_populates="consignment",
        order_by="DocumentMetadata.uploaded_at.desc()",
        lazy="selectin",
    )
