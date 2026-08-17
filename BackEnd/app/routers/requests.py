from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.deps import get_current_user, require_admin
from app.core.supabase_client import get_supabase
from app.models.request import PublicRequest, RequestCreate, RequestReview
from app.models.user import PublicUser
from app.utils.activity import log_activity
from app.utils.resources import RESOURCE_LABELS, resource_from_table_location

router = APIRouter(prefix="/requests", tags=["requests"])

REQUESTS_TABLE = "asset_requests"
ASSETS_TABLE = "master_assets"


def _label(category: str | None, sub_category: str | None) -> str:
    resource = resource_from_table_location(category, sub_category)
    return RESOURCE_LABELS.get(resource, sub_category or category or "asset")


def _row_to_public(row: dict, asset_label: str | None = None) -> PublicRequest:
    return PublicRequest(
        id=row["id"],
        requestType=row["request_type"],
        category=row["category"],
        subCategory=row["sub_category"],
        itemDescription=row.get("item_description"),
        quantity=row.get("quantity") or 1,
        reason=row.get("reason"),
        relatedAssetId=row.get("related_asset_id"),
        relatedAssetLabel=asset_label,
        requestedById=row.get("requested_by"),
        requestedByName=row.get("requested_by_name"),
        department=row.get("department"),
        fromDepartment=row.get("from_department"),
        toDepartment=row.get("to_department"),
        status=row.get("status") or "Pending",
        reviewedByName=row.get("reviewed_by_name"),
        reviewNote=row.get("review_note"),
        createdAt=row.get("created_at"),
        reviewedAt=row.get("reviewed_at"),
    )


@router.post("", status_code=201)
async def create_request(body: RequestCreate, user: PublicUser = Depends(get_current_user)):
    """Siapa pun yang login (Admin ATAU User) boleh mengajukan permintaan
    -- ini justru fitur utamanya buat staf biasa (role "user") yang
    tidak punya akses CRUD langsung ke master data aset.

    `from_department`/`to_department` DIHITUNG OTOMATIS di sini (bukan
    input user) -- inilah yang membuat baris ini bisa langsung
    ditampilkan sebagai "mutasi" di Dashboard tanpa perlu dicatat
    manual terpisah:
      - New Installation : belum ada unit fisik -> from = kosong,
                            to = departemen si pemohon (di situlah
                            unit barunya nanti dipakai).
      - Replacement/Return : from = departemen aset yang bersangkutan
                              SAAT INI (unit itu ditarik DARI sana),
                              to = kosong (baliknya ke gudang, bukan
                              ke departemen mana pun)."""
    if body.requestType in ("Replacement", "Return") and not body.relatedAssetId:
        raise HTTPException(400, "relatedAssetId is required for Replacement/Return requests.")

    supabase = get_supabase()

    from_department = None
    to_department = None

    if body.requestType == "New Installation":
        to_department = user.department
    else:
        asset_check = (
            supabase.table(ASSETS_TABLE)
            .select("id, dept")
            .eq("id", body.relatedAssetId)
            .limit(1)
            .execute()
        )
        if not asset_check.data:
            raise HTTPException(404, "Related asset not found.")
        from_department = asset_check.data[0].get("dept")

    row = (
        supabase.table(REQUESTS_TABLE)
        .insert(
            {
                "request_type": body.requestType,
                "category": body.category,
                "sub_category": body.subCategory,
                "item_description": body.itemDescription,
                "quantity": max(1, body.quantity),
                "reason": body.reason,
                "related_asset_id": body.relatedAssetId,
                "requested_by": user.id,
                "requested_by_name": user.name,
                "department": user.department,
                "from_department": from_department,
                "to_department": to_department,
                "status": "Pending",
            }
        )
        .execute()
        .data[0]
    )

    return {"request": _row_to_public(row)}


