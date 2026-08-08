from fastapi import APIRouter, HTTPException, Depends
from app.core.supabase_client import get_supabase
from app.models.user import AccountRequestCreate, PendingRegisterResponse, MeResponse, PublicUser
from app.core.deps import get_current_user
from app.services.email_service import notify_admins_new_request

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/request-account", status_code=201, response_model=PendingRegisterResponse)
async def request_account(body: AccountRequestCreate):
    """Pengganti /auth/register lama. TIDAK membuat akun Supabase Auth
    sama sekali di sini — cuma mencatat pengajuan (nama, email,
    departemen) ke tabel `account_requests`. Akun Auth beneran baru
    dibuat admin lewat POST /account-requests/{id}/approve, dengan
    password default (lihat routers/account_requests.py)."""
    supabase = get_supabase()
    email = body.email.strip().lower()

    if not all([body.fullName.strip(), email, body.department.strip()]):
        raise HTTPException(400, "All fields are required.")

    # Sudah jadi user aktif?
    existing_user = supabase.table("users").select("id").eq("email", email).execute()
    if existing_user.data:
        raise HTTPException(409, "Email already registered.")

    # Sudah ada pengajuan yang masih pending untuk email ini?
    existing_request = (
        supabase.table("account_requests")
        .select("id")
        .eq("email", email)
        .eq("status", "pending")
        .execute()
    )
    if existing_request.data:
        raise HTTPException(409, "There is already a pending request for this email.")

    row = (
        supabase.table("account_requests")
        .insert(
            {
                "full_name": body.fullName.strip(),
                "email": email,
                "department": body.department.strip(),
                "status": "pending",
            }
        )
        .execute()
        .data[0]
    )

    # Aktivitas pengajuan akun SENGAJA tidak dicatat ke tabel `activities`
    # — Recent Activity di Dashboard sekarang cuma menampilkan kegiatan
    # terkait aset, bukan kegiatan administrasi akun.

    # Notifikasi ke semua Admin aktif (best-effort, tidak
    # menggagalkan request kalau email gagal terkirim). Pakai ilike
    # (case-insensitive) karena nilai role di DB bisa "Admin"/"admin"/
    # "ADMIN" tergantung siapa yang input — .eq() case-sensitive bisa
    # bikin 0 hasil ketemu padahal ada admin aktif.
    try:
        admins = (
            supabase.table("users")
            .select("email")
            .ilike("role", "admin")
            .eq("status", 1)
            .execute()
        )
        sent = notify_admins_new_request(
            admin_emails=[a["email"] for a in (admins.data or [])],
            requester_name=row["full_name"],
            requester_email=row["email"],
            requester_department=row["department"],
        )
        if not sent:
            print(f"[auth.request_account] Notifikasi admin untuk pengajuan #{row['id']} TIDAK terkirim — cek log [email_service] di atas.")
    except Exception as e:
        print(f"[auth.request_account] Error saat notifikasi admin: {e}")

    return PendingRegisterResponse(pending=True, message="Your account request has been submitted and is awaiting admin approval.")


@router.get("/me", response_model=MeResponse)
async def me(current_user: PublicUser = Depends(get_current_user)):
    return MeResponse(user=current_user)


@router.post("/mark-password-changed")
async def mark_password_changed(current_user: PublicUser = Depends(get_current_user)):
    """Dipanggil frontend TEPAT SETELAH supabase.auth.updateUser({password})
    sukses di popup 'Segera ganti password' — supaya popup itu tidak
    muncul lagi di login-login berikutnya."""
    supabase = get_supabase()
    supabase.table("users").update({"must_change_password": False}).eq("id", current_user.id).execute()
    return {"success": True}

# Login, forgot-password, dan reset-password TIDAK ADA di sini.
# Ketiganya ditangani langsung oleh Supabase Auth dari frontend:
#   - login            -> supabase.auth.signInWithPassword()
#   - forgot password  -> supabase.auth.resetPasswordForEmail()
#   - reset password   -> supabase.auth.updateUser({ password })
# Lihat src/services/authService.js.
