from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.core.deps import require_admin
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser
from app.services.email_service import send_account_created_email
from app.utils.activity import log_activity
from app.utils.user_normalize import row_to_public_account_request, row_to_public_user

router = APIRouter(prefix="/account-requests", tags=["account-requests"])


@router.get("")
async def list_account_requests(requester: PublicUser = Depends(require_admin)):
    """Daftar semua pengajuan akun yang masih menunggu keputusan admin.
    Ini yang menggantikan GET /users/pending lama."""
    supabase = get_supabase()
    res = (
        supabase.table("account_requests")
        .select("*")
        .eq("status", "pending")
        .order("id", desc=False)
        .execute()
    )
    return {"requests": [row_to_public_account_request(r) for r in res.data]}


@router.post("/{request_id}/approve")
async def approve_account_request(request_id: int, requester: PublicUser = Depends(require_admin)):
    """Admin menyetujui pengajuan -> BARU di sinilah akun Supabase Auth
    dibuat, dengan password default. User wajib ganti password di
    login pertamanya (must_change_password = true). Email berisi
    password dikirim ke user."""
    supabase = get_supabase()

    existing = (
        supabase.table("account_requests")
        .select("*")
        .eq("id", request_id)
        .eq("status", "pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Account request not found.")
    req = existing.data[0]

    # Jaga-jaga: email sudah didaftarkan orang lain di antara waktu
    # request dibuat dan sekarang di-approve.
    already_user = supabase.table("users").select("id").eq("email", req["email"]).execute()
    if already_user.data:
        raise HTTPException(409, "This email is already registered as a user.")

    try:
        auth_user = supabase.auth.admin.create_user(
            {
                "email": req["email"],
                "password": settings.default_user_password,
                "email_confirm": True,
                "user_metadata": {"full_name": req["full_name"]},
            }
        )
    except Exception as e:
        raise HTTPException(400, f"Failed to create auth user: {str(e)}")

    auth_uid = auth_user.user.id

    try:
        user_row = (
            supabase.table("users")
            .insert(
                {
                    "auth_uid": auth_uid,
                    "full_name": req["full_name"],
                    "email": req["email"],
                    "department": req["department"],
                    "role": "Staff",
                    "status": 1,  # approved langsung, tidak ada tahap pending lagi di sisi users
                    "must_change_password": True,
                }
            )
            .execute()
            .data[0]
        )
    except Exception as e:
        # Rollback: jangan tinggalkan akun Auth yatim piatu.
        supabase.auth.admin.delete_user(auth_uid)
        raise HTTPException(400, f"Failed to create user profile: {str(e)}")

    supabase.table("account_requests").update({"status": "approved"}).eq("id", request_id).execute()

    log_activity(
        type="Created",
        title="Account request approved",
        description=f"{requester.name} approved {req['full_name']}'s account request",
        user_name=requester.name,
    )

    try:
        send_account_created_email(
            to_email=req["email"],
            full_name=req["full_name"],
            password=settings.default_user_password,
        )
    except Exception:
        pass

    return {"user": row_to_public_user(user_row)}


@router.post("/{request_id}/decline")
async def decline_account_request(request_id: int, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table("account_requests")
        .select("*")
        .eq("id", request_id)
        .eq("status", "pending")
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Account request not found.")

    supabase.table("account_requests").update({"status": "declined"}).eq("id", request_id).execute()

    log_activity(
        type="Deleted",
        title="Account request declined",
        description=f"{requester.name} declined {existing.data[0]['full_name']}'s account request",
        user_name=requester.name,
    )
    return {"success": True}
