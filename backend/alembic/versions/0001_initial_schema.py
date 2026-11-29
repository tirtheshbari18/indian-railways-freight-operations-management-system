"""Initial freight operations schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-27 00:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "terminals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("terminal_type", sa.String(length=32), nullable=False),
        sa.Column("zone_code", sa.String(length=16), nullable=False),
        sa.Column("division_code", sa.String(length=16), nullable=False),
        sa.Column("state", sa.String(length=64), nullable=False),
        sa.Column("capacity_rakes", sa.Integer(), nullable=False),
        sa.Column("loading_bays", sa.Integer(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_terminals_code", "terminals", ["code"], unique=True)
    op.create_index("ix_terminals_id", "terminals", ["id"], unique=False)

    op.create_table(
        "parties",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("party_code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("party_type", sa.String(length=24), nullable=False),
        sa.Column("gstin", sa.String(length=24), nullable=False),
        sa.Column("contact_person", sa.String(length=100), nullable=False),
        sa.Column("contact_email", sa.String(length=120), nullable=False),
        sa.Column("contact_phone", sa.String(length=32), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("credit_tier", sa.String(length=24), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_parties_id", "parties", ["id"], unique=False)
    op.create_index("ix_parties_party_code", "parties", ["party_code"], unique=True)

    op.create_table(
        "commodities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("tariff_class", sa.String(length=16), nullable=False),
        sa.Column("standard_rate_per_tonne_km", sa.Float(), nullable=False),
        sa.Column("loading_norm_tonnes_per_wagon", sa.Float(), nullable=False),
        sa.Column("hazardous", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_commodities_code", "commodities", ["code"], unique=True)
    op.create_index("ix_commodities_id", "commodities", ["id"], unique=False)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("hashed_password", sa.String(length=256), nullable=False),
        sa.Column("party_id", sa.Integer(), nullable=True),
        sa.Column("assigned_terminal_id", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_terminal_id"], ["terminals.id"]),
        sa.ForeignKeyConstraint(["party_id"], ["parties.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_id", "users", ["id"], unique=False)
    op.create_index("ix_users_role", "users", ["role"], unique=False)
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "rakes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rake_number", sa.String(length=40), nullable=False),
        sa.Column("traction_type", sa.String(length=24), nullable=False),
        sa.Column("loco_number", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("origin_terminal_id", sa.Integer(), nullable=False),
        sa.Column("destination_terminal_id", sa.Integer(), nullable=False),
        sa.Column("current_terminal_id", sa.Integer(), nullable=True),
        sa.Column("target_wagon_count", sa.Integer(), nullable=False),
        sa.Column("scheduled_departure", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_departure", sa.DateTime(timezone=True), nullable=True),
        sa.Column("eta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_arrival", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["current_terminal_id"], ["terminals.id"]),
        sa.ForeignKeyConstraint(["destination_terminal_id"], ["terminals.id"]),
        sa.ForeignKeyConstraint(["origin_terminal_id"], ["terminals.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rakes_id", "rakes", ["id"], unique=False)
    op.create_index("ix_rakes_rake_number", "rakes", ["rake_number"], unique=True)
    op.create_index("ix_rakes_status", "rakes", ["status"], unique=False)

    op.create_table(
        "wagons",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("wagon_number", sa.String(length=40), nullable=False),
        sa.Column("wagon_type", sa.String(length=24), nullable=False),
        sa.Column("tare_tonnes", sa.Float(), nullable=False),
        sa.Column("carrying_capacity_tonnes", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("current_terminal_id", sa.Integer(), nullable=True),
        sa.Column("assigned_rake_id", sa.Integer(), nullable=True),
        sa.Column("fitness_valid_until", sa.Date(), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_rake_id"], ["rakes.id"]),
        sa.ForeignKeyConstraint(["current_terminal_id"], ["terminals.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wagons_assigned_rake_id", "wagons", ["assigned_rake_id"], unique=False)
    op.create_index("ix_wagons_id", "wagons", ["id"], unique=False)
    op.create_index("ix_wagons_status", "wagons", ["status"], unique=False)
    op.create_index("ix_wagons_wagon_number", "wagons", ["wagon_number"], unique=True)
    op.create_index("ix_wagons_wagon_type", "wagons", ["wagon_type"], unique=False)

    op.create_table(
        "consignments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rr_number", sa.String(length=40), nullable=False),
        sa.Column("consignor_id", sa.Integer(), nullable=False),
        sa.Column("consignee_id", sa.Integer(), nullable=False),
        sa.Column("origin_terminal_id", sa.Integer(), nullable=False),
        sa.Column("destination_terminal_id", sa.Integer(), nullable=False),
        sa.Column("commodity_id", sa.Integer(), nullable=False),
        sa.Column("rake_id", sa.Integer(), nullable=True),
        sa.Column("wagon_count_requested", sa.Integer(), nullable=False),
        sa.Column("weight_tonnes", sa.Float(), nullable=False),
        sa.Column("distance_km", sa.Float(), nullable=False),
        sa.Column("freight_amount_inr", sa.Float(), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("delay_reason_code", sa.String(length=40), nullable=True),
        sa.Column("total_delay_minutes", sa.Integer(), nullable=False),
        sa.Column("booked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expected_delivery_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["commodity_id"], ["commodities.id"]),
        sa.ForeignKeyConstraint(["consignee_id"], ["parties.id"]),
        sa.ForeignKeyConstraint(["consignor_id"], ["parties.id"]),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["destination_terminal_id"], ["terminals.id"]),
        sa.ForeignKeyConstraint(["origin_terminal_id"], ["terminals.id"]),
        sa.ForeignKeyConstraint(["rake_id"], ["rakes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_consignments_commodity_id", "consignments", ["commodity_id"], unique=False)
    op.create_index("ix_consignments_consignee_id", "consignments", ["consignee_id"], unique=False)
    op.create_index("ix_consignments_consignor_id", "consignments", ["consignor_id"], unique=False)
    op.create_index(
        "ix_consignments_destination_terminal_id",
        "consignments",
        ["destination_terminal_id"],
        unique=False,
    )
    op.create_index("ix_consignments_id", "consignments", ["id"], unique=False)
    op.create_index(
        "ix_consignments_origin_terminal_id", "consignments", ["origin_terminal_id"], unique=False
    )
    op.create_index("ix_consignments_rake_id", "consignments", ["rake_id"], unique=False)
    op.create_index("ix_consignments_rr_number", "consignments", ["rr_number"], unique=True)
    op.create_index("ix_consignments_status", "consignments", ["status"], unique=False)

    op.create_table(
        "operational_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("consignment_id", sa.Integer(), nullable=True),
        sa.Column("rake_id", sa.Integer(), nullable=True),
        sa.Column("terminal_id", sa.Integer(), nullable=True),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("delay_reason_code", sa.String(length=40), nullable=True),
        sa.Column("delay_minutes", sa.Integer(), nullable=False),
        sa.Column("location_note", sa.String(length=120), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("recorded_by_id", sa.Integer(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["consignment_id"], ["consignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rake_id"], ["rakes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["terminal_id"], ["terminals.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_operational_events_consignment_id",
        "operational_events",
        ["consignment_id"],
        unique=False,
    )
    op.create_index(
        "ix_operational_events_delay_reason_code",
        "operational_events",
        ["delay_reason_code"],
        unique=False,
    )
    op.create_index(
        "ix_operational_events_event_type", "operational_events", ["event_type"], unique=False
    )
    op.create_index("ix_operational_events_id", "operational_events", ["id"], unique=False)
    op.create_index(
        "ix_operational_events_occurred_at", "operational_events", ["occurred_at"], unique=False
    )
    op.create_index(
        "ix_operational_events_rake_id", "operational_events", ["rake_id"], unique=False
    )
    op.create_index(
        "ix_operational_events_terminal_id", "operational_events", ["terminal_id"], unique=False
    )

    op.create_table(
        "document_metadata",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("consignment_id", sa.Integer(), nullable=False),
        sa.Column("doc_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("file_name", sa.String(length=200), nullable=False),
        sa.Column("stored_path", sa.String(length=300), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("visibility", sa.String(length=24), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["consignment_id"], ["consignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_document_metadata_consignment_id",
        "document_metadata",
        ["consignment_id"],
        unique=False,
    )
    op.create_index("ix_document_metadata_id", "document_metadata", ["id"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("actor_username", sa.String(length=64), nullable=False),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("summary", sa.String(length=255), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index(
        "ix_audit_logs_actor_username", "audit_logs", ["actor_username"], unique=False
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"], unique=False)
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"], unique=False)
    op.create_index("ix_audit_logs_id", "audit_logs", ["id"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("document_metadata")
    op.drop_table("operational_events")
    op.drop_table("consignments")
    op.drop_table("wagons")
    op.drop_table("rakes")
    op.drop_table("users")
    op.drop_table("commodities")
    op.drop_table("parties")
    op.drop_table("terminals")
