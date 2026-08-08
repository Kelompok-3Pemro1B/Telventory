from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AssetPayload(BaseModel):
    """Body untuk create/update satu asset. Menerima field apa saja."""

    model_config = ConfigDict(extra="allow")

    entityId: Optional[str] = None
    serialNumber: Optional[str] = None


class BulkItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    qty: Optional[int] = 1


class BulkRestockRequest(BaseModel):
    items: list[dict[str, Any]] = Field(default_factory=list)


class AssetOut(BaseModel):
    #Response asset: seluruh field payload di-spread + `id`.

    model_config = ConfigDict(extra="allow")

    id: int
