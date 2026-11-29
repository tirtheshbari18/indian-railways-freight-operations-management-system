import csv
import io
from datetime import UTC, datetime

from app.core.security import COMMERCIAL_PRIVILEGED_ROLES, UserRole
from app.models.consignment import Consignment
from app.models.user import User
from app.models.wagon import Wagon
from app.services.workflow import can_view_commercial_data


def generate_consignments_csv(consignments: list[Consignment], user: User) -> str:
    """Export consignments to CSV with role-based commercial field protection."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "RR Number (Demo)",
            "Status",
            "Priority",
            "Consignor",
            "Consignee",
            "Origin Code",
            "Destination Code",
            "Commodity",
            "Wagons Requested",
            "Weight (Tonnes)",
            "Distance (km)",
            "Freight Amount (INR)",
            "Rake Number",
            "Delay Reason",
            "Total Delay (min)",
            "Booked At (UTC)",
        ]
    )
    for c in consignments:
        show_comm = can_view_commercial_data(user, c)
        writer.writerow(
            [
                c.rr_number,
                c.status,
                c.priority,
                c.consignor.name if c.consignor else "",
                c.consignee.name if c.consignee else "",
                c.origin_terminal.code if c.origin_terminal else "",
                c.destination_terminal.code if c.destination_terminal else "",
                c.commodity.name if c.commodity else "",
                c.wagon_count_requested,
                c.weight_tonnes,
                c.distance_km,
                f"{c.freight_amount_inr:.2f}" if show_comm else "MASKED",
                c.rake.rake_number if c.rake else "UNASSIGNED",
                c.delay_reason_code or "",
                c.total_delay_minutes,
                c.booked_at.isoformat(),
            ]
        )
    return output.getvalue()


def generate_wagons_csv(wagons: list[Wagon]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Wagon Number",
            "Type",
            "Status",
            "Tare (t)",
            "Capacity (t)",
            "Current Terminal",
            "Assigned Rake",
            "Fitness Valid Until",
            "Remarks",
        ]
    )
    for w in wagons:
        writer.writerow(
            [
                w.wagon_number,
                w.wagon_type,
                w.status,
                w.tare_tonnes,
                w.carrying_capacity_tonnes,
                w.current_terminal.code if w.current_terminal else "",
                w.assigned_rake.rake_number if w.assigned_rake else "",
                w.fitness_valid_until.isoformat() if w.fitness_valid_until else "",
                w.remarks or "",
            ]
        )
    return output.getvalue()


def generate_freight_summary_pdf(
    consignments: list[Consignment], user: User, title: str = "Freight Operations Summary Report"
) -> bytes:
    """Generate a PDF operational & consignment report using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=title)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"<b>{title}</b>", styles["Title"]))
    elements.append(
        Paragraph(
            "SIMULATED PROTOTYPE REPORT — NOT AN OFFICIAL INDIAN RAILWAYS / FOIS DOCUMENT. "
            f"Generated at {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')} by "
            f"{user.username} ({user.role}).",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))

    show_comm = UserRole(user.role) in COMMERCIAL_PRIVILEGED_ROLES
    table_data = [
        [
            "RR Ref",
            "Origin -> Dest",
            "Commodity",
            "Tonnes",
            "Status",
            "Delay (m)",
            "Freight (INR)",
        ]
    ]
    for c in consignments[:40]:
        origin = c.origin_terminal.code if c.origin_terminal else "-"
        dest = c.destination_terminal.code if c.destination_terminal else "-"
        comm_name = c.commodity.name if c.commodity else "-"
        freight = (
            f"INR {c.freight_amount_inr:,.0f}"
            if (show_comm or can_view_commercial_data(user, c))
            else "REDACTED"
        )
        table_data.append(
            [
                c.rr_number,
                f"{origin} -> {dest}",
                comm_name[:20],
                f"{c.weight_tonnes:.1f}",
                c.status,
                str(c.total_delay_minutes),
                freight,
            ]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buffer.getvalue()
