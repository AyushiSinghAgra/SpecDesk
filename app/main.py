from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import configure_logging
from app.routers.auth import router as auth_router
from app.routers.tickets import router as tickets_router
from app.routers.triage import router as triage_router

configure_logging()

app = FastAPI(title=settings.APP_NAME)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth_router, prefix="/api/v1")
app.include_router(tickets_router, prefix="/api/v1")
app.include_router(triage_router, prefix='/api/v1')
