"""
Pydantic Schemas - Notifications, Audit Log, and Search
"""
from datetime import datetime, date
from typing import Optional, List, Any, Dict
from pydantic import BaseModel
from enum import Enum


class NotificationTypeEnum(str, Enum):
    """Notification type enumeration."""
    EXPIRY_REMINDER = "expiry_reminder"
    CRITICAL_ALERT = "critical_alert"
    EXPIRED = "expired"
    DATE_EVENT = "date_event"
    ASSIGNMENT = "assignment"
    STATUS_CHANGE = "status_change"
    SYSTEM = "system"


class AuditActionEnum(str, Enum):
    """Audit action enumeration."""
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


# Notification schemas
class NotificationResponse(BaseModel):
    """Notification response schema."""
    id: int
    user_id: int
    document_id: Optional[int] = None
    notification_type: NotificationTypeEnum
    title: str
    title_ar: Optional[str] = None
    message: str
    message_ar: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    priority: int
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime
    
    # Document context
    document_number: Optional[str] = None
    related_entity: Optional[str] = None
    
    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """Paginated notification list."""
    items: List[NotificationResponse]
    total: int
    unread_count: int
    page: int
    size: int


class MarkNotificationReadRequest(BaseModel):
    """Mark notification as read request."""
    notification_ids: List[int]


# Audit Log schemas
class AuditLogResponse(BaseModel):
    """Audit log response schema."""
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    action: AuditActionEnum
    entity_type: str
    entity_id: Optional[int] = None
    entity_name: Optional[str] = None
    description: Optional[str] = None
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    diff: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Paginated audit log list."""
    items: List[AuditLogResponse]
    total: int
    page: int
    size: int
    pages: int


class AuditLogFilter(BaseModel):
    """Audit log filter."""
    user_id: Optional[int] = None
    action: Optional[AuditActionEnum] = None
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None


# Saved View schemas
class SavedViewBase(BaseModel):
    """Saved view base schema."""
    name: str
    description: Optional[str] = None
    filters: Dict[str, Any]
    columns: Optional[List[str]] = None
    sort_by: Optional[str] = None
    sort_order: str = "asc"
    is_default: bool = False
    is_shared: bool = False


class SavedViewCreate(SavedViewBase):
    """Saved view creation schema."""
    pass


class SavedViewUpdate(BaseModel):
    """Saved view update schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    columns: Optional[List[str]] = None
    sort_by: Optional[str] = None
    sort_order: Optional[str] = None
    is_default: Optional[bool] = None
    is_shared: Optional[bool] = None


class SavedViewResponse(SavedViewBase):
    """Saved view response schema."""
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Search schemas
class SearchFilters(BaseModel):
    """Search filters schema."""
    query: Optional[str] = None
    document_type_ids: Optional[List[int]] = None
    status: Optional[List[str]] = None
    owner_ids: Optional[List[int]] = None
    tags: Optional[List[str]] = None
    expiry_from: Optional[date] = None
    expiry_to: Optional[date] = None
    expiring_in_days: Optional[int] = None
    is_archived: bool = False
    confidentiality: Optional[List[str]] = None
    issuing_authority: Optional[str] = None


class SearchRequest(BaseModel):
    """Search request schema."""
    filters: SearchFilters
    page: int = 1
    size: int = 20
    sort_by: str = "created_at"
    sort_order: str = "desc"


# Dashboard schemas
class DashboardStats(BaseModel):
    """Dashboard statistics."""
    total_documents: int
    expired_count: int
    critical_count: int
    warning_count: int
    upcoming_count: int
    active_count: int
    expiring_in_7_days: int
    expiring_in_30_days: int
    expiring_in_60_days: int


class DocumentTypeStats(BaseModel):
    """Statistics per document type."""
    document_type_id: int
    document_type_code: str
    document_type_name_en: str
    document_type_name_ar: str
    total: int
    expired: int
    critical: int
    warning: int
    upcoming: int
    active: int


class OwnerStats(BaseModel):
    """Statistics per owner."""
    owner_id: int
    owner_name: str
    total: int
    expired: int
    critical: int
    warning: int


class UpcomingEvent(BaseModel):
    """Upcoming event for timeline."""
    document_id: int
    document_number: Optional[str] = None
    related_entity: Optional[str] = None
    document_type_name_en: str
    event_key: str
    event_label_en: str
    event_date: date
    days_until: int
    status: str


class DashboardResponse(BaseModel):
    """Complete dashboard response."""
    stats: DashboardStats
    by_type: List[DocumentTypeStats]
    by_owner: List[OwnerStats]
    upcoming_events: List[UpcomingEvent]
    recent_expired: List[Dict[str, Any]]


# Export schemas
class ExportRequest(BaseModel):
    """Export request schema."""
    filters: SearchFilters
    columns: Optional[List[str]] = None
    format: str = "csv"  # csv, xlsx, pdf
