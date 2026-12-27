from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TicketOut(BaseModel):
    id: int
    tenant_id: int
    title: str
    description: str
    severity: str
    category: str
    status: str
    created_by: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketListResponse(BaseModel):
    items: list[TicketOut]
    total: int
    limit: int
    offset: int
