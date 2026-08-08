from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import require_admin
from app.core.supabase_client import get_supabase
from app.models.purchase_order import PublicVendor, VendorCreate
from app.models.user import PublicUser

router = APIRouter(prefix="/vendors", tags=["vendors"])

TABLE = "vendors"


def _row_to_public(row: dict) -> PublicVendor:
    return PublicVendor(
        id=row["id"],
        name=row["name"],
        contactPerson=row.get("contact_person"),
        phone=row.get("phone"),
        email=row.get("email"),
        address=row.get("address"),
        createdAt=row.get("created_at"),
    )


@router.get("")
async def list_vendors(admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    res = supabase.table(TABLE).select("*").order("name").execute()
    return {"vendors": [_row_to_public(r) for r in res.data or []]}


@router.post("", status_code=201)
async def create_vendor(body: VendorCreate, admin: PublicUser = Depends(require_admin)):
    if not body.name.strip():
        raise HTTPException(400, "Vendor name is required.")
    supabase = get_supabase()
    row = (
        supabase.table(TABLE)
        .insert(
            {
                "name": body.name.strip(),
                "contact_person": body.contactPerson,
                "phone": body.phone,
                "email": body.email,
                "address": body.address,
            }
        )
        .execute()
        .data[0]
    )
    return {"vendor": _row_to_public(row)}


@router.put("/{vendor_id}")
async def update_vendor(vendor_id: int, body: VendorCreate, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = supabase.table(TABLE).select("id").eq("id", vendor_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Vendor not found.")

    supabase.table(TABLE).update(
        {
            "name": body.name.strip(),
            "contact_person": body.contactPerson,
            "phone": body.phone,
            "email": body.email,
            "address": body.address,
        }
    ).eq("id", vendor_id).execute()

    updated = supabase.table(TABLE).select("*").eq("id", vendor_id).limit(1).execute()
    return {"vendor": _row_to_public(updated.data[0])}


@router.delete("/{vendor_id}")
async def delete_vendor(vendor_id: int, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = supabase.table(TABLE).select("id").eq("id", vendor_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Vendor not found.")

    # Jangan sampai vendor yang masih dipakai di PO manapun bisa
    # dihapus begitu saja -- PO lama jadi kehilangan referensi vendor-nya.
    linked_po = supabase.table("purchase_orders").select("id").eq("vendor_id", vendor_id).limit(1).execute()
    if linked_po.data:
        raise HTTPException(400, "This vendor is still referenced by one or more purchase orders.")

    supabase.table(TABLE).delete().eq("id", vendor_id).execute()
    return {"success": True}
