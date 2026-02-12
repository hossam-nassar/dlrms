"""
Database Models - Audit Log and Saved Views
Audit trail and user preferences
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, 
    ForeignKey, Text, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class AuditAction(str, enum.Enum):
    """Audit action types."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    VIEW = "view"
    EXPORT = "export"
    LOGIN = "login"
    LOGOUT = "logout"
    RENEW = "renew"
    ARCHIVE = "archive"
    UPLOAD = "upload"
    DOWNLOAD = "download"


class AuditLog(Base):
    """
    Audit Log model.
    Tracks all system actions for compliance.
    """
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Who
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_email = Column(String(255), nullable=True)  # Stored for historical reference
    
    # What
    action = Column(SQLEnum(AuditAction), nullable=False)
    entity_type = Column(String(100), nullable=False)  # document, user, document_type, etc.
    entity_id = Column(Integer, nullable=True)
    entity_name = Column(String(255), nullable=True)  # Human-readable identifier
    
    # Details
    description = Column(Text, nullable=True)
    old_values = Column(JSONB, nullable=True)  # Previous state
    new_values = Column(JSONB, nullable=True)  # New state
    diff = Column(JSONB, nullable=True)  # Changed fields only
    
    # Context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    request_path = Column(String(500), nullable=True)
    request_method = Column(String(10), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog {self.action}: {self.entity_type} {self.entity_id}>"


class SavedView(Base):
    """
    Saved View model.
    User-saved filter configurations.
    """
    __tablename__ = "saved_views"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # View configuration
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Filters (stored as JSON)
    filters = Column(JSONB, nullable=False)
    # Example: {
    #   "document_type_ids": [1, 2],
    #   "status": ["warning", "critical"],
    #   "owner_ids": [3],
    #   "tags": ["Finance"],
    #   "expiry_range": {"from": "2024-01-01", "to": "2024-12-31"}
    # }
    
    # Display preferences
    columns = Column(JSONB, nullable=True)  # Which columns to show
    sort_by = Column(String(100), nullable=True)
    sort_order = Column(String(10), default="asc")
    
    # Status
    is_default = Column(Boolean, default=False)
    is_shared = Column(Boolean, default=False)  # Shared with team
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="saved_views")
    
    def __repr__(self):
        return f"<SavedView {self.name}>"


class WorkflowHistory(Base):
    """
    Workflow History model (optional).
    Tracks document workflow states if workflow is implemented.
    """
    __tablename__ = "workflow_history"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # State transition
    from_status = Column(String(50), nullable=True)
    to_status = Column(String(50), nullable=False)
    
    # Context
    action = Column(String(100), nullable=True)
    comment = Column(Text, nullable=True)
    performed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<WorkflowHistory {self.document_id}: {self.from_status} -> {self.to_status}>"
