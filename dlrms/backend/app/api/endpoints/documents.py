"""
Document Management API Endpoints
Full CRUD, search, renewal, and archive operations
"""
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import Permission
from app.api.deps import (
    get_current_active_user,
    require_permission,
    get_client_ip
)
from app.models.user import User
from app.models.document import Document, DocumentStatus
from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentListItem,
    DocumentRenewRequest,
    DocumentRenewResponse
)
from app.schemas.common import SearchFilters
from app.services.document_service import DocumentService
from app.services.audit_service import AuditService

router = APIRouter()


@router.get("", response_model=dict)
async def search_documents(
    # Search query
    query: Optional[str] = Query(None, description="Search in document number, entity, notes"),
    # Filters
    document_type_ids: Optional[List[int]] = Query(None, description="Filter by document types"),
    status: Optional[List[str]] = Query(None, description="Filter by status"),
    owner_ids: Optional[List[int]] = Query(None, description="Filter by owners"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags (any match)"),
    expiry_from: Optional[date] = Query(None, description="Primary expiry from date"),
    expiry_to: Optional[date] = Query(None, description="Primary expiry to date"),
    expiring_in_days: Optional[int] = Query(None, description="Expiring within N days"),
    confidentiality: Optional[str] = Query(None, description="Confidentiality level"),
    issuing_authority: Optional[str] = Query(None, description="Issuing authority"),
    is_archived: bool = Query(False, description="Include archived documents"),
    # Pagination
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    # Sorting
    sort_by: str = Query("primary_expiry_date", description="Sort field"),
    sort_desc: bool = Query(False, description="Sort descending"),
    # Dependencies
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Search and filter documents with pagination.
    Returns list of documents matching filters.
    """
    # Convert status strings to enum
    status_enums = None
    if status:
        try:
            status_enums = [DocumentStatus(s) for s in status]
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status value: {e}"
            )
    
    filters = SearchFilters(
        query=query,
        document_type_ids=document_type_ids,
        status=status_enums,
        owner_ids=owner_ids,
        tags=tags,
        expiry_from=expiry_from,
        expiry_to=expiry_to,
        expiring_in_days=expiring_in_days,
        confidentiality=confidentiality,
        issuing_authority=issuing_authority,
        is_archived=is_archived
    )
    
    service = DocumentService(db)
    documents, total = service.search_documents(
        filters=filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_desc=sort_desc
    )
    
    return {
        "items": [DocumentListItem.model_validate(doc) for doc in documents],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_document(
    document_in: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_CREATE)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Create a new document with field values and date events.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    try:
        document = service.create_document(
            document_in=document_in,
            created_by=current_user
        )
        
        # Log audit
        audit_service.log_action(
            user_id=current_user.id,
            action="create",
            entity_type="document",
            entity_id=document.id,
            entity_name=document.document_number,
            new_values=document_in.model_dump(mode="json"),
            ip_address=client_ip
        )
        
        db.commit()
        return DocumentResponse.model_validate(document)
        
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/expiring", response_model=List[DocumentListItem])
async def get_expiring_documents(
    days: int = Query(30, ge=1, le=365, description="Days until expiry"),
    document_type_id: Optional[int] = Query(None, description="Filter by document type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get documents expiring within specified days.
    Useful for reports and dashboard widgets.
    """
    service = DocumentService(db)
    documents = service.get_expiring_documents(days=days, document_type_id=document_type_id)
    return [DocumentListItem.model_validate(doc) for doc in documents]


@router.get("/statistics/by-status", response_model=dict)
async def get_documents_by_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get document counts grouped by status.
    """
    from sqlalchemy import func
    
    result = db.query(
        Document.status,
        func.count(Document.id)
    ).filter(
        Document.is_archived == False
    ).group_by(
        Document.status
    ).all()
    
    counts = {status.value: 0 for status in DocumentStatus}
    for status_val, count in result:
        if status_val:
            counts[status_val] = count
    
    return counts


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Get a single document with all relationships.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Log view action
    audit_service.log_action(
        user_id=current_user.id,
        action="view",
        entity_type="document",
        entity_id=document.id,
        entity_name=document.document_number,
        ip_address=client_ip
    )
    db.commit()
    
    return DocumentResponse.model_validate(document)


@router.put("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: int,
    document_in: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_EDIT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Update a document's fields, field values, and date events.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    # Get existing document for audit
    existing = service.get_document(document_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    old_values = {
        "document_number": existing.document_number,
        "related_entity": existing.related_entity,
        "status": existing.status,
        "primary_expiry_date": str(existing.primary_expiry_date) if existing.primary_expiry_date else None
    }
    
    try:
        document = service.update_document(
            document_id=document_id,
            document_in=document_in
        )
        
        # Log audit with diff
        audit_service.log_action(
            user_id=current_user.id,
            action="update",
            entity_type="document",
            entity_id=document.id,
            entity_name=document.document_number,
            old_values=old_values,
            new_values=document_in.model_dump(mode="json", exclude_unset=True),
            ip_address=client_ip
        )
        
        db.commit()
        return DocumentResponse.model_validate(document)
        
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_DELETE)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Delete a document (hard delete).
    Consider using archive instead for audit trail.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    doc_number = document.document_number
    doc_id = document.id
    
    success = service.delete_document(document_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document"
        )
    
    # Log audit
    audit_service.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="document",
        entity_id=doc_id,
        entity_name=doc_number,
        ip_address=client_ip
    )
    db.commit()


@router.post("/{document_id}/renew", response_model=DocumentRenewResponse)
async def renew_document(
    document_id: int,
    renew_data: DocumentRenewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_CREATE)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Renew a document - archives the current version and creates a new one.
    Links the new document to the previous version for history tracking.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    try:
        new_document = service.renew_document(
            document_id=document_id,
            new_dates=renew_data.new_dates,
            new_document_number=renew_data.new_document_number,
            renewed_by=current_user
        )
        
        # Log renewal
        audit_service.log_action(
            user_id=current_user.id,
            action="renew",
            entity_type="document",
            entity_id=document_id,
            entity_name=document.document_number,
            old_values={"previous_version_id": document_id},
            new_values={
                "new_document_id": new_document.id,
                "new_document_number": new_document.document_number,
                "renewal_count": new_document.renewal_count
            },
            ip_address=client_ip
        )
        
        db.commit()
        
        return DocumentRenewResponse(
            previous_document_id=document_id,
            new_document=DocumentResponse.model_validate(new_document),
            renewal_count=new_document.renewal_count,
            message="Document renewed successfully"
        )
        
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{document_id}/archive", response_model=DocumentResponse)
async def archive_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_DELETE)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Archive a document (soft delete).
    Archived documents are excluded from normal searches but retained for audit.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    document.is_archived = True
    
    audit_service.log_action(
        user_id=current_user.id,
        action="archive",
        entity_type="document",
        entity_id=document.id,
        entity_name=document.document_number,
        old_values={"is_archived": False},
        new_values={"is_archived": True},
        ip_address=client_ip
    )
    
    db.commit()
    db.refresh(document)
    
    return DocumentResponse.model_validate(document)


@router.post("/{document_id}/unarchive", response_model=DocumentResponse)
async def unarchive_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_EDIT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Restore an archived document.
    """
    service = DocumentService(db)
    audit_service = AuditService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    document.is_archived = False
    
    audit_service.log_action(
        user_id=current_user.id,
        action="unarchive",
        entity_type="document",
        entity_id=document.id,
        entity_name=document.document_number,
        old_values={"is_archived": True},
        new_values={"is_archived": False},
        ip_address=client_ip
    )
    
    db.commit()
    db.refresh(document)
    
    return DocumentResponse.model_validate(document)


@router.get("/{document_id}/history", response_model=List[DocumentListItem])
async def get_document_history(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get renewal history of a document.
    Returns all previous versions linked via previous_version_id.
    """
    service = DocumentService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    history = []
    current = document
    
    # Traverse backwards through previous versions
    while current.previous_version_id:
        prev = service.get_document(current.previous_version_id)
        if prev:
            history.append(prev)
            current = prev
        else:
            break
    
    # Also find any documents that have this as previous_version
    newer_versions = db.query(Document).filter(
        Document.previous_version_id == document_id
    ).all()
    
    all_versions = newer_versions + [document] + history
    all_versions.sort(key=lambda d: d.created_at, reverse=True)
    
    return [DocumentListItem.model_validate(doc) for doc in all_versions]


@router.get("/{document_id}/related", response_model=List[DocumentListItem])
async def get_related_documents(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get documents related to the same entity.
    Matches on related_entity field.
    """
    service = DocumentService(db)
    
    document = service.get_document(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    if not document.related_entity:
        return []
    
    related = db.query(Document).filter(
        Document.related_entity == document.related_entity,
        Document.id != document_id,
        Document.is_archived == False
    ).order_by(Document.primary_expiry_date).all()
    
    return [DocumentListItem.model_validate(doc) for doc in related]
