from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import require_admin
from app.core.security import validate_password_strength
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser, UpdateUserRequest
from app.utils.user_normalize import (
    api_role_to_db,
    api_status_to_db,
    phone_to_db,
    row_to_public_user,
)

router = APIRouter(prefix="/users", tags=["users"])

APPROVED_DB = api_status_to_db("approved")  # 1

# Catatan: sistem sekarang HANYA punya 2 role: "admin" dan "user" — role
# "superuser" dan seluruh fitur "Request Admin Access" (POST
# /request-admin, GET /admin-requests, POST /{id}/approve-admin,
# POST /{id}/decline-admin) SUDAH DIHAPUS. Naik/turun jadi Admin
# sekarang cuma lewat PUT /{user_id} di bawah (toggle role langsung
# oleh Admin lain), tidak ada lagi mekanisme "request & approve".
#
# Aktivitas terkait akun user (dibuat, diubah, dihapus, dsb) SENGAJA
# TIDAK dicatat ke tabel `activities` lagi — "Recent Activity" di
# Dashboard sekarang HANYA berisi kegiatan terkait aset (lihat
# app/routers/assets.py), bukan kegiatan administrasi akun.


@router.get("")
async def list_users(requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    res = (
        supabase.table("users")
        .select("*")
        .eq("status", APPROVED_DB)
        .order("id", desc=True)
        .execute()
    )
    return {"users": [row_to_public_user(r) for r in res.data]}


@router.put("/{user_id}")
async def update_user(user_id: int, body: UpdateUserRequest, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing_res = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing_res.data:
        raise HTTPException(404, "User not found.")
    existing = existing_res.data[0]
    target = row_to_public_user(existing)

    # Perubahan ROLE: cuma toggle "user" <-> "admin". Tidak ada lagi
    # tingkatan "superuser", jadi tidak ada lagi akun yang "kebal" dari
    # Admin lain lewat endpoint ini.
    if body.role and body.role != target.role:
        if target.id == requester.id:
            raise HTTPException(400, "You cannot change your own role.")

    # Semua panggilan ke Supabase Auth Admin API pakai auth_uid (UUID),
    # BUKAN id bigint kita sendiri — dua ID ini berbeda ruang.
    auth_uid = existing.get("auth_uid")
    if not auth_uid and (body.password or (body.email and body.email.strip().lower() != existing["email"])):
        raise HTTPException(400, "This user has no linked Supabase Auth account.")

    # Update password lewat Supabase Auth (bukan hash lokal lagi).
    if body.password:
        password_error = validate_password_strength(body.password)
        if password_error:
            raise HTTPException(400, password_error)
        try:
            supabase.auth.admin.update_user_by_id(auth_uid, {"password": body.password})
        except Exception as e:
            raise HTTPException(400, f"Failed to update password: {str(e)}")

    # Kalau email berubah, sinkronkan juga ke Supabase Auth supaya user
    # tetap bisa login dengan email barunya.
    new_email = body.email.strip().lower() if body.email else None
    if new_email and new_email != existing["email"]:
        try:
            supabase.auth.admin.update_user_by_id(auth_uid, {"email": new_email})
        except Exception as e:
            raise HTTPException(400, f"Failed to update auth email: {str(e)}")

    update_payload = {
        "full_name": (body.fullName or "").strip() or existing["full_name"],
        "department": (body.department.strip() if body.department is not None else existing["department"]),
        "employee_id": (body.employeeId.strip() if body.employeeId is not None else existing["employee_id"]),
        "email": new_email or existing["email"],
        "role": api_role_to_db(body.role) if body.role in ("admin", "user") else existing["role"],
    }
    if body.phone is not None:
        update_payload["phone"] = phone_to_db(body.phone)

    supabase.table("users").update(update_payload).eq("id", user_id).execute()
    updated = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()

    return {"user": row_to_public_user(updated.data[0])}


@router.delete("/{user_id}")
async def delete_user(user_id: int, requester: PublicUser = Depends(require_admin)):
    if user_id == requester.id:
        raise HTTPException(400, "You cannot delete your own account.")

    supabase = get_supabase()
    existing = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "User not found.")

    supabase.table("users").delete().eq("id", user_id).execute()
    auth_uid = existing.data[0].get("auth_uid")
    if auth_uid:
        try:
            supabase.auth.admin.delete_user(auth_uid)
        except Exception:
            pass

    return {"success": True}
