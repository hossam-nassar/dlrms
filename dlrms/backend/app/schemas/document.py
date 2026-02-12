"""
Pydantic Schemas - Documents, Field Values, and Date Events
"""
from datetime import datetime, date
from typing import Optional, List, Any, Dict, Union
from pydantic import BaseModel, Field
from enum import Enum


class DocumentStatusEnum(str, Enum):
    """Document status enumeration."""
    ACTIVE = "active"
    UPCOMING = "upcoming"
    WARNING = "warning"
    CRITICAL = "critical"
    EXPIRED = "expired"
    NO_EXPIRY = "no_expiry"
    ARCHIVED = "archived"


class ConfidentialityEnum(str, Enum):
    """Confidentiality enumeration."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"


class DocumentSourceEnum(str, Enum):
    """Document source enumeration."""
    ORIGINAL = "original"
    SCAN = "scan"
    EMAIL = "email"
    PORTAL = "portal"
    OTHER = "other"


# Field Value schemas
class FieldValueInput(BaseModel):
    """Field value input schema."""
    field_definition_id: int
    value: Any  # Will be stored in appropriate column based on field type


class FieldValueResponse(BaseModel):
    """Field value response schema."""
    id: int
    field_definition_id: int
    field_key: Optional[str] = None
    label_en: Optional[str] = None
    label_ar: Optional[str] = None
    field_type: Optional[str] = None
    value: Any
    
    class Config:
        from_attributes = True


# Date Event schemas
class DateEventInput(BaseModel):
    """Date event input schema."""
    event_key: str
    label_en: str
    label_ar: str
    event_date: date
    is_primary_expiry: bool = False
    notify_rules: List[int] = [90, 60, 30, 14, 7, 0, -3, -7]
    notifications_enabled: bool = True


class DateEventUpdate(BaseModel):
    """Date event update schema."""
    event_date: Optional[date] = None
    label_en: Optional[str] = None
    label_ar: Optional[str] = None
    is_primary_expiry: Optional[bool] = None
    notify_rules: Optional[List[int]] = None
    notifications_enabled: Optional[bool] = None


class DateEventResponse(BaseModel):
    """Date event response schema."""
    id: int
    document_id: int
    event_key: str
    label_en: str
    label_ar: str
    event_date: date
    is_primary_expiry: bool
    notify_rules: List[int]
    notifications_enabled: bool
    days_until: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Attachment schemas
class AttachmentResponse(BaseModel):
    """Attachment response schema."""
    id: int
    document_id: int
    filename: str
    original_filename: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    description: Optional[str] = None
    is_primary: bool
    created_at: datetime
    download_url: Optional[str] = None
    
    class Config:
        from_attributes = True


# Document schemas
class DocumentBase(BaseModel):
    """Document base schema."""
    document_type_id: int
    document_number: Optional[str] = None
    related_entity: Optional[str] = None
    related_entity_ar: Optional[str] = None
    issuing_authority: Optional[str] = None
    issuing_authority_ar: Optional[str] = None
    owner_id: Optional[int] = None
    tags: List[str] = []
    confidentiality: ConfidentialityEnum = ConfidentialityEnum.INTERNAL
    source: DocumentSourceEnum = DocumentSourceEnum.ORIGINAL
    reference_link: Optional[str] = None
    qr_value: Optional[str] = None
    notes: Optional[str] = None
    notes_ar: Optional[str] = None


class DocumentCreate(DocumentBase):
    """Document creation schema."""
    field_values: List[FieldValueInput] = []
    date_events: List[DateEventInput] = []


class DocumentUpdate(BaseModel):
    """Document update schema."""
    document_number: Optional[str] = None
    related_entity: Optional[str] = None
    related_entity_ar: Optional[str] = None
    issuing_authority: Optional[str] = None
    issuing_authority_ar: Optional[str] = None
    owner_id: Optional[int] = None
    tags: Optional[List[str]] = None
    confidentiality: Optional[ConfidentialityEnum] = None
    source: Optional[DocumentSourceEnum] = None
    reference_link: Optional[str] = None
    qr_value: Optional[str] = None
    notes: Optional[str] = None
    notes_ar: Optional[str] = None
    field_values: Optional[List[FieldValueInput]] = None
    date_events: Optional[List[DateEventInput]] = None


class DocumentResponse(DocumentBase):
    """Document response schema."""
    id: int
    status: DocumentStatusEnum
    primary_expiry_date: Optional[date] = None
    days_until_expiry: Optional[int] = None
    is_archived: bool
    renewal_count: int
    previous_version_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None
    
    # Nested data
    document_type_code: Optional[str] = None
    document_type_name_en: Optional[str] = None
    document_type_name_ar: Optional[str] = None
    owner_name: Optional[str] = None
    field_values: List[FieldValueResponse] = []
    date_events: List[DateEventResponse] = []
    attachments: List[AttachmentResponse] = []
    
    class Config:
        from_attributes = True


class DocumentListItem(BaseModel):
    """Document list item (lightweight)."""
    id: int
    document_type_id: int
    document_type_code: Optional[str] = None
    document_type_name_en: Optional[str] = None
    document_type_name_ar: Optional[str] = None
    document_number: Optional[str] = None
    related_entity: Optional[str] = None
    related_entity_ar: Optional[str] = None
    status: DocumentStatusEnum
    primary_expiry_date: Optional[date] = None
    days_until_expiry: Optional[int] = None
    owner_id: Optional[int] = None
    owner_name: Optional[str] = None
    tags: List[str] = []
    is_archived: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Paginated document list response."""
    items: List[DocumentListItem]
    total: int
    page: int
    size: int
    pages: int


# Renewal schema
class DocumentRenewRequest(BaseModel):
    """Document renewal request."""
    new_issue_date: date
    new_expiry_date: date
    new_document_number: Optional[str] = None
    notes: Optional[str] = None


class DocumentRenewResponse(BaseModel):
    """Document renewal response."""
    archived_document_id: int
    new_document: DocumentResponse
