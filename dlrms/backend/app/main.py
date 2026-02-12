"""
Document Lifecycle & Renewal Management System (DLRMS)
Main FastAPI Application
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import os

from app.api.endpoints import (
    auth, users, document_types, documents, 
    attachments, notifications, audit, dashboard, search
)
from app.core.config import settings
from app.services.notification_service import NotificationService

# Scheduler for notifications
scheduler = AsyncIOScheduler()

async def process_daily_notifications():
    """Scheduled job to process pending notifications."""
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        service = NotificationService(db)
        count = service.process_pending_notifications()
        db.commit()
        print(f"[Scheduler] Processed {count} notifications")
    except Exception as e:
        db.rollback()
        print(f"[Scheduler] Error processing notifications: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    # Schedule daily notification check at 7 AM
    scheduler.add_job(
        process_daily_notifications,
        CronTrigger(hour=7, minute=0),
        id="daily_notifications",
        replace_existing=True
    )
    scheduler.start()
    print("[DLRMS] Notification scheduler started")
    
    yield
    
    # Shutdown
    scheduler.shutdown()
    print("[DLRMS] Scheduler stopped")

app = FastAPI(
    title="DLRMS - Document Lifecycle & Renewal Management System",
    description="نظام إدارة دورة حياة الوثائق والتجديدات - Enterprise-grade document tracking and renewal management system",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# Mount static files for attachments
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(document_types.router, prefix="/api/document-types", tags=["Document Types"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(attachments.router, prefix="/api/documents", tags=["Attachments"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])
app.include_router(audit.router, prefix="/api/audit", tags=["Audit Log"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "DLRMS"}

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Document Lifecycle & Renewal Management System",
        "message_ar": "نظام إدارة دورة حياة الوثائق والتجديدات",
        "version": "1.0.0",
        "docs": "/docs"
    }
