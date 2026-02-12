"""
Document Types API Endpoints
Dynamic document type management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import Permission
from app.models import DocumentType, FieldDefinition, DateEventTemplate, User
from app.schemas import (
    DocumentTypeCreate, DocumentTypeUpdate, DocumentTypeResponse,
    DocumentTypeListResponse, DocumentTypeSummary,
    FieldDefinitionCreate, FieldDefinitionUpdate, FieldDefinitionResponse,
    DateEventTemplateCreate, DateEventTemplateUpdate, DateEventTemplateResponse
)
from app.api.deps import get_current_user, require_permission, get_client_ip
from app.services import AuditService


router = APIRouter()


@router.get("", response_model=DocumentTypeListResponse)
async def list_document_types(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all document types."""
    query = db.query(DocumentType)
    
    if not include_inactive:
        query = query.filter(DocumentType.is_active == True)
    
    document_types = query.order_by(DocumentType.name_en).all()
    
    return DocumentTypeListResponse(
        items=document_types,
        total=len(document_types)
    )


@router.get("/summary", response_model=List[DocumentTypeSummary])
async def list_document_types_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List document types (summary for dropdowns)."""
    types = db.query(DocumentType).filter(
        DocumentType.is_active == True
    ).order_by(DocumentType.name_en).all()
    
    return types


@router.post("", response_model=DocumentTypeResponse, status_code=status.HTTP_201_CREATED)
async def create_document_type(
    data: DocumentTypeCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Create a new document type with field definitions and date event templates."""
    # Check if code exists
    existing = db.query(DocumentType).filter(DocumentType.code == data.code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Document type with code '{data.code}' already exists"
        )
    
    # Create document type
    doc_type = DocumentType(
        name_en=data.name_en,
        name_ar=data.name_ar,
        code=data.code,
        description=data.description,
        description_ar=data.description_ar,
        icon=data.icon,
        color=data.color,
        created_by=current_user.id
    )
    db.add(doc_type)
    db.flush()
    
    # Add field definitions
    for i, field_data in enumerate(data.field_definitions or []):
        field = FieldDefinition(
            document_type_id=doc_type.id,
            field_key=field_data.field_key,
            label_en=field_data.label_en,
            label_ar=field_data.label_ar,
            field_type=field_data.field_type,
            placeholder=field_data.placeholder,
            help_text=field_data.help_text,
            is_required=field_data.is_required,
            is_searchable=field_data.is_searchable,
            is_unique=field_data.is_unique,
            dropdown_options=[opt.model_dump() for opt in field_data.dropdown_options] if field_data.dropdown_options else None,
            validation_rules=field_data.validation_rules,
            display_order=field_data.display_order or i,
            display_width=field_data.display_width,
            is_visible=field_data.is_visible,
            is_global=field_data.is_global
        )
        db.add(field)
    
    # Add date event templates
    for i, event_data in enumerate(data.date_event_templates or []):
        event = DateEventTemplate(
            document_type_id=doc_type.id,
            event_key=event_data.event_key,
            label_en=event_data.label_en,
            label_ar=event_data.label_ar,
            is_required=event_data.is_required,
            is_primary_expiry=event_data.is_primary_expiry,
            default_notify_rules=event_data.default_notify_rules,
            display_order=event_data.display_order or i
        )
        db.add(event)
    
    db.commit()
    db.refresh(doc_type)
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="create",
        entity_type="document_type",
        entity_id=doc_type.id,
        entity_name=doc_type.code,
        new_values={"code": doc_type.code, "name_en": doc_type.name_en},
        ip_address=get_client_ip(request)
    )
    
    return doc_type


@router.get("/{type_id}", response_model=DocumentTypeResponse)
async def get_document_type(
    type_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get document type by ID."""
    doc_type = db.query(DocumentType).filter(DocumentType.id == type_id).first()
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    return doc_type


@router.put("/{type_id}", response_model=DocumentTypeResponse)
async def update_document_type(
    type_id: int,
    data: DocumentTypeUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Update document type."""
    doc_type = db.query(DocumentType).filter(DocumentType.id == type_id).first()
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    
    old_values = {"name_en": doc_type.name_en, "is_active": doc_type.is_active}
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(doc_type, key, value)
    
    db.commit()
    db.refresh(doc_type)
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="document_type",
        entity_id=doc_type.id,
        entity_name=doc_type.code,
        old_values=old_values,
        new_values=update_data,
        ip_address=get_client_ip(request)
    )
    
    return doc_type


