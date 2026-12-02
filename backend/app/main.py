import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.app.core.config import settings
from backend.app.core.database import engine, Base
from backend.app.services.data_loader import initialize_database

# Routers
from backend.app.api.auth import router as auth_router
from backend.app.api.dashboard import router as dashboard_router
from backend.app.api.districts import router as districts_router
from backend.app.api.statistics import router as statistics_router
from backend.app.api.eda import router as eda_router
from backend.app.api.etl import router as etl_router
from backend.app.api.datasets import router as datasets_router
from backend.app.api.ml import router as ml_router
from backend.app.api.clustering import router as clustering_router
from backend.app.api.anomalies import router as anomalies_router
from backend.app.api.scholarships import router as scholarships_router
from backend.app.api.eligibility import router as eligibility_router
from backend.app.api.funding import router as funding_router
from backend.app.api.reports import router as reports_router
from backend.app.api.audit import router as audit_router
from backend.app.api.users import router as users_router
from backend.app.api.modern_analytics import router as modern_router
from backend.app.api.admin_system import router as admin_system_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Advanced Data Science, Machine Learning, and Policy Intelligence System for Indian Government Scholarship Monitoring.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup event
@app.on_event("startup")
def on_startup():
    print("Checking database readiness...")
    # Initialize schema and seed data if needed
    initialize_database()

# Health check
@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "HEALTHY",
        "system": "SCHOLARINSIGHT",
        "context": "Indian Government Scholarship Analytics Platform",
        "db": "Connected (SQLite/PostgreSQL compatible)",
        "datasets_loaded": True
    }

# Include all API Routers under /api
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(dashboard_router, prefix=settings.API_V1_STR)
app.include_router(districts_router, prefix=settings.API_V1_STR)
app.include_router(statistics_router, prefix=settings.API_V1_STR)
app.include_router(eda_router, prefix=settings.API_V1_STR)
app.include_router(etl_router, prefix=settings.API_V1_STR)
app.include_router(datasets_router, prefix=settings.API_V1_STR)
app.include_router(ml_router, prefix=settings.API_V1_STR)
app.include_router(clustering_router, prefix=settings.API_V1_STR)
app.include_router(anomalies_router, prefix=settings.API_V1_STR)
app.include_router(scholarships_router, prefix=settings.API_V1_STR)
app.include_router(eligibility_router, prefix=settings.API_V1_STR)
app.include_router(funding_router, prefix=settings.API_V1_STR)
app.include_router(reports_router, prefix=settings.API_V1_STR)
app.include_router(audit_router, prefix=settings.API_V1_STR)
app.include_router(users_router, prefix=settings.API_V1_STR)
app.include_router(modern_router, prefix=settings.API_V1_STR)
app.include_router(admin_system_router, prefix=settings.API_V1_STR)

# Serve Frontend production build with SPA fallback routing
frontend_dist = os.path.join(settings.BASE_DIR, "frontend", "dist")
frontend_assets = os.path.join(frontend_dist, "assets")
if os.path.exists(frontend_assets):
    app.mount("/assets", StaticFiles(directory=frontend_assets), name="frontend-assets")

if os.path.exists(frontend_dist):
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        candidate = os.path.join(frontend_dist, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(frontend_dist, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
