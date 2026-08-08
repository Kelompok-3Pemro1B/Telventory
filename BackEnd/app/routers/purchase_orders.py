from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import require_admin
from app.core.supabase_client import get_supabase
from app.models.purchase_order import (
    PoStatusUpdate,
    PublicPOItem,
    PublicPurchaseOrder,
    PurchaseOrderCreate,
)
from app.models.user import PublicUser
from app.services import rag_service
from app.utils.activity import log_activity
from app.utils.resources import RESOURCE_LABELS, resource_from_table_location

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])

PO_TABLE = "purchase_orders"
ITEMS_TABLE = "purchase_order_items"
VENDORS_TABLE = "vendors"
ASSETS_TABLE = "master_assets"


def _label(category: str | None, sub_category: str | None) -> str:
    resource = resource_from_table_location(category, sub_category)
    return RESOURCE_LABELS.get(resource, sub_category or category or "asset")


def _generate_po_number(supabase) -> str:
    """Format: PO-YYYYMMDD-XXX (XXX = urutan PO hari ini, 001/002/dst)."""
    today_str = date.today().strftime("%Y%m%d")
    prefix = f"PO-{today_str}-"
    existing = (
        supabase.table(PO_TABLE)
        .select("po_number")
        .like("po_number", f"{prefix}%")
        .execute()
    )
    next_seq = len(existing.data or []) + 1
    return f"{prefix}{next_seq:03d}"


def _row_to_public(po_row: dict, items: list[dict], vendor_name: str | None) -> PublicPurchaseOrder:
    public_items = [
        PublicPOItem(
            id=i["id"],
            category=i["category"],
            subCategory=i["sub_category"],
            itemName=i.get("item_name"),
            brand=i.get("brand"),
            quantity=i.get("quantity") or 1,
            unitPrice=float(i.get("unit_price") or 0),
        )
        for i in items
    ]
    total_value = sum(i.quantity * i.unitPrice for i in public_items)

    return PublicPurchaseOrder(
        id=po_row["id"],
        poNumber=po_row["po_number"],
        vendorId=po_row.get("vendor_id"),
        vendorName=vendor_name,
        status=po_row.get("status") or "Ordered",
        orderDate=str(po_row.get("order_date")) if po_row.get("order_date") else None,
        estimatedArrival=str(po_row.get("estimated_arrival")) if po_row.get("estimated_arrival") else None,
        receivedAt=po_row.get("received_at"),
        notes=po_row.get("notes"),
        createdBy=po_row.get("created_by"),
        createdAt=po_row.get("created_at"),
        items=public_items,
        itemCount=sum(i.quantity for i in public_items),
        totalValue=total_value,
    )


def _fetch_full(supabase, po_id: int) -> PublicPurchaseOrder:
    po_res = supabase.table(PO_TABLE).select("*").eq("id", po_id).limit(1).execute()
    if not po_res.data:
        raise HTTPException(404, "Purchase order not found.")
    po_row = po_res.data[0]

    items_res = supabase.table(ITEMS_TABLE).select("*").eq("po_id", po_id).execute()

    vendor_name = None
    if po_row.get("vendor_id"):
        v_res = supabase.table(VENDORS_TABLE).select("name").eq("id", po_row["vendor_id"]).limit(1).execute()
        if v_res.data:
            vendor_name = v_res.data[0]["name"]

    return _row_to_public(po_row, items_res.data or [], vendor_name)


