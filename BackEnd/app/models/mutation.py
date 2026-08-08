from typing import Literal, Optional

from pydantic import BaseModel

MutationType = Literal["Assign", "Transfer", "Return", "Repair", "Retire"]


class MutationCreate(BaseModel):
    """Body form 'Record Mutation' — admin pilih 1 asset yang sudah ada,
    lalu isi kondisi TUJUANNYA (to_*). Field yang tidak diisi (None)
    berarti "tidak berubah" -- backend otomatis mengisinya dari nilai
    aset saat ini."""
    assetId: int
    mutationType: MutationType
    toAssignTo: Optional[str] = None
    toPcName: Optional[str] = None
    toDept: Optional[str] = None
    toLocation: Optional[str] = None
    reason: Optional[str] = None
    mutationDate: Optional[str] = None  # "YYYY-MM-DD", default hari ini


class PublicMutation(BaseModel):
    id: int
    assetId: Optional[int] = None
    assetLabel: Optional[str] = None
    category: Optional[str] = None
    subCategory: Optional[str] = None
    mutationType: str
    fromAssignTo: Optional[str] = None
    toAssignTo: Optional[str] = None
    fromPcName: Optional[str] = None
    toPcName: Optional[str] = None
    fromDept: Optional[str] = None
    toDept: Optional[str] = None
    fromLocation: Optional[str] = None
    toLocation: Optional[str] = None
    reason: Optional[str] = None
    processedBy: Optional[str] = None
    mutationDate: Optional[str] = None
    createdAt: Optional[str] = None
