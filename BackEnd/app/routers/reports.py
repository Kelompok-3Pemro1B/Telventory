import io
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.deps import get_current_user
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser
from app.utils.resources import CATEGORY_MAP, RESOURCE_LABELS, RESOURCES, get_table_location
from app.utils.status import get_status_value, matches_filter

router = APIRouter(prefix="/reports", tags=["reports"])

TABLE = "master_assets"
REQUESTS_TABLE = "asset_requests"


def _resolve_resources(category: Optional[str]) -> list[str]:
    if not category or category.lower() == "all":
        return sorted(RESOURCES)
    if category in CATEGORY_MAP:
        return CATEGORY_MAP[category]
    if category in RESOURCES:
        return [category]
    for key, label in RESOURCE_LABELS.items():
        if label.lower() == category.lower():
            return [key]
    return sorted(RESOURCES)


def _in_date_range(created_at: Optional[str], date_from: Optional[str], date_to: Optional[str]) -> bool:
    if not (date_from or date_to) or not created_at:
        return True
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00")).date()
    except ValueError:
        return True
    if date_from:
        try:
            if created < datetime.fromisoformat(date_from).date():
                return False
        except ValueError:
            pass
    if date_to:
        try:
            if created > datetime.fromisoformat(date_to).date():
                return False
        except ValueError:
            pass
    return True


@router.get("/generate")
async def generate_report(
    report_type: str = Query(default="assets"),  # "assets" | "mutations"
    category: Optional[str] = None,
    action: Optional[str] = None,
    condition: Optional[str] = None,
    dept: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = Query(default=None, alias="date_from"),
    date_to: Optional[str] = Query(default=None, alias="date_to"),
    format: str = "pdf",
    user: PublicUser = Depends(get_current_user),
):
    if report_type == "mutations":
        return await _generate_mutation_report(status, date_from, date_to)
    return await _generate_asset_report(category, action, condition, dept, date_from, date_to)


async def _generate_asset_report(
    category: Optional[str],
    action: Optional[str],
    condition: Optional[str],
    dept: Optional[str],
    date_from: Optional[str],
    date_to: Optional[str],
):
    supabase = get_supabase()
    resources = _resolve_resources(category)

    rows: list[dict] = []
    for resource in resources:
        loc = get_table_location(resource)
        query = (
            supabase.table(TABLE)
            .select("*")
            .eq("category", loc["category"])
            .eq("sub_category", loc["sub_category"])
        )
        res = query.execute()
        resource_rows = res.data or []
        if loc.get("sub_sub"):
            resource_rows = [r for r in resource_rows if (r.get("sub_sub") or "") == loc["sub_sub"]]
        elif loc.get("sub_sub_empty"):
            resource_rows = [r for r in resource_rows if not r.get("sub_sub")]

        for row in resource_rows:
            status_filter = action or condition
            if not matches_filter({"status": row.get("action"), "condition": row.get("condition")}, status_filter):
                continue
            if dept and str(row.get("dept") or "").upper() != dept.upper():
                continue
            if not _in_date_range(row.get("created_at"), date_from, date_to):
                continue

            rows.append(
                {
                    "resource": RESOURCE_LABELS.get(resource, resource),
                    "entityId": row.get("entity_id") or row.get("serial_number") or "-",
                    "status": get_status_value({"status": row.get("action"), "condition": row.get("condition")}) or "-",
                    "department": row.get("dept") or "-",
                    "createdAt": row.get("created_at") or "-",
                }
            )

    pdf_bytes = _build_asset_pdf(rows, category or "All Categories")
    filename = f"telventory-asset-report-{int(datetime.now(timezone.utc).timestamp())}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def _generate_mutation_report(
    status_filter: Optional[str],
    date_from: Optional[str],
    date_to: Optional[str],
):
    """Laporan Asset Mutation — sumber datanya SAMA PERSIS dengan panel
    "Asset Mutation" di Dashboard (tabel asset_requests), supaya angka
    di laporan PDF tidak pernah beda dengan yang terlihat di layar."""
    supabase = get_supabase()
    res = supabase.table(REQUESTS_TABLE).select("*").order("id", desc=True).execute()
    all_rows = res.data or []

    rows: list[dict] = []
    for row in all_rows:
        if status_filter and (row.get("status") or "").lower() != status_filter.lower():
            continue
        if not _in_date_range(row.get("created_at"), date_from, date_to):
            continue

        rows.append(
            {
                "date": str(row.get("created_at") or "-")[:10],
                "item": row.get("item_description") or row.get("sub_category") or "-",
                "category": f"{row.get('category') or '-'} / {row.get('sub_category') or '-'}",
                "type": row.get("request_type") or "-",
                "fromDept": row.get("from_department") or "-",
                "toDept": row.get("to_department") or "-",
                "requestedBy": row.get("requested_by_name") or "-",
                "approvedBy": row.get("reviewed_by_name") or "-",
                "status": row.get("status") or "-",
            }
        )

    pdf_bytes = _build_mutation_pdf(rows)
    filename = f"telventory-mutation-report-{int(datetime.now(timezone.utc).timestamp())}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _build_asset_pdf(rows: list[dict], category_label: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), title="Telventory Systems Report")
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Telventory Systems — Asset Report", styles["Title"]),
        Paragraph(f"Category: {category_label}", styles["Normal"]),
        Paragraph(f"Generated at: {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
        Paragraph(f"Total rows: {len(rows)}", styles["Normal"]),
        Spacer(1, 16),
    ]

    table_data = [["Resource", "Entity ID / Serial", "Status", "Department", "Created At"]]
    for row in rows:
        table_data.append(
            [row["resource"], row["entityId"], row["status"], row["department"], row["createdAt"]]
        )
    if len(table_data) == 1:
        table_data.append(["-", "No data matched the selected filters.", "-", "-", "-"])

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e88e5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
            ]
        )
    )
    elements.append(table)

    doc.build(elements)
    return buffer.getvalue()


def _build_mutation_pdf(rows: list[dict]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), title="Telventory Systems Mutation Report")
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Telventory Systems — Asset Mutation Report", styles["Title"]),
        Paragraph(f"Generated at: {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
        Paragraph(f"Total rows: {len(rows)}", styles["Normal"]),
        Spacer(1, 16),
    ]

    headers = ["Date", "Item", "Category / Sub", "Type", "From Dept", "To Dept", "Requested By", "Approved By", "Status"]
    table_data = [headers]
    for row in rows:
        table_data.append(
            [
                row["date"],
                row["item"],
                row["category"],
                row["type"],
                row["fromDept"],
                row["toDept"],
                row["requestedBy"],
                row["approvedBy"],
                row["status"],
            ]
        )
    if len(table_data) == 1:
        table_data.append(["-"] * (len(headers) - 1) + ["No data matched the selected filters."])

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e88e5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
            ]
        )
    )
    elements.append(table)

    doc.build(elements)
    return buffer.getvalue()
