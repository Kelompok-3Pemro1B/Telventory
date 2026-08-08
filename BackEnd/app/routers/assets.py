import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.core.deps import get_current_user, require_admin
from app.core.supabase_client import get_supabase
from app.models.asset import BulkRestockRequest
from app.models.user import PublicUser
from app.services import rag_service
from app.utils.activity import log_activity
from app.utils.resources import RESOURCE_LABELS, resource_from_table_location

router = APIRouter(prefix="/assets", tags=["assets"])

TABLE = "master_assets"

# Foto aset disimpan di Supabase Storage (bukan base64 di kolom DB lagi)
# — lihat scripts/create_photo_storage_bucket.sql.
PHOTO_BUCKET = "asset-photos"
ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_PHOTO_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB

# Field yang dikontrol backend, tidak boleh diisi langsung dari body request.
PROTECTED_FIELDS = {"id", "created_at", "updated_at"}
# Field murni UI di frontend yang TIDAK ADA kolomnya di database — kalau
# nyelip ke body (mis. state "badge" buat warna label), buang saja.
# "photo" SENGAJA tidak masuk sini karena sudah jadi kolom asli.
CLIENT_ONLY_FIELDS = {"badge"}


def _clean_row(body: dict) -> dict:
    row = {
        k: v
        for k, v in body.items()
        if k not in PROTECTED_FIELDS and k not in CLIENT_ONLY_FIELDS
    }

    row.pop("embedding", None)

    return row


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _label(category: str | None, sub_category: str | None) -> str:
    resource = resource_from_table_location(category, sub_category)
    return RESOURCE_LABELS.get(resource, sub_category or category or "asset")


@router.get("")
async def list_assets(
    category: str | None = Query(default=None),
    sub_category: str | None = Query(default=None),
    sub_sub: str | None = Query(default=None),
    sub_sub_empty: bool = Query(default=False),
    user: PublicUser = Depends(get_current_user),
):
    supabase = get_supabase()
    query = supabase.table(TABLE).select("*")
    if category:
        query = query.eq("category", category)
    if sub_category:
        query = query.eq("sub_category", sub_category)
    res = query.order("id", desc=False).execute()
    rows = res.data or []

    # Filter sub_sub di sisi Python (bukan lewat filter OR PostgREST)
    # supaya tidak tergantung sintaks `.or_()` yang rawan salah format,
    # dan supaya NULL maupun string kosong ("") sama-sama dianggap
    # "sub_sub kosong" tanpa perlu tahu persis mana yang dipakai di DB.
    if sub_sub:
        rows = [r for r in rows if (r.get("sub_sub") or "") == sub_sub]
    elif sub_sub_empty:
        rows = [r for r in rows if not r.get("sub_sub")]

    return rows


@router.post("", status_code=201)
async def create_asset(body: dict, admin: PublicUser = Depends(require_admin)):
    category = body.get("category")
    sub_category = body.get("sub_category")
    if not category:
        raise HTTPException(400, "category is required.")

    row = _clean_row(body)
    now = _now_iso()
    row["created_at"] = now
    row["updated_at"] = now

    supabase = get_supabase()
    inserted = supabase.table(TABLE).insert(row).execute()
    created = inserted.data[0]

    log_activity(
        resource=_label(category, sub_category),
        type="Created",
        title=created.get("entity_id") or created.get("serial_number") or sub_category or category,
        description=f"Added new asset ({created.get('entity_id') or '-'})",
        user_name=admin.name,
    )
    rag_service.rebuild_index_safe()
    return created


