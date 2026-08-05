"""
utils/user_normalize.py
------------------------------------------------------------------
Tabel `users` ASLI di Supabase kamu memakai konvensi yang beda dari
yang API-nya expose ke frontend:

  - `role`   di DB   : teks "Superuser" / "Admin" / "Staff" (bebas huruf besar-kecil)
             di API   : "superuser" / "admin" / "user"       <- frontend baca ini
  - `status` di DB   : angka 1 (approved/aktif) / 0 (pending)
             di API   : "approved" / "pending"      <- frontend baca ini
  - `phone`  di DB   : angka (kolom INTEGER/BIGINT!)
             di API   : teks bebas (boleh ada "0" di depan, spasi, dst)

Semua konversi 2 arah ada di sini, satu tempat, supaya
deps.py / auth.py / users.py tidak masing-masing menebak sendiri.

Level akses (3 tingkat):
  - superuser : CRUD penuh + satu-satunya yang boleh menghapus/mengubah
                akun Admin atau Superuser lain.
  - admin     : CRUD penuh ke data aset, TAPI tidak boleh menghapus atau
                mengubah akun Superuser.
  - user      : read-only (tidak bisa create/update/delete apa pun).

Nilai teks "Superuser"/"Admin"/"Staff" di DB bisa diubah bebas lewat
ADMIN_REGISTRATION_CODE / SUPERUSER_REGISTRATION_CODE di .env — kalau
mau ganti nilai literalnya, cukup edit `api_role_to_db()` di bawah.

CATATAN PENTING soal `phone`: karena kolomnya di database bertipe
angka, nomor yang diawali "0" (umum di Indonesia, mis. "0852...")
akan KEHILANGAN angka 0 di depan begitu disimpan sebagai integer
("0852" jadi cuma disimpan sebagai 852). Ini keterbatasan tipe kolom
di database, bukan bug di kode. Kalau ini masalah, solusi permanennya
adalah ubah tipe kolom `phone` di Supabase jadi TEXT:

    ALTER TABLE users ALTER COLUMN phone TYPE TEXT;

Setelah itu nomor akan tersimpan & tampil apa adanya tanpa perlu
konversi sama sekali (kode di sini otomatis tetap jalan normal, tidak
perlu diubah lagi).
------------------------------------------------------------------
"""
from typing import Any, Optional

from app.models.user import PublicUser


def _normalize_role(role_raw: str) -> str:
    value = role_raw.strip().lower()
    if value == "superuser":
        return "superuser"
    if value == "admin":
        return "admin"
    return "user"


def row_to_public_user(row: dict[str, Any]) -> PublicUser:
    """1 baris tabel users (format asli DB) -> PublicUser (format API)."""
    role = _normalize_role(str(row.get("role") or ""))

    status_raw = row.get("status")
    if isinstance(status_raw, bool):
        status = "approved" if status_raw else "pending"
    elif isinstance(status_raw, (int, float)):
        status = "approved" if int(status_raw) == 1 else "pending"
    elif isinstance(status_raw, str) and status_raw.strip().lower() in ("approved", "pending"):
        status = status_raw.strip().lower()
    else:
        # Nilai tak dikenal — jangan sampai bikin API 500, anggap approved
        # supaya user lama (yang sudah bisa login sebelumnya) tidak ke-lock.
        status = "approved"

    phone_raw = row.get("phone")
    phone = None if phone_raw in (None, "") else str(phone_raw)

    admin_request_raw = row.get("admin_request_status")
    admin_request_status = (
        admin_request_raw.strip().lower()
        if isinstance(admin_request_raw, str) and admin_request_raw.strip().lower() in ("pending", "approved", "declined")
        else None
    )

    return PublicUser(
        id=row["id"],
        name=row["full_name"],
        email=row["email"],
        employeeId=row.get("employee_id"),
        department=row.get("department"),
        phone=phone,
        role=role,
        status=status,
        adminRequestStatus=admin_request_status,
        mustChangePassword=bool(row.get("must_change_password") or False),
    )


def row_to_public_account_request(row: dict[str, Any]) -> "PublicAccountRequest":
    """1 baris tabel account_requests (format asli DB) -> format API."""
    from app.models.user import PublicAccountRequest  # local import: hindari circular import

    return PublicAccountRequest(
        id=row["id"],
        fullName=row["full_name"],
        email=row["email"],
        department=row["department"],
        status=row.get("status") or "pending",
        createdAt=str(row.get("created_at") or ""),
    )


def api_role_to_db(role: Optional[str]) -> str:
    """"superuser"/"admin"/"user" (API) -> nilai asli di kolom DB."""
    value = (role or "").strip().lower()
    if value == "superuser":
        return "Superuser"
    if value == "admin":
        return "Admin"
    return "Staff"


def api_status_to_db(status: str) -> int:
    """"approved"/"pending" (API) -> 1/0 (nilai asli di DB)."""
    return 1 if status == "approved" else 0


def phone_to_db(phone: Optional[str]):
    """Teks bebas (API) -> angka (kolom DB). Lihat catatan soal angka 0
    di depan hilang, di docstring atas."""
    if not phone:
        return None
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    return int(digits) if digits else None


def superuser_exists(supabase, exclude_id: Optional[int] = None) -> bool:
    """True kalau SUDAH ADA akun Superuser di sistem (selain `exclude_id`
    kalau diisi). Dipakai untuk membatasi sistem cuma boleh punya SATU
    Superuser — dicek di auth.py (saat register) dan users.py (saat
    admin/superuser mengubah role seseorang jadi Superuser)."""
    res = supabase.table("users").select("id").ilike("role", "Superuser").execute()
    ids = [row["id"] for row in (res.data or [])]
    if exclude_id is not None:
        ids = [i for i in ids if i != exclude_id]
    return len(ids) > 0
