"""
Database Models - Notifications
Notification management for document events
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


class NotificationType(str, enum.Enum):
    """Notification types."""
    EXPIRY_REMINDER = "expiry_reminder"
    CRITICAL_ALERT = "critical_alert"
    EXPIRED = "expired"
    DATE_EVENT = "date_event"
    ASSIGNMENT = "assignment"
    STATUS_CHANGE = "status_change"
    SYSTEM = "system"


class NotificationChannel(str, enum.Enum):
    """Notification delivery channels."""
    IN_APP = "in_app"
    EMAIL = "email"
    BOTH = "both"


class Notification(Base):
    """
    Notification model.
    Tracks all notifications sent to users.
    """
    __tablename__ = "notifications_log"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Target
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    date_event_id = Column(Integer, ForeignKey("document_date_events.id"), nullable=True)
    
    # Notification content
    notification_type = Column(SQLEnum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    title_ar = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)
    message_ar = Column(Text, nullable=True)
    
    # Metadata
    metadata = Column(JSONB, nullable=True)  # Additional context data
    
    # Delivery
    channel = Column(SQLEnum(NotificationChannel), default=NotificationChannel.BOTH)
    
    # Status
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)
    
    # Email tracking
    email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime, nullable=True)
    email_error = Column(Text, nullable=True)
    
    # Priority (for escalation)
    priority = Column(Integer, default=0)  # 0=normal, 1=high, 2=critical
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    document = relationship("Document", back_populates="notifications")
    
    def __repr__(self):
        return f"<Notification {self.id}: {self.title}>"


class NotificationSchedule(Base):
    """
    Notification Schedule model.
    Tracks scheduled notifications to prevent duplicates.
    """
    __tablename__ = "notification_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    date_event_id = Column(Integer, ForeignKey("document_date_events.id"), nullable=False)
    
    # Schedule
    days_before = Column(Integer, nullable=False)  # e.g., 90, 60, 30, etc.
    scheduled_date = Column(DateTime, nullable=False)
    
    # Status
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<NotificationSchedule {self.days_before} days for doc {self.document_id}>"
