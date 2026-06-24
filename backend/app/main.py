from fastapi import FastAPI

from app.api.v1.investigations import router as investigations_router
from app.core.config import get_settings


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Behavioral OSINT and network discovery API.",
)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


app.include_router(investigations_router, prefix="/api/v1")