@router.get("")
async def list_requests(
    status: str | None = Query(default=None),
    mine: bool = Query(default=False),
    limit: int = Query(default=200, le=1000),
    user: PublicUser = Depends(get_current_user),
):
    """Admin lihat SEMUA request (buat di-approve/reject, dan buat feed
    "Asset Mutation" di Dashboard). User biasa cuma lihat request
    MILIKNYA SENDIRI di halaman Requests -- baik dia set `mine=true`
    atau tidak, dipaksa di sini supaya tidak ada yang bisa intip
    request orang lain lewat query param."""
    supabase = get_supabase()
    query = supabase.table(REQUESTS_TABLE).select("*")

    if user.role != "admin" or mine:
        query = query.eq("requested_by", user.id)
    if status:
        query = query.eq("status", status)

    res = query.order("id", desc=True).limit(limit).execute()
    rows = res.data or []

    # Ambil label aset terkait (kalau ada) dalam 1 query batch, biar
    # tidak N+1 query ke master_assets satu-satu per baris request.
    asset_ids = [r["related_asset_id"] for r in rows if r.get("related_asset_id")]
    label_by_id: dict[int, str] = {}
    if asset_ids:
        assets_res = supabase.table(ASSETS_TABLE).select("id, entity_id, serial_number").in_("id", asset_ids).execute()
        for a in assets_res.data or []:
            label_by_id[a["id"]] = a.get("entity_id") or a.get("serial_number") or f"Asset #{a['id']}"

    return {
        "requests": [
            _row_to_public(r, label_by_id.get(r.get("related_asset_id"))) for r in rows
        ]
    }


@router.post("/{request_id}/approve")
async def approve_request(request_id: int, body: RequestReview, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table(REQUESTS_TABLE)
        .select("*")
        .eq("id", request_id)
        .eq("status", "Pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Request not found or already reviewed.")
    req = existing.data[0]

    # Replacement/Return -> aset terkait LANGSUNG dieksekusi mutasinya
    # begitu di-approve (dilepas dari user/PC, balik ke gudang) --
    # status langsung "Completed" karena tidak ada tahap lanjutan lagi
    # yang perlu dikerjakan admin. New Installation SENGAJA berhenti di
    # "Approved": belum ada unit fisik spesifik yang dipilih, admin
    # tetap perlu menambahkan asetnya secara manual (lewat Add Asset)
    # setelah approve ini -- baru dianggap selesai kalau itu sudah
    # dilakukan, jadi sistem tidak bisa otomatis klaim "Completed".
    final_status = "Completed" if req["request_type"] in ("Replacement", "Return") else "Approved"

    supabase.table(REQUESTS_TABLE).update(
        {
            "status": final_status,
            "reviewed_by_name": admin.name,
            "review_note": body.note,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
    ).eq("id", request_id).execute()

    asset_label = None

    if req.get("related_asset_id"):
        asset_res = supabase.table(ASSETS_TABLE).select("*").eq("id", req["related_asset_id"]).limit(1).execute()
        if asset_res.data:
            asset = asset_res.data[0]
            asset_label = asset.get("entity_id") or asset.get("serial_number") or f"Asset #{asset['id']}"

            supabase.table(ASSETS_TABLE).update(
                {
                    "assign_to": "",
                    "pc_name": "",
                    "dept": "",
                    "location": "Warehouse",
                    "action": "IN STORE",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            ).eq("id", asset["id"]).execute()

            log_activity(
                resource=_label(asset.get("category"), asset.get("sub_category")),
                type="Updated",
                title=f"{req['request_type']}: {asset_label}",
                description=f"{admin.name} approved a {req['request_type'].lower()} request for {asset_label}",
                user_name=admin.name,
            )

    updated = supabase.table(REQUESTS_TABLE).select("*").eq("id", request_id).limit(1).execute()
    return {"request": _row_to_public(updated.data[0], asset_label)}


@router.post("/{request_id}/reject")
async def reject_request(request_id: int, body: RequestReview, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table(REQUESTS_TABLE)
        .select("*")
        .eq("id", request_id)
        .eq("status", "Pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Request not found or already reviewed.")

    supabase.table(REQUESTS_TABLE).update(
        {
            "status": "Rejected",
            "reviewed_by_name": admin.name,
            "review_note": body.note,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
    ).eq("id", request_id).execute()

    updated = supabase.table(REQUESTS_TABLE).select("*").eq("id", request_id).limit(1).execute()
    return {"request": _row_to_public(updated.data[0])}
