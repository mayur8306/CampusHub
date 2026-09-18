from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import sys

# Ensure backend directory is in sys.path for root startup (e.g. uvicorn backend.main:app)
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import client, db
from routes.auth import router as auth_router
from routes.committees import router as committees_router
from routes.admins import router as admins_router
from routes.events import router as events_router
from routes.registrations import router as registrations_router
from routes.attendance import router as attendance_router
from routes.certificates import router as certificates_router
from routes.announcements import router as announcements_router
from routes.gallery import router as gallery_router
from routes.feedback import router as feedback_router
from routes.analytics import router as analytics_router

from contextlib import asynccontextmanager
import logging

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create MongoDB indexes on startup
    try:
        # registrations
        db.registrations.create_index([("event_id", 1), ("student_id", 1)], unique=True)
        
        # feedback
        db.feedback.create_index([("event_id", 1), ("student_id", 1)], unique=True)
        db.feedback.create_index("event_id")
        db.feedback.create_index("student_id")
        db.feedback.create_index("created_at")
        
        # announcements
        db.announcements.create_index("status")
        db.announcements.create_index("committee_id")
        db.announcements.create_index("created_at")
        
        # gallery
        db.gallery.create_index("event_id")
        db.gallery.create_index("committee_id")
        db.gallery.create_index("status")
        
        # certificates
        db.certificates.create_index("certificate_number", unique=True)
        db.certificates.create_index([("event_id", 1), ("student_id", 1)], unique=True)
        
        logger.info("MongoDB indexes created successfully.")
    except Exception as e:
        logger.error(f"Failed to create MongoDB indexes on startup: {e}")
        
    yield
    # No shutdown logic needed yet

app = FastAPI(
    title="CampusHub API",
    description="College Committee & Event Management Platform",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS origins: combine local development defaults with CORS_ORIGINS from environment
LOCAL_ORIGINS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

env_cors = os.getenv("CORS_ORIGINS", "").strip()
if env_cors and env_cors != "*":
    configured_origins = [o.strip() for o in env_cors.split(",") if o.strip()]
    allowed_origins = list(dict.fromkeys(LOCAL_ORIGINS + configured_origins))
else:
    allowed_origins = LOCAL_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
try:
    os.makedirs(os.path.join(STATIC_DIR, "certs"), exist_ok=True)
    os.makedirs(os.path.join(STATIC_DIR, "posters"), exist_ok=True)
    os.makedirs(os.path.join(STATIC_DIR, "gallery"), exist_ok=True)
except OSError:
    pass
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(auth_router)
app.include_router(committees_router)
app.include_router(admins_router)
app.include_router(events_router)
app.include_router(registrations_router)
app.include_router(attendance_router)
app.include_router(certificates_router)
app.include_router(announcements_router)
app.include_router(gallery_router)
app.include_router(feedback_router)
app.include_router(analytics_router)

@app.get("/")
def root():
    return {
        "message": "Welcome to CampusHub API",
        "status": "running"
    }


@app.get("/test-db")
def test_db():
    client.admin.command("ping")

    return {
        "message": "MongoDB connected successfully!",
        "database": db.name
    }