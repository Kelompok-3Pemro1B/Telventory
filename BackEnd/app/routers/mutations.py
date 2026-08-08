from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.deps import get_current_user, require_admin
from app.core.supabase_client import get_supabase
from app.models.mutation import MutationCreate
from app.models.user import PublicUser
from app.services import rag_service
from app.utils.activity import log_activity
from app.utils.resources import RESOURCE_LABELS, resource_from_table_location

router = APIRouter(prefix="/mutations", tags=["mutations"])

ASSETS_TABLE = "master_assets"
MUTATIONS_TABLE = "asset_mutations"


def _label(category: str | None, sub_category: str | None) -> str:
    resource = resource_from_table_location(category, sub_category)
    return RESOURCE_LABELS.get(resource, sub_category or category or "asset")


def _row_to_public(row: dict) -> dict:
    return {
        "id": row["id"],
        "assetId": row.get("asset_id"),
        "assetLabel": row.get("asset_label"),
        "category": row.get("category"),
        "subCategory": row.get("sub_category"),
        "mutationType": row.get("mutation_type"),
        "fromAssignTo": row.get("from_assign_to"),
        "toAssignTo": row.get("to_assign_to"),
        "fromPcName": row.get("from_pc_name"),
        "toPcName": row.get("to_pc_name"),
        "fromDept": row.get("from_dept"),
        "toDept": row.get("to_dept"),
        "fromLocation": row.get("from_location"),
        "toLocation": row.get("to_location"),
        "reason": row.get("reason"),
        "processedBy": row.get("processed_by"),
        "mutationDate": str(row.get("mutation_date")) if row.get("mutation_date") else None,
        "createdAt": row.get("created_at"),
    }


@router.get("")
async def list_mutations(
    asset_id: int | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=200, le=1000),
    user: PublicUser = Depends(get_current_user),
):
    """Riwayat mutasi — read-only, boleh diakses siapa saja yang login
    (Admin & User) supaya semua pihak bisa lihat audit trail-nya."""
    supabase = get_supabase()
    query = supabase.table(MUTATIONS_TABLE).select("*")
    if asset_id:
        query = query.eq("asset_id", asset_id)
    if category:
        query = query.eq("category", category)
    res = query.order("id", desc=True).limit(limit).execute()
    return {"mutations": [_row_to_public(r) for r in res.data or []]}


@router.post("", status_code=201)
async def create_mutation(body: MutationCreate, admin: PublicUser = Depends(require_admin)):
    """Catat 1 perpindahan aset (siapa pegang, PC mana, dept mana, lokasi
    mana) DAN langsung terapkan perubahan itu ke baris master_assets
    yang bersangkutan -- 1 aksi, 2 efek (audit trail + data aset
    ter-update), supaya tidak ada celah mutasi yang "kecatat tapi
    datanya nggak berubah" atau sebaliknya."""
    supabase = get_supabase()

    existing = supabase.table(ASSETS_TABLE).select("*").eq("id", body.assetId).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Asset not found.")
    asset = existing.data[0]

    from_assign_to = asset.get("assign_to")
    from_pc_name = asset.get("pc_name")
    from_dept = asset.get("dept")
    from_location = asset.get("location")

    to_assign_to = body.toAssignTo
    to_pc_name = body.toPcName
    to_dept = body.toDept
    to_location = body.toLocation
    new_action = None

    if body.mutationType == "Return":
        # Default masuk akal untuk "Return": balik ke gudang, lepas dari
        # siapa pun/PC mana pun -- KECUALI admin sudah override manual
        # lewat field to_* di form.
        to_assign_to = body.toAssignTo if body.toAssignTo is not None else ""
        to_pc_name = body.toPcName if body.toPcName is not None else ""
        to_dept = body.toDept if body.toDept is not None else ""
        to_location = body.toLocation if body.toLocation is not None else "Warehouse"
        new_action = "IN STORE"
    elif body.mutationType == "Retire":
        new_action = "BROKEN"

    # Field yang tetap None (tidak diisi & tidak kena default di atas)
    # berarti "tidak berubah" -- dipakai balik nilai lama, BUKAN ditimpa
    # NULL, supaya data yang tidak relevan dengan mutasi ini tidak ikut
    # hilang.
    update_payload = {
        "assign_to": to_assign_to if to_assign_to is not None else from_assign_to,
        "pc_name": to_pc_name if to_pc_name is not None else from_pc_name,
        "dept": to_dept if to_dept is not None else from_dept,
        "location": to_location if to_location is not None else from_location,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if new_action:
        update_payload["action"] = new_action

    supabase.table(ASSETS_TABLE).update(update_payload).eq("id", body.assetId).execute()

    mutation_date = body.mutationDate or date.today().isoformat()
    asset_label = asset.get("entity_id") or asset.get("serial_number") or f"Asset #{asset['id']}"

    mutation_row = (
        supabase.table(MUTATIONS_TABLE)
        .insert(
            {
                "asset_id": asset["id"],
                "asset_label": asset_label,
                "category": asset.get("category"),
                "sub_category": asset.get("sub_category"),
                "mutation_type": body.mutationType,
                "from_assign_to": from_assign_to,
                "to_assign_to": update_payload["assign_to"],
                "from_pc_name": from_pc_name,
                "to_pc_name": update_payload["pc_name"],
                "from_dept": from_dept,
                "to_dept": update_payload["dept"],
                "from_location": from_location,
                "to_location": update_payload["location"],
                "reason": body.reason,
                "processed_by": admin.name,
                "mutation_date": mutation_date,
            }
        )
        .execute()
        .data[0]
    )

    log_activity(
        resource=_label(asset.get("category"), asset.get("sub_category")),
        type="Updated",
        title=f"{body.mutationType}: {asset_label}",
        description=(
            f"{admin.name} recorded a {body.mutationType.lower()} mutation for {asset_label}"
            + (f" — {body.reason}" if body.reason else "")
        ),
        user_name=admin.name,
    )
    rag_service.rebuild_index_safe()

    return {"mutation": _row_to_public(mutation_row)}
