from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class AccountRequestCreate(BaseModel):
    """Form pengajuan akun publik (tanpa login) — cuma nama, email,
    departemen. TIDAK ada password; password default dibuat sistem
    saat admin menyetujui pengajuan (lihat routers/account_requests.py)."""
    fullName: str
    email: EmailStr
    department: str


class PublicAccountRequest(BaseModel):
    id: int
    fullName: str
    email: str
    department: str
    status: Literal["pending", "approved", "declined"]
    createdAt: str


class UpdateUserRequest(BaseModel):
    fullName: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    employeeId: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[Literal["superuser", "admin", "user"]] = None
    password: Optional[str] = None


class PublicUser(BaseModel):
    id: int
    name: str
    email: str
    employeeId: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    role: Literal["superuser", "admin", "user"]
    status: Literal["pending", "approved"] = "approved"
    adminRequestStatus: Optional[Literal["pending", "approved", "declined"]] = None
    mustChangePassword: bool = False


class PendingRegisterResponse(BaseModel):
    """Dipakai sebagai response body POST /auth/request-account."""
    pending: bool = True
    message: str


class MeResponse(BaseModel):
    user: PublicUser