@router.get("")
async def list_purchase_orders(admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    po_res = supabase.table(PO_TABLE).select("*").order("id", desc=True).execute()
    po_rows = po_res.data or []
    if not po_rows:
        return {"purchaseOrders": []}

    po_ids = [p["id"] for p in po_rows]
    items_res = supabase.table(ITEMS_TABLE).select("*").in_("po_id", po_ids).execute()
    items_by_po: dict[int, list[dict]] = {}
    for it in items_res.data or []:
        items_by_po.setdefault(it["po_id"], []).append(it)

    vendor_ids = list({p["vendor_id"] for p in po_rows if p.get("vendor_id")})
    vendor_names: dict[int, str] = {}
    if vendor_ids:
        v_res = supabase.table(VENDORS_TABLE).select("id, name").in_("id", vendor_ids).execute()
        vendor_names = {v["id"]: v["name"] for v in v_res.data or []}

    return {
        "purchaseOrders": [
            _row_to_public(p, items_by_po.get(p["id"], []), vendor_names.get(p.get("vendor_id")))
            for p in po_rows
        ]
    }


@router.get("/{po_id}")
async def get_purchase_order(po_id: int, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    return {"purchaseOrder": _fetch_full(supabase, po_id)}


@router.post("", status_code=201)
async def create_purchase_order(body: PurchaseOrderCreate, admin: PublicUser = Depends(require_admin)):
    if not body.items:
        raise HTTPException(400, "A purchase order needs at least one item.")

    supabase = get_supabase()

    vendor_check = supabase.table(VENDORS_TABLE).select("id").eq("id", body.vendorId).limit(1).execute()
    if not vendor_check.data:
        raise HTTPException(404, "Vendor not found.")

    po_row = (
        supabase.table(PO_TABLE)
        .insert(
            {
                "po_number": _generate_po_number(supabase),
                "vendor_id": body.vendorId,
                "status": "Ordered",
                "estimated_arrival": body.estimatedArrival,
                "notes": body.notes,
                "created_by": admin.name,
            }
        )
        .execute()
        .data[0]
    )

    items_payload = [
        {
            "po_id": po_row["id"],
            "category": item.category,
            "sub_category": item.subCategory,
            "item_name": item.itemName,
            "brand": item.brand,
            "quantity": max(1, item.quantity),
            "unit_price": max(0, item.unitPrice),
        }
        for item in body.items
    ]
    supabase.table(ITEMS_TABLE).insert(items_payload).execute()

    log_activity(
        resource="Purchase Order",
        type="Created",
        title=f"PO {po_row['po_number']}",
        description=f"{admin.name} created purchase order {po_row['po_number']} ({len(items_payload)} item type(s))",
        user_name=admin.name,
    )

    return {"purchaseOrder": _fetch_full(supabase, po_row["id"])}


@router.put("/{po_id}/status")
async def update_po_status(po_id: int, body: PoStatusUpdate, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = supabase.table(PO_TABLE).select("*").eq("id", po_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Purchase order not found.")
    po = existing.data[0]
    current_status = po.get("status") or "Ordered"

    if current_status != "Ordered":
        raise HTTPException(400, f"Cannot change status of a PO that is already '{current_status}'.")
    if body.status == "Ordered":
        raise HTTPException(400, "PO is already in 'Ordered' status.")

    now = datetime.now(timezone.utc).isoformat()

    if body.status == "Received":
        items_res = supabase.table(ITEMS_TABLE).select("*").eq("po_id", po_id).execute()
        items = items_res.data or []
        if not items:
            raise HTTPException(400, "This PO has no items to receive.")

        unique_suffix = int(datetime.now(timezone.utc).timestamp() * 1000)
        rows_to_insert = []
        for item in items:
            qty = max(1, int(item.get("quantity") or 1))
            base_entity_id = (item.get("item_name") or item.get("sub_category") or "Item").strip()
            for i in range(qty):
                rows_to_insert.append(
                    {
                        "category": item["category"],
                        "sub_category": item["sub_category"],
                        "brand": item.get("brand"),
                        "entity_id": base_entity_id,
                        "serial_number": f"{po['po_number']}-{unique_suffix}-{i + 1}",
                        "action": "IN STORE",
                        "created_at": now,
                        "updated_at": now,
                    }
                )

        supabase.table(ASSETS_TABLE).insert(rows_to_insert).execute()

        supabase.table(PO_TABLE).update({"status": "Received", "received_at": now}).eq("id", po_id).execute()

        first = items[0]
        log_activity(
            resource=_label(first.get("category"), first.get("sub_category")),
            type="Created",
            title=f"PO {po['po_number']} received",
            description=(
                f"{admin.name} marked purchase order {po['po_number']} as received "
                f"({len(rows_to_insert)} unit(s) added to stock)"
            ),
            user_name=admin.name,
        )
        rag_service.rebuild_index_safe()
    else:
        # Cancelled -- tidak ada efek ke stok sama sekali.
        supabase.table(PO_TABLE).update({"status": "Cancelled"}).eq("id", po_id).execute()
        log_activity(
            resource="Purchase Order",
            type="Updated",
            title=f"PO {po['po_number']} cancelled",
            description=f"{admin.name} cancelled purchase order {po['po_number']}",
            user_name=admin.name,
        )

    return {"purchaseOrder": _fetch_full(supabase, po_id)}


@router.delete("/{po_id}")
async def delete_purchase_order(po_id: int, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = supabase.table(PO_TABLE).select("*").eq("id", po_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Purchase order not found.")
    if existing.data[0].get("status") == "Received":
        raise HTTPException(400, "A received PO cannot be deleted (it already affected stock).")

    supabase.table(PO_TABLE).delete().eq("id", po_id).execute()
    return {"success": True}
