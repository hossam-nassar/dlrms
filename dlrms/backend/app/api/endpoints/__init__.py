"""
API Endpoints Module
Export all endpoint routers
"""
from app.api.endpoints import (
    auth,
    users,
    document_types,
    documents,
    attachments,
    notifications,
    audit,
    dashboard,
    search
)

__all__ = [
    "auth",
    "users",
    "document_types",
    "documents",
    "attachments",
    "notifications",
    "audit",
    "dashboard",
    "search"
]
