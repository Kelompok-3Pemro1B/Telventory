from typing import Literal, Optional

from pydantic import BaseModel

RequestType = Literal["New Installation", "Replacement", "Return"]
# "Completed" dipakai khusus buat Replacement/Return: begitu di-approve,
# mutasinya LANGSUNG tereksekusi (unit balik ke gudang) -- jadi tidak
# ada tahap "Approved-tapi-belum-selesai" buat 2 tipe ini, langsung
# lompat ke Completed. "New Installation" tetap berhenti di "Approved"
# karena unit fisiknya masih perlu ditambahkan manual oleh admin
# setelah ini (lihat catatan di approve_request).
RequestStatus = Literal["Pending", "Approved", "Rejected", "Completed"]


class RequestCreate(BaseModel):
    requestType: RequestType
    category: str
    subCategory: str
    itemDescription: Optional[str] = None
    quantity: int = 1
    reason: Optional[str] = None
    # Wajib diisi untuk Replacement/Return (aset yang mana yang mau
    # diganti/dikembalikan). Boleh kosong untuk New Installation.
    relatedAssetId: Optional[int] = None


class RequestReview(BaseModel):
    note: Optional[str] = None


class PublicRequest(BaseModel):
    id: int
    requestType: str
    category: str
    subCategory: str
    itemDescription: Optional[str] = None
    quantity: int
    reason: Optional[str] = None
    relatedAssetId: Optional[int] = None
    relatedAssetLabel: Optional[str] = None
    requestedById: Optional[int] = None
    requestedByName: Optional[str] = None
    department: Optional[str] = None
    # Dihitung OTOMATIS oleh backend saat request dibuat (bukan input
    # user) -- lihat catatan di routers/requests.py::create_request.
    fromDepartment: Optional[str] = None
    toDepartment: Optional[str] = None
    status: RequestStatus
    reviewedByName: Optional[str] = None
    reviewNote: Optional[str] = None
    createdAt: Optional[str] = None
    reviewedAt: Optional[str] = None
