from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import get_current_user, require_admin
from app.core.security import validate_password_strength
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser, UpdateUserRequest
from app.utils.activity import log_activity
from app.utils.user_normalize import (
    api_role_to_db,
    api_status_to_db,
    phone_to_db,
    row_to_public_user,
    superuser_exists,
)

router = APIRouter(prefix="/users", tags=["users"])

APPROVED_DB = api_status_to_db("approved")  # 1
PENDING_DB = api_status_to_db("pending")    # 0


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

# GET /users/pending dan POST /users/{id}/approve|decline (untuk
# self-registration lama) SUDAH DIHAPUS — diganti alur "pengajuan akun"
# di app/routers/account_requests.py (GET /account-requests,
# POST /account-requests/{id}/approve|decline). Sekarang setiap baris
# di tabel `users` sudah pasti berstatus approved sejak awal, dibuat
# admin lewat approve_account_request().


@router.post("/request-admin")
async def request_admin_access(requester: PublicUser = Depends(get_current_user)):
    """Dipanggil oleh akun role 'user' (Guest) dari popup 'Request Admin
    Access' di Dashboard. Cuma menandai admin_request_status = 'pending',
    TIDAK langsung mengubah role — perubahan role tetap lewat Admin Portal
    (approve-admin di bawah)."""
    if requester.role in ("admin", "superuser"):
        raise HTTPException(400, "You already have administrator access.")
    if requester.adminRequestStatus == "pending":
        raise HTTPException(409, "You already have a pending admin access request.")

    supabase = get_supabase()
    supabase.table("users").update({"admin_request_status": "pending"}).eq(
        "id", requester.id
    ).execute()

    log_activity(
        type="Created",
        title="Admin access requested",
        description=f"{requester.name} requested administrator access",
        user_name=requester.name,
    )
    return {"adminRequestStatus": "pending"}


@router.get("/admin-requests")
async def list_admin_requests(requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    res = (
        supabase.table("users")
        .select("*")
        .eq("admin_request_status", "pending")
        .order("id", desc=False)
        .execute()
    )
    return {"users": [row_to_public_user(r) for r in res.data]}


@router.post("/{user_id}/approve-admin")
async def approve_admin_request(user_id: int, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table("users")
        .select("*")
        .eq("id", user_id)
        .eq("admin_request_status", "pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Admin access request not found.")

    supabase.table("users").update(
        {"role": api_role_to_db("admin"), "admin_request_status": "approved"}
    ).eq("id", user_id).execute()
    updated = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()

    log_activity(
        type="Updated",
        title="Admin access approved",
        description=f"{requester.name} approved {existing.data[0]['full_name']}'s admin access request",
        user_name=requester.name,
    )
    return {"user": row_to_public_user(updated.data[0])}


@router.post("/{user_id}/decline-admin")
async def decline_admin_request(user_id: int, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table("users")
        .select("*")
        .eq("id", user_id)
        .eq("admin_request_status", "pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Admin access request not found.")

    supabase.table("users").update({"admin_request_status": "declined"}).eq(
        "id", user_id
    ).execute()

    log_activity(
        type="Updated",
        title="Admin access declined",
        description=f"{requester.name} declined {existing.data[0]['full_name']}'s admin access request",
        user_name=requester.name,
    )
    return {"success": True}


@router.put("/{user_id}")
async def update_user(user_id: int, body: UpdateUserRequest, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing_res = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing_res.data:
        raise HTTPException(404, "User not found.")
    existing = existing_res.data[0]
    target = row_to_public_user(existing)

    # Admin (bukan Superuser) tidak boleh menyentuh akun Superuser sama
    # sekali lewat endpoint ini — baik ubah data maupun ubah role-nya.
    if requester.role == "admin" and target.role == "superuser":
        raise HTTPException(403, "Admins cannot modify a Superuser account.")

    # Perubahan ROLE: Admin & Superuser sama-sama boleh toggle role
    # antara "user" <-> "admin". Tapi cuma Superuser yang boleh
    # memberikan/mencabut role "superuser" — dan target yang sudah
    # Superuser sama sekali tidak bisa disentuh Admin (sudah ditolak di
    # atas), jadi baris ini jaga-jaga tambahan saja.
    if body.role and body.role != target.role:
        if requester.role not in ("superuser", "admin"):
            raise HTTPException(403, "You are not allowed to change a user's role.")

        if (body.role == "superuser" or target.role == "superuser") and requester.role != "superuser":
            raise HTTPException(403, "Only a Superuser can grant or change the Superuser role.")

        # Admin tidak boleh mengubah role sesama Admin (cuma Superuser
        # yang boleh menaikkan/menurunkan role akun Admin lain).
        if requester.role == "admin" and target.role == "admin":
            raise HTTPException(403, "Admins cannot change another Admin's role.")

        # Nobody can change their own role via this endpoint (avoids
        # accidental self-lockout, applies to Admin too, not just Superuser).
        if target.id == requester.id:
            raise HTTPException(400, "You cannot change your own role.")

        # Sistem cuma boleh punya SATU Superuser aktif.
        if body.role == "superuser" and superuser_exists(supabase, exclude_id=target.id):
            raise HTTPException(
                409,
                "A Superuser account already exists. Demote or transfer the existing Superuser first.",
            )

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
        "role": api_role_to_db(body.role) if body.role in ("superuser", "admin", "user") else existing["role"],
    }
    if body.phone is not None:
        update_payload["phone"] = phone_to_db(body.phone)

    supabase.table("users").update(update_payload).eq("id", user_id).execute()
    updated = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()

    log_activity(
        type="Updated",
        title="User updated",
        description=f"{requester.name} updated {target.name}'s account",
        user_name=requester.name,
    )
    return {"user": row_to_public_user(updated.data[0])}


@router.delete("/{user_id}")
async def delete_user(user_id: int, requester: PublicUser = Depends(require_admin)):
    if user_id == requester.id:
        raise HTTPException(400, "You cannot delete your own account.")

    supabase = get_supabase()
    existing = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "User not found.")

    target = row_to_public_user(existing.data[0])
    if requester.role == "admin" and target.role == "superuser":
        raise HTTPException(403, "Admins cannot delete a Superuser account.")
    if requester.role == "admin" and target.role == "admin":
        raise HTTPException(403, "Admins cannot delete another Admin account.")

    supabase.table("users").delete().eq("id", user_id).execute()
    auth_uid = existing.data[0].get("auth_uid")
    if auth_uid:
        try:
            supabase.auth.admin.delete_user(auth_uid)
        except Exception:
            pass

    log_activity(
        type="Deleted",
        title="User deleted",
        description=f"{requester.name} deleted {target.name}'s account ({target.role})",
        user_name=requester.name,
    )
    return {"success": True}