@router.delete("/{type_id}")
async def delete_document_type(
    type_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Delete (deactivate) document type."""
    doc_type = db.query(DocumentType).filter(DocumentType.id == type_id).first()
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    
    # Soft delete
    doc_type.is_active = False
    db.commit()
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="document_type",
        entity_id=doc_type.id,
        entity_name=doc_type.code,
        ip_address=get_client_ip(request)
    )
    
    return {"message": "Document type deactivated"}


# Field Definition endpoints
@router.post("/{type_id}/fields", response_model=FieldDefinitionResponse)
async def add_field_definition(
    type_id: int,
    data: FieldDefinitionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Add a field definition to a document type."""
    doc_type = db.query(DocumentType).filter(DocumentType.id == type_id).first()
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    
    # Check if field_key exists for this type
    existing = db.query(FieldDefinition).filter(
        FieldDefinition.document_type_id == type_id,
        FieldDefinition.field_key == data.field_key
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Field key '{data.field_key}' already exists"
        )
    
    field = FieldDefinition(
        document_type_id=type_id,
        field_key=data.field_key,
        label_en=data.label_en,
        label_ar=data.label_ar,
        field_type=data.field_type,
        placeholder=data.placeholder,
        help_text=data.help_text,
        is_required=data.is_required,
        is_searchable=data.is_searchable,
        is_unique=data.is_unique,
        dropdown_options=[opt.model_dump() for opt in data.dropdown_options] if data.dropdown_options else None,
        validation_rules=data.validation_rules,
        display_order=data.display_order,
        display_width=data.display_width,
        is_visible=data.is_visible,
        is_global=data.is_global
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    
    return field


@router.put("/{type_id}/fields/{field_id}", response_model=FieldDefinitionResponse)
async def update_field_definition(
    type_id: int,
    field_id: int,
    data: FieldDefinitionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Update a field definition."""
    field = db.query(FieldDefinition).filter(
        FieldDefinition.id == field_id,
        FieldDefinition.document_type_id == type_id
    ).first()
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field definition not found"
        )
    
    update_data = data.model_dump(exclude_unset=True)
    if "dropdown_options" in update_data and update_data["dropdown_options"]:
        update_data["dropdown_options"] = [opt.model_dump() for opt in data.dropdown_options]
    
    for key, value in update_data.items():
        setattr(field, key, value)
    
    db.commit()
    db.refresh(field)
    
    return field


@router.delete("/{type_id}/fields/{field_id}")
async def delete_field_definition(
    type_id: int,
    field_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Delete a field definition."""
    field = db.query(FieldDefinition).filter(
        FieldDefinition.id == field_id,
        FieldDefinition.document_type_id == type_id
    ).first()
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field definition not found"
        )
    
    db.delete(field)
    db.commit()
    
    return {"message": "Field definition deleted"}


# Date Event Template endpoints
@router.post("/{type_id}/events", response_model=DateEventTemplateResponse)
async def add_date_event_template(
    type_id: int,
    data: DateEventTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Add a date event template to a document type."""
    doc_type = db.query(DocumentType).filter(DocumentType.id == type_id).first()
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    
    # If this is primary expiry, unset any existing primary
    if data.is_primary_expiry:
        db.query(DateEventTemplate).filter(
            DateEventTemplate.document_type_id == type_id,
            DateEventTemplate.is_primary_expiry == True
        ).update({"is_primary_expiry": False})
    
    event = DateEventTemplate(
        document_type_id=type_id,
        **data.model_dump()
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    
    return event


@router.put("/{type_id}/events/{event_id}", response_model=DateEventTemplateResponse)
async def update_date_event_template(
    type_id: int,
    event_id: int,
    data: DateEventTemplateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Update a date event template."""
    event = db.query(DateEventTemplate).filter(
        DateEventTemplate.id == event_id,
        DateEventTemplate.document_type_id == type_id
    ).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Date event template not found"
        )
    
    # Handle primary expiry change
    if data.is_primary_expiry:
        db.query(DateEventTemplate).filter(
            DateEventTemplate.document_type_id == type_id,
            DateEventTemplate.id != event_id,
            DateEventTemplate.is_primary_expiry == True
        ).update({"is_primary_expiry": False})
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(event, key, value)
    
    db.commit()
    db.refresh(event)
    
    return event


@router.delete("/{type_id}/events/{event_id}")
async def delete_date_event_template(
    type_id: int,
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOCTYPE_MANAGE))
):
    """Delete a date event template."""
    event = db.query(DateEventTemplate).filter(
        DateEventTemplate.id == event_id,
        DateEventTemplate.document_type_id == type_id
    ).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Date event template not found"
        )
    
    db.delete(event)
    db.commit()
    
    return {"message": "Date event template deleted"}
