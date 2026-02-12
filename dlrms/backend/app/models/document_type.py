"""
Database Models - Document Type and Field Definitions
Implements dynamic schema for flexible document types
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


class FieldType(str, enum.Enum):
    """Supported field types for dynamic fields."""
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    DROPDOWN = "dropdown"
    MULTI_SELECT = "multi_select"
    EMAIL = "email"
    PHONE = "phone"
    URL = "url"
    TEXTAREA = "textarea"


class DocumentType(Base):
    """
    Document Type model.
    Allows admin to create unlimited document types.
    """
    __tablename__ = "document_types"
    
    id = Column(Integer, primary_key=True, index=True)
    name_en = Column(String(255), nullable=False)
    name_ar = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    description_ar = Column(Text, nullable=True)
    code = Column(String(50), unique=True, nullable=False)  # e.g., "CR", "TL", "LEASE"
    icon = Column(String(50), nullable=True)  # Icon name for UI
    color = Column(String(20), nullable=True)  # Hex color for UI
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    field_definitions = relationship(
        "FieldDefinition", 
        back_populates="document_type",
        cascade="all, delete-orphan",
        order_by="FieldDefinition.display_order"
    )
    date_event_templates = relationship(
        "DateEventTemplate",
        back_populates="document_type",
        cascade="all, delete-orphan"
    )
    documents = relationship("Document", back_populates="document_type")
    
    def __repr__(self):
        return f"<DocumentType {self.code}: {self.name_en}>"


class FieldDefinition(Base):
    """
    Field Definition model.
    Defines custom fields for each document type.
    """
    __tablename__ = "document_fields_definitions"
    
    id = Column(Integer, primary_key=True, index=True)
    document_type_id = Column(Integer, ForeignKey("document_types.id"), nullable=False)
    
    # Field identification
    field_key = Column(String(100), nullable=False)  # Unique per document type
    
    # Labels
    label_en = Column(String(255), nullable=False)
    label_ar = Column(String(255), nullable=False)
    placeholder = Column(String(255), nullable=True)
    help_text = Column(Text, nullable=True)
    
    # Field type and configuration
    field_type = Column(SQLEnum(FieldType), nullable=False)
    is_required = Column(Boolean, default=False)
    is_searchable = Column(Boolean, default=True)
    is_unique = Column(Boolean, default=False)
    
    # For dropdown/multi_select
    dropdown_options = Column(JSONB, nullable=True)  # [{"value": "opt1", "label_en": "...", "label_ar": "..."}]
    
    # Validation rules
    validation_rules = Column(JSONB, nullable=True)  # {"min": 0, "max": 100, "pattern": "regex"}
    
    # Display
    display_order = Column(Integer, default=0)
    display_width = Column(String(20), default="full")  # full, half, third
    is_visible = Column(Boolean, default=True)
    
    # Global field flag (appears in all document types)
    is_global = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document_type = relationship("DocumentType", back_populates="field_definitions")
    field_values = relationship("FieldValue", back_populates="field_definition", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<FieldDefinition {self.field_key}>"


class DateEventTemplate(Base):
    """
    Date Event Template model.
    Defines which date events are available for each document type.
    """
    __tablename__ = "date_event_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    document_type_id = Column(Integer, ForeignKey("document_types.id"), nullable=False)
    
    # Event identification
    event_key = Column(String(100), nullable=False)  # e.g., "issue_date", "expiry_date"
    
    # Labels
    label_en = Column(String(255), nullable=False)
    label_ar = Column(String(255), nullable=False)
    
    # Configuration
    is_required = Column(Boolean, default=False)
    is_primary_expiry = Column(Boolean, default=False)  # Main expiry for status calculation
    
    # Default notification rules
    default_notify_rules = Column(JSONB, default=[90, 60, 30, 14, 7, 0, -3, -7])
    
    # Display
    display_order = Column(Integer, default=0)
    
    # Relationships
    document_type = relationship("DocumentType", back_populates="date_event_templates")
    
    def __repr__(self):
        return f"<DateEventTemplate {self.event_key}>"
