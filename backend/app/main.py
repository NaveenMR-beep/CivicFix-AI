import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings, UPLOAD_DIR, get_allowed_origins
from app.database import engine, Base, SessionLocal
from app.seed import seed_database
from app.routers import auth, complaints, staff, admin, analytics, ai, dashboard, notifications

# Initialize tables
Base.metadata.create_all(bind=engine)

# Ensure newer columns exist on pre-existing databases (e.g. Render PostgreSQL)
with engine.begin() as conn:
    from sqlalchemy import inspect, text
    inspector = inspect(conn)
    if "complaints" in inspector.get_table_names():
        existing_cols = {col["name"] for col in inspector.get_columns("complaints")}
        if "ai_model" not in existing_cols:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_model VARCHAR(100)"))
        if "ai_suggestion_accepted" not in existing_cols:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_suggestion_accepted BOOLEAN"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure database tables and initial realistic seed data exist
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    # Shutdown

app = FastAPI(
    title="CivicFix AI — Backend API",
    description="Intelligent Public Grievance Redressal and Municipal Operations Platform",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware
origins = get_allowed_origins(settings)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static Uploads directory
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Include Routers
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(complaints.router, prefix=settings.API_PREFIX)
app.include_router(staff.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)
app.include_router(analytics.router, prefix=settings.API_PREFIX)
app.include_router(ai.router, prefix=settings.API_PREFIX)
app.include_router(ai.router)  # Allow direct access via /ai/classify-image as well
app.include_router(dashboard.router, prefix=settings.API_PREFIX)
app.include_router(notifications.router, prefix=settings.API_PREFIX)

@app.get("/")
def root():
    return {
        "app": "CivicFix AI API",
        "version": settings.VERSION,
        "docs": "/docs",
        "status": "online"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "civicfix-backend"}
