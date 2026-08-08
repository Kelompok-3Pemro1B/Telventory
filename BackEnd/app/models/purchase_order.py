from typing import Literal, Optional

from pydantic import BaseModel, Field

PoStatus = Literal["Ordered", "Received", "Cancelled"]


class VendorCreate(BaseModel):
    name: str
    contactPerson: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None


class PublicVendor(BaseModel):
    id: int
    name: str
    contactPerson: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    createdAt: Optional[str] = None


class POItemInput(BaseModel):
    category: str
    subCategory: str
    itemName: Optional[str] = None
    brand: Optional[str] = None
    quantity: int = 1
    unitPrice: float = 0


class PurchaseOrderCreate(BaseModel):
    vendorId: int
    estimatedArrival: Optional[str] = None  # "YYYY-MM-DD"
    notes: Optional[str] = None
    items: list[POItemInput] = Field(default_factory=list)


class PoStatusUpdate(BaseModel):
    status: PoStatus


class PublicPOItem(BaseModel):
    id: int
    category: str
    subCategory: str
    itemName: Optional[str] = None
    brand: Optional[str] = None
    quantity: int
    unitPrice: float = 0


class PublicPurchaseOrder(BaseModel):
    id: int
    poNumber: str
    vendorId: Optional[int] = None
    vendorName: Optional[str] = None
    status: PoStatus
    orderDate: Optional[str] = None
    estimatedArrival: Optional[str] = None
    receivedAt: Optional[str] = None
    notes: Optional[str] = None
    createdBy: Optional[str] = None
    createdAt: Optional[str] = None
    items: list[PublicPOItem] = Field(default_factory=list)
    itemCount: int = 0
    totalValue: float = 0