@router.put("/{asset_id}")
async def update_asset(asset_id: int, body: dict, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()

    existing = supabase.table(TABLE).select("*").eq("id", asset_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Asset not found.")

    row_update = _clean_row(body)
    row_update.pop("category", None)  # kategori tidak boleh diubah lewat update biasa
    row_update.pop("sub_category", None)
    row_update["updated_at"] = _now_iso()

    supabase.table(TABLE).update(row_update).eq("id", asset_id).execute()
    updated = supabase.table(TABLE).select("*").eq("id", asset_id).limit(1).execute()
    result = updated.data[0]

    log_activity(
        resource=_label(result.get("category"), result.get("sub_category")),
        type="Updated",
        title=result.get("entity_id") or result.get("serial_number") or "-",
        description=f"Admin changed asset data ({result.get('entity_id') or '-'})",
        user_name=admin.name,
    )
    rag_service.rebuild_index_safe()
    return result


@router.delete("/{asset_id}")
async def delete_asset(asset_id: int, admin: PublicUser = Depends(require_admin)):
    supabase = get_supabase()

    existing = supabase.table(TABLE).select("*").eq("id", asset_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Asset not found.")

    supabase.table(TABLE).delete().eq("id", asset_id).execute()

    deleted = existing.data[0]
    log_activity(
        resource=_label(deleted.get("category"), deleted.get("sub_category")),
        type="Deleted",
        title=deleted.get("entity_id") or "-",
        description=f"Removed asset ({deleted.get('entity_id') or '-'})",
        user_name=admin.name,
    )
    rag_service.rebuild_index_safe()
    return {"success": True}


@router.post("/upload-photo")
async def upload_photo(file: UploadFile = File(...), admin: PublicUser = Depends(require_admin)):
    """Upload 1 foto aset ke Supabase Storage (bucket `asset-photos`),
    balikin URL publiknya. Frontend simpan URL ini ke field `photo`
    lewat create/update biasa — endpoint ini TIDAK menyentuh
    master_assets sama sekali, cuma urusan file."""
    if file.content_type not in ALLOWED_PHOTO_TYPES:
        raise HTTPException(400, "Only JPG, PNG, or WEBP images are allowed.")

    contents = await file.read()
    if len(contents) > MAX_PHOTO_SIZE_BYTES:
        max_mb = MAX_PHOTO_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(400, f"Image is too large. Max size is {max_mb}MB.")

    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else "jpg"
    object_path = f"{uuid.uuid4()}.{ext}"

    supabase = get_supabase()
    supabase.storage.from_(PHOTO_BUCKET).upload(
        object_path,
        contents,
        {"content-type": file.content_type},
    )
    public_url = supabase.storage.from_(PHOTO_BUCKET).get_public_url(object_path)

    return {"url": public_url}


@router.post("/bulk-restock", status_code=201)
async def bulk_restock(body: BulkRestockRequest, admin: PublicUser = Depends(require_admin)):
    items = body.items
    if not items:
        raise HTTPException(400, "No rows to restock.")

    now = _now_iso()
    unique_suffix = int(datetime.now(timezone.utc).timestamp() * 1000)

    rows_to_insert = []
    for raw in items:
        row_template = _clean_row(raw)
        entity_id = (row_template.get("entity_id") or "").strip()
        if not entity_id:
            continue  # entity_id wajib untuk restock

        qty = max(1, int(row_template.pop("quantity", None) or 1))
        row_template.setdefault("action", "IN STORE")

        for i in range(qty):
            row = dict(row_template)
            row["entity_id"] = entity_id
            if qty > 1:
                base_serial = row.get("serial_number")
                row["serial_number"] = (
                    f"{base_serial}-R{i + 1}" if base_serial else f"{entity_id}-R{unique_suffix}-{i + 1}"
                )
            row["created_at"] = now
            row["updated_at"] = now
            rows_to_insert.append(row)

    if not rows_to_insert:
        raise HTTPException(400, "No valid rows to restock (entity_id is required).")

    supabase = get_supabase()
    inserted = supabase.table(TABLE).insert(rows_to_insert).execute()
    created = inserted.data

    log_activity(
        resource=_label(created[0].get("category"), created[0].get("sub_category")) if created else "asset",
        type="Updated",
        title=f"Bulk restock ({len(created)})",
        description=f"{admin.name} restocked {len(created)} units via CSV",
        user_name=admin.name,
    )
    rag_service.rebuild_index_safe()
    return created
