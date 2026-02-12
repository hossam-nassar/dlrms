"""
Database Models - Document, Field Values, and Date Events
Core document management models
"""
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date,
    ForeignKey, Text, Float, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
import enum

from app.core.database import Base


class DocumentStatus(str, enum.Enum):
    """Document status based on primary expiry date."""
    ACTIVE = "active"       # > 60 days
    UPCOMING = "upcoming"   # 31-60 days
    WARNING = "warning"     # 8-30 days
    CRITICAL = "critical"   # 1-7 days
    EXPIRED = "expired"     # <= 0 days
    NO_EXPIRY = "no_expiry" # No primary expiry set
    ARCHIVED = "archived"   # Archived/renewed


class Confidentiality(str, enum.Enum):
    """Document confidentiality levels."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"


class DocumentSource(str, enum.Enum):
    """Document source types."""
    ORIGINAL = "original"
    SCAN = "scan"
    EMAIL = "email"
    PORTAL = "portal"
    OTHER = "other"


class Document(Base):
    """
    Main Document model.
    Represents any tracked document with dynamic fields.
    """
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Document Type
    document_type_id = Column(Integer, ForeignKey("document_types.id"), nullable=False)
    
    # Standard identifier fields (common to all documents)
    document_number = Column(String(255), nullable=True, index=True)
    related_entity = Column(String(500), nullable=True, index=True)  # Company/Property name
    related_entity_ar = Column(String(500), nullable=True)
    issuing_authority = Column(String(255), nullable=True)
    issuing_authority_ar = Column(String(255), nullable=True)
    
    # Ownership & Assignment
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Responsible person
    
    # Classification
    tags = Column(ARRAY(String), default=[])  # ["Finance", "Legal", "HR"]
    confidentiality = Column(SQLEnum(Confidentiality), default=Confidentiality.INTERNAL)
    source = Column(SQLEnum(DocumentSource), default=DocumentSource.ORIGINAL)
    reference_link = Column(String(500), nullable=True)
    
    # QR Code (optional)
    qr_value = Column(String(500), nullable=True)
    
    # Notes
    notes = Column(Text, nullable=True)
    notes_ar = Column(Text, nullable=True)
    
    # Computed status (cached, updated by trigger/service)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.NO_EXPIRY)
    primary_expiry_date = Column(Date, nullable=True)  # Cached from date_events
    days_until_expiry = Column(Integer, nullable=True)  # Cached
    
    # Renewal cycle
    is_archived = Column(Boolean, default=False)
    previous_version_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    renewal_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    document_type = relationship("DocumentType", back_populates="documents")
    owner = relationship("User", back_populates="owned_documents", foreign_keys=[owner_id])
    created_by_user = relationship("User", back_populates="created_documents", foreign_keys=[created_by])
    field_values = relationship("FieldValue", back_populates="document", cascade="all, delete-orphan")
    date_events = relationship("DateEvent", back_populates="document", cascade="all, delete-orphan")
    attachments = relationship("Attachment", back_populates="document", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="document", cascade="all, delete-orphan")
    previous_version = relationship("Document", remote_side=[id], backref="renewed_versions")
    
    def __repr__(self):
        return f"<Document {self.id}: {self.document_number}>"
    
    def calculate_status(self) -> DocumentStatus:
        """Calculate document status based on primary expiry date."""
        if self.is_archived:
            return DocumentStatus.ARCHIVED
        
        if not self.primary_expiry_date:
            return DocumentStatus.NO_EXPIRY
        
        today = date.today()
        days_remaining = (self.primary_expiry_date - today).days
        
        if days_remaining > 60:
            return DocumentStatus.ACTIVE
        elif days_remaining > 30:
            return DocumentStatus.UPCOMING
        elif days_remaining > 7:
            return DocumentStatus.WARNING
        elif days_remaining > 0:
            return DocumentStatus.CRITICAL
        else:
            return DocumentStatus.EXPIRED


class FieldValue(Base):
    """
    Field Value model.
    Stores actual values for dynamic fields.
    """
    __tablename__ = "document_field_values"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    field_definition_id = Column(Integer, ForeignKey("document_fields_definitions.id"), nullable=False)
    
    # Typed value storage (use appropriate column based on field type)
    value_text = Column(Text, nullable=True)
    value_number = Column(Float, nullable=True)
    value_date = Column(Date, nullable=True)
    value_bool = Column(Boolean, nullable=True)
    value_json = Column(JSONB, nullable=True)  # For multi_select and complex data
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="field_values")
    field_definition = relationship("FieldDefinition", back_populates="field_values")
    
    def __repr__(self):
        return f"<FieldValue {self.field_definition_id}: {self.value_text or self.value_number}>"
    
    @property
    def value(self):
        """Get the appropriate value based on field type."""
        if self.value_json is not None:
            return self.value_json
        if self.value_bool is not None:
            return self.value_bool
        if self.value_date is not None:
            return self.value_date
        if self.value_number is not None:
            return self.value_number
        return self.value_text


class DateEvent(Base):
    """
    Date Event model.
    Stores multiple critical dates per document with notification rules.
    """
    __tablename__ = "document_date_events"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # Event type (references template or custom)
    event_key = Column(String(100), nullable=False)
    
    # Labels (customizable per instance)
    label_en = Column(String(255), nullable=False)
    label_ar = Column(String(255), nullable=False)
    
    # The actual date
    event_date = Column(Date, nullable=False)
    
    # Is this the primary expiry for status calculation?
    is_primary_expiry = Column(Boolean, default=False)
    
    # Notification rules (days before/after event)
    notify_rules = Column(JSONB, default=[90, 60, 30, 14, 7, 0, -3, -7])
    
    # Notification tracking
    last_notification_sent = Column(DateTime, nullable=True)
    notifications_enabled = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="date_events")
    
    def __repr__(self):
        return f"<DateEvent {self.event_key}: {self.event_date}>"
    
    @property
    def days_until(self) -> int:
        """Calculate days until this event."""
        return (self.event_date - date.today()).days
    
    def should_notify(self) -> bool:
        """Check if notification should be sent based on rules."""
        if not self.notifications_enabled:
            return False
        
        days = self.days_until
        return days in self.notify_rules
