from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.config import settings
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser
from app.utils.user_normalize import row_to_public_user

bearer_scheme = HTTPBearer(auto_error=False)


def is_bootstrap_superadmin(email: str) -> bool:
    return bool(settings.superadmin_email) and email == settings.superadmin_email


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> PublicUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Unauthorized. Please sign in.")

    supabase = get_supabase()

    # Validasi token Supabase (dikirim apiClient dari access_token sesi
    # supabase-js di frontend) langsung ke Supabase Auth.
    try:
        user_auth = supabase.auth.get_user(credentials.credentials)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token or session expired.")

    if not user_auth or not user_auth.user:
        raise HTTPException(status_code=401, detail="Unauthorized.")

    user_id = user_auth.user.id  # ID dari Supabase adalah UUID (string)
    user_email = user_auth.user.email

    # Ambil data profil dari tabel public.users
    res = (
        supabase.table("users")
        .select(
            "id, auth_uid, full_name, email, employee_id, department, phone, role, status, "
            "admin_request_status, must_change_password"
        )
        .eq("auth_uid", user_id)
        .limit(1)
        .execute()
    )

    if not res.data:
        raise HTTPException(status_code=401, detail="User profile not found in database.")

    user_data = res.data[0]

    if is_bootstrap_superadmin(user_email):
        user_data["role"] = "superuser"

    return row_to_public_user(user_data)


async def require_admin(user: PublicUser = Depends(get_current_user)) -> PublicUser:
    """Akses Admin ATAU Superuser (Superuser otomatis punya semua hak Admin)."""
    if user.role in ("admin", "superuser"):
        return user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Forbidden. Admin access required.",
    )


async def require_superuser(user: PublicUser = Depends(get_current_user)) -> PublicUser:
    """Akses khusus Superuser."""
    if user.role == "superuser":
        return user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Forbidden. Superuser access required.",
    )
