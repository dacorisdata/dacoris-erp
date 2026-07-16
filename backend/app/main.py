from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import SessionLocal
from app.routers import auth, sis, lms, finance, hrms, rms_integration, grants
from app.services.grants import auto_retire_expired_opportunities


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        retired = auto_retire_expired_opportunities(db)
        if retired:
            print(f"Auto-retired {retired} expired grant opportunities")
    finally:
        db.close()
    yield


app = FastAPI(
    title="DACORIS ERP API",
    description="Student Information, Learning Management, Finance & HR Management System",
    version="1.0.0",
    lifespan=lifespan,
)

cors_kwargs = {
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}
if settings.ENVIRONMENT == "development":
    cors_kwargs["allow_origin_regex"] = r"https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)(:\d+)?"
else:
    cors_kwargs["allow_origins"] = [
        origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()
    ]

app.add_middleware(CORSMiddleware, **cors_kwargs)

app.include_router(auth.router)
app.include_router(sis.router)
app.include_router(lms.router)
app.include_router(finance.router)
app.include_router(hrms.router)
app.include_router(rms_integration.router)
app.include_router(grants.router)

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "DACORIS ERP"}
