"""
Pydantic Schemas - Document Types and Field Definitions
"""
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field
from enum import Enum


class FieldTypeEnum(str, Enum):
    """Field type enumeration."""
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


# Dropdown option schema
class DropdownOption(BaseModel):
    """Dropdown option schema."""
    value: str
    label_en: str
    label_ar: str


# Field Definition schemas
class FieldDefinitionBase(BaseModel):
    """Field definition base schema."""
    field_key: str = Field(..., max_length=100)
    label_en: str = Field(..., max_length=255)
    label_ar: str = Field(..., max_length=255)
    field_type: FieldTypeEnum
    placeholder: Optional[str] = None
    help_text: Optional[str] = None
    is_required: bool = False
    is_searchable: bool = True
    is_unique: bool = False
    dropdown_options: Optional[List[DropdownOption]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    display_order: int = 0
    display_width: str = "full"
    is_visible: bool = True
    is_global: bool = False


class FieldDefinitionCreate(FieldDefinitionBase):
    """Field definition creation schema."""
    pass


class FieldDefinitionUpdate(BaseModel):
    """Field definition update schema."""
    label_en: Optional[str] = None
    label_ar: Optional[str] = None
    placeholder: Optional[str] = None
    help_text: Optional[str] = None
    is_required: Optional[bool] = None
    is_searchable: Optional[bool] = None
    is_unique: Optional[bool] = None
    dropdown_options: Optional[List[DropdownOption]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    display_order: Optional[int] = None
    display_width: Optional[str] = None
    is_visible: Optional[bool] = None


class FieldDefinitionResponse(FieldDefinitionBase):
    """Field definition response schema."""
    id: int
    document_type_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Date Event Template schemas
class DateEventTemplateBase(BaseModel):
    """Date event template base schema."""
    event_key: str = Field(..., max_length=100)
    label_en: str = Field(..., max_length=255)
    label_ar: str = Field(..., max_length=255)
    is_required: bool = False
    is_primary_expiry: bool = False
    default_notify_rules: List[int] = [90, 60, 30, 14, 7, 0, -3, -7]
    display_order: int = 0


class DateEventTemplateCreate(DateEventTemplateBase):
    """Date event template creation schema."""
    pass


class DateEventTemplateUpdate(BaseModel):
    """Date event template update schema."""
    label_en: Optional[str] = None
    label_ar: Optional[str] = None
    is_required: Optional[bool] = None
    is_primary_expiry: Optional[bool] = None
    default_notify_rules: Optional[List[int]] = None
    display_order: Optional[int] = None


class DateEventTemplateResponse(DateEventTemplateBase):
    """Date event template response schema."""
    id: int
    document_type_id: int
    
    class Config:
        from_attributes = True


# Document Type schemas
class DocumentTypeBase(BaseModel):
    """Document type base schema."""
    name_en: str = Field(..., max_length=255)
    name_ar: str = Field(..., max_length=255)
    code: str = Field(..., max_length=50)
    description: Optional[str] = None
    description_ar: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None


class DocumentTypeCreate(DocumentTypeBase):
    """Document type creation schema with nested definitions."""
    field_definitions: Optional[List[FieldDefinitionCreate]] = []
    date_event_templates: Optional[List[DateEventTemplateCreate]] = []


class DocumentTypeUpdate(BaseModel):
    """Document type update schema."""
    name_en: Optional[str] = None
    name_ar: Optional[str] = None
    description: Optional[str] = None
    description_ar: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None


class DocumentTypeResponse(DocumentTypeBase):
    """Document type response schema."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    field_definitions: List[FieldDefinitionResponse] = []
    date_event_templates: List[DateEventTemplateResponse] = []
    
    class Config:
        from_attributes = True


class DocumentTypeListResponse(BaseModel):
    """Document type list response."""
    items: List[DocumentTypeResponse]
    total: int


class DocumentTypeSummary(BaseModel):
    """Document type summary for dropdowns."""
    id: int
    code: str
    name_en: str
    name_ar: str
    icon: Optional[str] = None
    color: Optional[str] = None
    
    class Config:
        from_attributes = True
