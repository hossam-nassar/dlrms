"""
Search API Endpoints
Advanced search and global search across entities
"""
from typing import Optional, List
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from app.core.database import get_db
from app.core.security import Permission
from app.api.deps import get_current_active_user, require_permission
from app.models.user import User
from app.models.document import Document, DocumentStatus
from app.models.document_type import DocumentType
from app.models.audit import AuditLog
from app.schemas.document import DocumentListItem
from app.schemas.common import SearchFilters
from app.services.document_service import DocumentService

router = APIRouter()


@router.get("/global")
async def global_search(
    q: str = Query(..., min_length=2, description="Search query"),
    include_archived: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Global search across multiple entity types.
    Searches documents, document types, and users (if permitted).
    """
    results = {
        "documents": [],
        "document_types": [],
        "query": q,
        "total_results": 0
    }
    
    search_pattern = f"%{q}%"
    
    # Search documents
    doc_query = db.query(Document).filter(
        or_(
            Document.document_number.ilike(search_pattern),
            Document.related_entity.ilike(search_pattern),
            Document.related_entity_ar.ilike(search_pattern),
            Document.notes.ilike(search_pattern),
            Document.issuing_authority.ilike(search_pattern)
        )
    )
    
    if not include_archived:
        doc_query = doc_query.filter(Document.is_archived == False)
    
    documents = doc_query.limit(limit).all()
    results["documents"] = [
        {
            "id": doc.id,
            "document_number": doc.document_number,
            "related_entity": doc.related_entity,
            "document_type_id": doc.document_type_id,
            "status": doc.status,
            "primary_expiry_date": str(doc.primary_expiry_date) if doc.primary_expiry_date else None
        }
        for doc in documents
    ]
    
    # Search document types
    types = db.query(DocumentType).filter(
        DocumentType.is_active == True,
        or_(
            DocumentType.name_en.ilike(search_pattern),
            DocumentType.name_ar.ilike(search_pattern),
            DocumentType.code.ilike(search_pattern),
            DocumentType.description.ilike(search_pattern)
        )
    ).limit(10).all()
    
    results["document_types"] = [
        {
            "id": t.id,
            "name_en": t.name_en,
            "name_ar": t.name_ar,
            "code": t.code
        }
        for t in types
    ]
    
    results["total_results"] = len(results["documents"]) + len(results["document_types"])
    
    return results


@router.get("/documents")
async def search_documents(
    # Text search
    q: Optional[str] = Query(None, description="Search in document number, entity, notes"),
    # Document type filter
    document_type_ids: Optional[List[int]] = Query(None),
    # Status filter
    status: Optional[List[str]] = Query(None),
    # Owner filter
    owner_ids: Optional[List[int]] = Query(None),
    # Tags filter
    tags: Optional[List[str]] = Query(None),
    # Date filters
    expiry_from: Optional[date] = Query(None),
    expiry_to: Optional[date] = Query(None),
    expiring_in_days: Optional[int] = Query(None),
    created_from: Optional[date] = Query(None),
    created_to: Optional[date] = Query(None),
    # Other filters
    confidentiality: Optional[str] = Query(None),
    issuing_authority: Optional[str] = Query(None),
    is_archived: bool = Query(False),
    # Pagination
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    # Sorting
    sort_by: str = Query("primary_expiry_date"),
    sort_desc: bool = Query(False),
    # Dependencies
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Advanced document search with multiple filters.
    Main search endpoint for documents.
    """
    # Convert status strings to enums
    status_enums = None
    if status:
        try:
            status_enums = [DocumentStatus(s) for s in status]
        except ValueError:
            pass
    
    filters = SearchFilters(
        query=q,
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
        "total_pages": (total + page_size - 1) // page_size,
        "filters_applied": {
            "query": q,
            "document_type_ids": document_type_ids,
            "status": status,
            "owner_ids": owner_ids,
            "tags": tags,
            "expiry_from": str(expiry_from) if expiry_from else None,
            "expiry_to": str(expiry_to) if expiry_to else None,
            "expiring_in_days": expiring_in_days,
            "is_archived": is_archived
        }
    }


@router.get("/suggestions")
async def get_search_suggestions(
    q: str = Query(..., min_length=2),
    field: str = Query("all", description="Field to search: all, document_number, entity, authority"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get autocomplete suggestions for search.
    """
    suggestions = []
    search_pattern = f"{q}%"
    
    if field in ["all", "document_number"]:
        # Document numbers starting with query
        doc_numbers = db.query(Document.document_number).filter(
            Document.document_number.ilike(search_pattern),
            Document.is_archived == False
        ).distinct().limit(limit).all()
        
        for (num,) in doc_numbers:
            if num:
                suggestions.append({
                    "type": "document_number",
                    "value": num,
                    "display": f"📄 {num}"
                })
    
    if field in ["all", "entity"]:
        # Entity names starting with query
        entities = db.query(Document.related_entity).filter(
            or_(
                Document.related_entity.ilike(search_pattern),
                Document.related_entity_ar.ilike(f"%{q}%")
            ),
            Document.is_archived == False
        ).distinct().limit(limit).all()
        
        for (entity,) in entities:
            if entity:
                suggestions.append({
                    "type": "entity",
                    "value": entity,
                    "display": f"🏢 {entity}"
                })
    
    if field in ["all", "authority"]:
        # Issuing authorities
        authorities = db.query(Document.issuing_authority).filter(
            Document.issuing_authority.ilike(search_pattern),
            Document.is_archived == False
        ).distinct().limit(limit).all()
        
        for (auth,) in authorities:
            if auth:
                suggestions.append({
                    "type": "authority",
                    "value": auth,
                    "display": f"🏛️ {auth}"
                })
    
    return {
        "query": q,
        "suggestions": suggestions[:limit]
    }


@router.get("/filter-options")
async def get_filter_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get available options for search filters.
    Useful for populating filter dropdowns in UI.
    """
    # Document types
    doc_types = db.query(
        DocumentType.id,
        DocumentType.name_en,
        DocumentType.name_ar,
        DocumentType.code
    ).filter(
        DocumentType.is_active == True
    ).order_by(DocumentType.name_en).all()
    
    # Owners (users who own documents)
    owners = db.query(
        User.id,
        User.full_name,
        User.full_name_ar,
        User.username
    ).join(
        Document, Document.owner_id == User.id
    ).distinct().order_by(User.full_name).all()
    
    # Issuing authorities (distinct values)
    authorities = db.query(Document.issuing_authority).filter(
        Document.issuing_authority.isnot(None),
        Document.is_archived == False
    ).distinct().order_by(Document.issuing_authority).all()
    
    # Tags (all unique tags)
    from sqlalchemy import text
    tags_query = db.execute(
        text("SELECT DISTINCT unnest(tags) as tag FROM documents WHERE tags IS NOT NULL ORDER BY tag")
    )
    tags = [row[0] for row in tags_query]
    
    # Status options
    statuses = [
        {"value": s.value, "label_en": s.value.replace("_", " ").title()}
        for s in DocumentStatus
    ]
    
    # Confidentiality options
    confidentiality_options = [
        {"value": "public", "label_en": "Public", "label_ar": "عام"},
        {"value": "internal", "label_en": "Internal", "label_ar": "داخلي"},
        {"value": "confidential", "label_en": "Confidential", "label_ar": "سري"}
    ]
    
    return {
        "document_types": [
            {
                "id": dt.id,
                "name_en": dt.name_en,
                "name_ar": dt.name_ar,
                "code": dt.code
            }
            for dt in doc_types
        ],
        "owners": [
            {
                "id": o.id,
                "name": o.full_name,
                "name_ar": o.full_name_ar,
                "username": o.username
            }
            for o in owners
        ],
        "issuing_authorities": [a[0] for a in authorities if a[0]],
        "tags": tags,
        "statuses": statuses,
        "confidentiality": confidentiality_options
    }


@router.get("/recent")
async def get_recent_searches(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get user's recent document views.
    Based on audit log view actions.
    """
    # Get recent view actions by this user
    recent_views = db.query(AuditLog).filter(
        AuditLog.user_id == current_user.id,
        AuditLog.entity_type == 'document',
        AuditLog.action == 'view'
    ).order_by(
        AuditLog.created_at.desc()
    ).limit(limit * 2).all()  # Get more to handle duplicates
    
    # Get unique document IDs
    seen_ids = set()
    unique_docs = []
    
    for log in recent_views:
        if log.entity_id not in seen_ids:
            seen_ids.add(log.entity_id)
            unique_docs.append({
                "document_id": log.entity_id,
                "document_name": log.entity_name,
                "viewed_at": log.created_at.isoformat()
            })
            if len(unique_docs) >= limit:
                break
    
    return {
        "recent_views": unique_docs
    }


@router.get("/quick-filters")
async def get_quick_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get quick filter presets with counts.
    """
    today = date.today()
    
    # Count by status
    expired = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.EXPIRED.value
    ).scalar()
    
    critical = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.CRITICAL.value
    ).scalar()
    
    warning = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.WARNING.value
    ).scalar()
    
    upcoming = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.UPCOMING.value
    ).scalar()
    
    active = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.ACTIVE.value
    ).scalar()
    
    # My documents
    my_docs = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.owner_id == current_user.id
    ).scalar()
    
    return {
        "filters": [
            {"id": "expired", "label_en": "Expired", "label_ar": "منتهية", "count": expired, "color": "red"},
            {"id": "critical", "label_en": "Critical (1-7 days)", "label_ar": "حرجة", "count": critical, "color": "red"},
            {"id": "warning", "label_en": "Warning (8-30 days)", "label_ar": "تحذير", "count": warning, "color": "orange"},
            {"id": "upcoming", "label_en": "Upcoming (31-60 days)", "label_ar": "قادمة", "count": upcoming, "color": "yellow"},
            {"id": "active", "label_en": "Active (>60 days)", "label_ar": "نشطة", "count": active, "color": "green"},
            {"id": "my_documents", "label_en": "My Documents", "label_ar": "وثائقي", "count": my_docs, "color": "blue"}
        ]
    }
