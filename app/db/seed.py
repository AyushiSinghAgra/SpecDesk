import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.db.models import Tenant, Ticket, User
from app.db.session import SessionLocal

logger = get_logger(__name__)

DEMO_TENANTS = [
    {"slug": "tenant_a", "name": "Tenant A Corp", "daily_token_budget": 50_000},
    {"slug": "tenant_b", "name": "Tenant B Labs", "daily_token_budget": 50_000},
]

DEMO_USERS = [
    {
        "email": "admin@tenanta.local",
        "password": "Password123!",
        "role": "admin",
        "tenant_slug": "tenant_a",
    },
    {
        "email": "admin@tenantb.local",
        "password": "Password123!",
        "role": "admin",
        "tenant_slug": "tenant_b",
    },
]

SEED_FILE = Path(__file__).resolve().parents[2] / "data" / "tickets_seed.json"


def seed_database(db: Session) -> None:
    tenants_by_slug: dict[str, Tenant] = {}
    for tenant_data in DEMO_TENANTS:
        tenant = db.query(Tenant).filter(Tenant.slug == tenant_data["slug"]).first()
        if tenant is None:
            tenant = Tenant(**tenant_data)
            db.add(tenant)
            db.flush()
            logger.info(f"Created tenant: {tenant.slug}")
        tenants_by_slug[tenant.slug] = tenant

    users_by_email: dict[str, User] = {}
    for user_data in DEMO_USERS:
        user = db.query(User).filter(User.email == user_data["email"]).first()
        if user is None:
            tenant = tenants_by_slug[user_data["tenant_slug"]]
            user = User(
                email=user_data["email"],
                hashed_password=hash_password(user_data["password"]),
                role=user_data["role"],
                tenant_id=tenant.id,
            )
            db.add(user)
            db.flush()
            logger.info(f"Created user: {user.email}")
        users_by_email[user.email] = user

    tickets_payload = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    inserted_tickets = 0
    for item in tickets_payload:
        tenant = tenants_by_slug[item["tenant_slug"]]
        creator = users_by_email[item["created_by_email"]]
        existing = (
            db.query(Ticket)
            .filter(Ticket.tenant_id == tenant.id, Ticket.title == item["title"])
            .first()
        )
        if existing is None:
            db.add(
                Ticket(
                    tenant_id=tenant.id,
                    title=item["title"],
                    description=item["description"],
                    severity=item["severity"],
                    category=item["category"],
                    status=item["status"],
                    created_by=creator.id,
                )
            )
            inserted_tickets += 1

    db.commit()
    logger.info(f"Seed complete. Inserted {inserted_tickets} new tickets.")


def main() -> None:
    configure_logging()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
