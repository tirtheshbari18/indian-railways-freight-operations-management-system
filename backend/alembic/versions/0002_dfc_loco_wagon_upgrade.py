"""Add locomotives, RDSO wagon catalogue, DFC corridors/stations, and freight trains

Revision ID: 0002_dfc_loco_wagon_upgrade
Revises: 0001_initial_schema
Create Date: 2026-11-29 12:50:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_dfc_loco_wagon_upgrade"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "locomotive_classes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("class_code", sa.String(length=32), nullable=False),
        sa.Column("family_name", sa.String(length=80), nullable=False),
        sa.Column("nickname", sa.String(length=64), nullable=True),
        sa.Column("service_category", sa.String(length=32), nullable=False),
        sa.Column("traction_type", sa.String(length=24), nullable=False),
        sa.Column("manufacturer", sa.String(length=120), nullable=False),
        sa.Column("horsepower", sa.Integer(), nullable=False),
        sa.Column("max_speed_kmph", sa.Integer(), nullable=False),
        sa.Column("starting_tractive_effort_kn", sa.Float(), nullable=False),
        sa.Column("continuous_tractive_effort_kn", sa.Float(), nullable=False),
        sa.Column("axle_load_tonnes", sa.Float(), nullable=False),
        sa.Column("total_weight_tonnes", sa.Float(), nullable=False),
        sa.Column("traction_motors", sa.Integer(), nullable=False),
        sa.Column("wheel_arrangement", sa.String(length=32), nullable=False),
        sa.Column("gauge", sa.String(length=24), nullable=False),
        sa.Column("brake_system", sa.String(length=80), nullable=False),
        sa.Column("default_livery", sa.String(length=100), nullable=False),
        sa.Column("dfc_compatible", sa.Boolean(), nullable=False),
        sa.Column("permitted_corridors", sa.String(length=120), nullable=False),
        sa.Column("signalling_compatibility", sa.String(length=100), nullable=False),
        sa.Column("operating_restrictions", sa.Text(), nullable=True),
        sa.Column("is_retired_class", sa.Boolean(), nullable=False),
        sa.Column("data_provenance", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_locomotive_classes_class_code", "locomotive_classes", ["class_code"], unique=True)
    op.create_index("ix_locomotive_classes_service_category", "locomotive_classes", ["service_category"])
    op.create_index("ix_locomotive_classes_traction_type", "locomotive_classes", ["traction_type"])

    op.create_table(
        "locomotives",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("loco_number", sa.String(length=32), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("railway_zone", sa.String(length=16), nullable=False),
        sa.Column("loco_shed", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("current_terminal_id", sa.Integer(), nullable=True),
        sa.Column("dfc_authorized", sa.Boolean(), nullable=False),
        sa.Column("livery", sa.String(length=100), nullable=False),
        sa.Column("last_poh_date", sa.Date(), nullable=True),
        sa.Column("next_schedule_date", sa.Date(), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["class_id"], ["locomotive_classes.id"]),
        sa.ForeignKeyConstraint(["current_terminal_id"], ["terminals.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_locomotives_loco_number", "locomotives", ["loco_number"], unique=True)
    op.create_index("ix_locomotives_class_id", "locomotives", ["class_id"])
    op.create_index("ix_locomotives_status", "locomotives", ["status"])

    op.create_table(
        "locomotive_maintenance_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("locomotive_id", sa.Integer(), nullable=False),
        sa.Column("schedule_type", sa.String(length=24), nullable=False),
        sa.Column("shed_code", sa.String(length=40), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("cleared_for_service", sa.Boolean(), nullable=False),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["locomotive_id"], ["locomotives.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_locomotive_maintenance_logs_locomotive_id",
        "locomotive_maintenance_logs",
        ["locomotive_id"],
    )

    op.create_table(
        "wagon_types",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("type_code", sa.String(length=32), nullable=False),
        sa.Column("full_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=24), nullable=False),
        sa.Column("tare_tonnes", sa.Float(), nullable=False),
        sa.Column("permissible_payload_tonnes", sa.Float(), nullable=False),
        sa.Column("gross_weight_tonnes", sa.Float(), nullable=False),
        sa.Column("axle_load_tonnes", sa.Float(), nullable=False),
        sa.Column("length_mm", sa.Integer(), nullable=False),
        sa.Column("width_mm", sa.Integer(), nullable=False),
        sa.Column("height_mm", sa.Integer(), nullable=False),
        sa.Column("num_axles", sa.Integer(), nullable=False),
        sa.Column("bogie_type", sa.String(length=64), nullable=False),
        sa.Column("coupler_type", sa.String(length=64), nullable=False),
        sa.Column("brake_system", sa.String(length=80), nullable=False),
        sa.Column("loading_unloading_mechanism", sa.String(length=120), nullable=False),
        sa.Column("compatible_commodities", sa.String(length=240), nullable=False),
        sa.Column("ownership_type", sa.String(length=40), nullable=False),
        sa.Column("route_compatibility", sa.String(length=120), nullable=False),
        sa.Column("dfc_compatible", sa.Boolean(), nullable=False),
        sa.Column("max_speed_kmph", sa.Integer(), nullable=False),
        sa.Column("hazmat_class", sa.String(length=64), nullable=True),
        sa.Column("spec_provenance", sa.String(length=220), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wagon_types_type_code", "wagon_types", ["type_code"], unique=True)
    op.create_index("ix_wagon_types_category", "wagon_types", ["category"])

    with op.batch_alter_table("wagons") as batch_op:
        batch_op.add_column(sa.Column("wagon_type_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "ownership",
                sa.String(length=40),
                server_default="INDIAN_RAILWAYS",
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("tank_cert_valid_until", sa.Date(), nullable=True))

    op.create_table(
        "dfc_corridors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("total_length_km", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("traction_system", sa.String(length=64), nullable=False),
        sa.Column("max_axle_load_tonnes", sa.Float(), nullable=False),
        sa.Column("signalling_system", sa.String(length=120), nullable=False),
        sa.Column("funding_partner", sa.String(length=120), nullable=True),
        sa.Column("is_operational", sa.Boolean(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dfc_corridors_code", "dfc_corridors", ["code"], unique=True)

    op.create_table(
        "dfc_stations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("corridor_id", sa.Integer(), nullable=False),
        sa.Column("station_code", sa.String(length=24), nullable=False),
        sa.Column("station_name", sa.String(length=140), nullable=False),
        sa.Column("chainage_km", sa.Float(), nullable=False),
        sa.Column("station_type", sa.String(length=32), nullable=False),
        sa.Column("section_status", sa.String(length=32), nullable=False),
        sa.Column("loop_lines_count", sa.Integer(), nullable=False),
        sa.Column("max_train_length_m", sa.Integer(), nullable=False),
        sa.Column("has_ohe_substation", sa.Boolean(), nullable=False),
        sa.Column("has_maintenance_depot", sa.Boolean(), nullable=False),
        sa.Column("ir_interchange_code", sa.String(length=32), nullable=True),
        sa.Column("state", sa.String(length=64), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("yard_layout_notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["corridor_id"], ["dfc_corridors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dfc_stations_corridor_id", "dfc_stations", ["corridor_id"])
    op.create_index("ix_dfc_stations_station_code", "dfc_stations", ["station_code"], unique=True)

    op.create_table(
        "track_sections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("corridor_id", sa.Integer(), nullable=False),
        sa.Column("from_station_id", sa.Integer(), nullable=False),
        sa.Column("to_station_id", sa.Integer(), nullable=False),
        sa.Column("section_name", sa.String(length=160), nullable=False),
        sa.Column("distance_km", sa.Float(), nullable=False),
        sa.Column("section_status", sa.String(length=32), nullable=False),
        sa.Column("max_speed_kmph", sa.Integer(), nullable=False),
        sa.Column("max_axle_load_tonnes", sa.Float(), nullable=False),
        sa.Column("max_train_length_m", sa.Integer(), nullable=False),
        sa.Column("track_config", sa.String(length=64), nullable=False),
        sa.Column("signalling", sa.String(length=64), nullable=False),
        sa.Column("current_occupancy_trains", sa.Integer(), nullable=False),
        sa.Column("congestion_level", sa.String(length=24), nullable=False),
        sa.Column("speed_restriction_kmph", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["corridor_id"], ["dfc_corridors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["from_station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["to_station_id"], ["dfc_stations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_track_sections_corridor_id", "track_sections", ["corridor_id"])

    op.create_table(
        "freight_trains",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("train_number", sa.String(length=40), nullable=False),
        sa.Column("train_name", sa.String(length=140), nullable=False),
        sa.Column("freight_category", sa.String(length=32), nullable=False),
        sa.Column("commodity_id", sa.Integer(), nullable=False),
        sa.Column("corridor_id", sa.Integer(), nullable=False),
        sa.Column("origin_station_id", sa.Integer(), nullable=False),
        sa.Column("destination_station_id", sa.Integer(), nullable=False),
        sa.Column("current_station_id", sa.Integer(), nullable=True),
        sa.Column("next_station_id", sa.Integer(), nullable=True),
        sa.Column("lead_locomotive_id", sa.Integer(), nullable=True),
        sa.Column("banking_locomotive_id", sa.Integer(), nullable=True),
        sa.Column("multi_unit_mode", sa.String(length=24), nullable=False),
        sa.Column("rake_id", sa.Integer(), nullable=True),
        sa.Column("rake_preset_code", sa.String(length=40), nullable=True),
        sa.Column("wagon_type_code", sa.String(length=32), nullable=False),
        sa.Column("wagon_count", sa.Integer(), nullable=False),
        sa.Column("total_length_m", sa.Float(), nullable=False),
        sa.Column("total_tare_tonnes", sa.Float(), nullable=False),
        sa.Column("total_cargo_tonnes", sa.Float(), nullable=False),
        sa.Column("gross_weight_tonnes", sa.Float(), nullable=False),
        sa.Column("calculated_axle_load_tonnes", sa.Float(), nullable=False),
        sa.Column("required_hp", sa.Integer(), nullable=False),
        sa.Column("available_hp", sa.Integer(), nullable=False),
        sa.Column("brake_continuity_pct", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("current_speed_kmph", sa.Float(), nullable=False),
        sa.Column("direction", sa.String(length=12), nullable=False),
        sa.Column("distance_travelled_km", sa.Float(), nullable=False),
        sa.Column("total_distance_km", sa.Float(), nullable=False),
        sa.Column("scheduled_departure", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_departure", sa.DateTime(timezone=True), nullable=True),
        sa.Column("eta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delay_minutes", sa.Integer(), nullable=False),
        sa.Column("loading_terminal_code", sa.String(length=32), nullable=True),
        sa.Column("unloading_terminal_code", sa.String(length=32), nullable=True),
        sa.Column("scheduled_route_note", sa.String(length=240), nullable=True),
        sa.Column("actual_route_note", sa.String(length=240), nullable=True),
        sa.Column("interchange_handover_note", sa.Text(), nullable=True),
        sa.Column("validation_warnings_json", sa.Text(), nullable=True),
        sa.Column("is_simulation", sa.Boolean(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["banking_locomotive_id"], ["locomotives.id"]),
        sa.ForeignKeyConstraint(["commodity_id"], ["commodities.id"]),
        sa.ForeignKeyConstraint(["corridor_id"], ["dfc_corridors.id"]),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["current_station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["destination_station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["lead_locomotive_id"], ["locomotives.id"]),
        sa.ForeignKeyConstraint(["next_station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["origin_station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["rake_id"], ["rakes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_freight_trains_freight_category", "freight_trains", ["freight_category"])
    op.create_index("ix_freight_trains_status", "freight_trains", ["status"])
    op.create_index("ix_freight_trains_train_number", "freight_trains", ["train_number"], unique=True)

    op.create_table(
        "train_formation_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("train_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("wagon_id", sa.Integer(), nullable=True),
        sa.Column("wagon_number_label", sa.String(length=48), nullable=False),
        sa.Column("wagon_type_code", sa.String(length=32), nullable=False),
        sa.Column("tare_tonnes", sa.Float(), nullable=False),
        sa.Column("cargo_tonnes", sa.Float(), nullable=False),
        sa.Column("length_m", sa.Float(), nullable=False),
        sa.Column("brake_operative", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["train_id"], ["freight_trains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["wagon_id"], ["wagons.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_train_formation_items_train_id", "train_formation_items", ["train_id"])

    op.create_table(
        "train_movements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("train_id", sa.Integer(), nullable=False),
        sa.Column("station_id", sa.Integer(), nullable=True),
        sa.Column("movement_type", sa.String(length=40), nullable=False),
        sa.Column("speed_kmph", sa.Float(), nullable=False),
        sa.Column("delay_minutes", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("recorded_by_id", sa.Integer(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["station_id"], ["dfc_stations.id"]),
        sa.ForeignKeyConstraint(["train_id"], ["freight_trains.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_train_movements_occurred_at", "train_movements", ["occurred_at"])
    op.create_index("ix_train_movements_train_id", "train_movements", ["train_id"])


def downgrade() -> None:
    op.drop_table("train_movements")
    op.drop_table("train_formation_items")
    op.drop_table("freight_trains")
    op.drop_table("track_sections")
    op.drop_table("dfc_stations")
    op.drop_table("dfc_corridors")
    with op.batch_alter_table("wagons") as batch_op:
        batch_op.drop_column("tank_cert_valid_until")
        batch_op.drop_column("ownership")
        batch_op.drop_column("wagon_type_id")
    op.drop_table("wagon_types")
    op.drop_table("locomotive_maintenance_logs")
    op.drop_table("locomotives")
    op.drop_table("locomotive_classes")
