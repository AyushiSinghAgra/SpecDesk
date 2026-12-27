from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.models import Ticket, User
from app.db.session import get_db
from app.schemas.ticket import TicketListResponse

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=TicketListResponse)
def list_tickets(
    status: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketListResponse:
    query = db.query(Ticket).filter(Ticket.tenant_id == current_user.tenant_id)
    if status is not None:
        query = query.filter(Ticket.status == status)
    if severity is not None:
        query = query.filter(Ticket.severity == severity)

    total = query.count()
    items = query.order_by(Ticket.id.asc()).offset(offset).limit(limit).all()
    return TicketListResponse(items=items, total=total, limit=limit, offset=offset)
