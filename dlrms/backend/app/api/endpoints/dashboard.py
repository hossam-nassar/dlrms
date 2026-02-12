"""
Dashboard API Endpoints
Statistics, analytics, and overview data
"""
from typing import Optional, List
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_

from app.core.database import get_db
from app.core.security import Permission
from app.api.deps import get_current_active_user, require_permission
from app.models.user import User
from app.models.document import Document, DocumentStatus, DateEvent
from app.models.document_type import DocumentType
from app.schemas.common import (
    DashboardResponse,
    DashboardStats,
    DocumentTypeStats,
    OwnerStats,
    UpcomingEvent
)
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get("/overview", response_model=DashboardResponse)
async def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get complete dashboard overview with all statistics.
    Main endpoint for dashboard page.
    """
    service = DashboardService(db)
    
    # Get all dashboard components
    overview = service.get_overview_stats()
    by_type = service.get_stats_by_type()
    by_owner = service.get_stats_by_owner()
    upcoming = service.get_upcoming_events(limit=10)
    recent_expired = service.get_recent_expired(limit=10)
    
    return DashboardResponse(
        overview=DashboardStats(**overview),
        by_type=[DocumentTypeStats(**t) for t in by_type],
        by_owner=[OwnerStats(**o) for o in by_owner],
        upcoming_events=[UpcomingEvent(**e) for e in upcoming],
        recent_expired=[UpcomingEvent(**e) for e in recent_expired]
    )


@router.get("/stats/overview", response_model=DashboardStats)
async def get_overview_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get overview statistics only.
    """
    service = DashboardService(db)
    stats = service.get_overview_stats()
    return DashboardStats(**stats)


@router.get("/stats/by-type", response_model=List[DocumentTypeStats])
async def get_stats_by_document_type(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get document counts grouped by document type.
    """
    service = DashboardService(db)
    stats = service.get_stats_by_type()
    return [DocumentTypeStats(**t) for t in stats]


@router.get("/stats/by-owner", response_model=List[OwnerStats])
async def get_stats_by_owner(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get document counts grouped by owner.
    """
    service = DashboardService(db)
    stats = service.get_stats_by_owner()
    return [OwnerStats(**o) for o in stats]


@router.get("/upcoming-events", response_model=List[UpcomingEvent])
async def get_upcoming_events(
    days: int = Query(90, ge=1, le=365, description="Events in next N days"),
    document_type_id: Optional[int] = Query(None, description="Filter by document type"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get upcoming date events across all documents.
    """
    service = DashboardService(db)
    events = service.get_upcoming_events(days=days, limit=limit)
    
    # Filter by document type if specified
    if document_type_id:
        events = [e for e in events if e.get('document_type_id') == document_type_id]
    
    return [UpcomingEvent(**e) for e in events]


@router.get("/recent-expired", response_model=List[UpcomingEvent])
async def get_recent_expired(
    days: int = Query(30, ge=1, le=365, description="Expired in last N days"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get recently expired documents.
    """
    service = DashboardService(db)
    expired = service.get_recent_expired(days=days, limit=limit)
    return [UpcomingEvent(**e) for e in expired]


@router.get("/risk-heatmap")
async def get_risk_heatmap(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get risk heatmap data - matrix of document types vs status.
    """
    service = DashboardService(db)
    return service.get_risk_heatmap_data()


@router.get("/timeline")
async def get_timeline_data(
    months: int = Query(6, ge=1, le=24, description="Timeline for next N months"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get timeline data showing document expiries by month.
    Useful for timeline visualization.
    """
    from sqlalchemy import extract
    
    today = date.today()
    end_date = today + timedelta(days=months * 30)
    
    # Group by month
    monthly_data = db.query(
        extract('year', Document.primary_expiry_date).label('year'),
        extract('month', Document.primary_expiry_date).label('month'),
        DocumentType.name_en,
        func.count(Document.id)
    ).join(
        DocumentType, Document.document_type_id == DocumentType.id
    ).filter(
        Document.is_archived == False,
        Document.primary_expiry_date >= today,
        Document.primary_expiry_date <= end_date
    ).group_by(
        extract('year', Document.primary_expiry_date),
        extract('month', Document.primary_expiry_date),
        DocumentType.name_en
    ).order_by(
        extract('year', Document.primary_expiry_date),
        extract('month', Document.primary_expiry_date)
    ).all()
    
    # Organize by month
    timeline = {}
    for year, month, doc_type, count in monthly_data:
        key = f"{int(year)}-{int(month):02d}"
        if key not in timeline:
            timeline[key] = {"month": key, "total": 0, "by_type": {}}
        timeline[key]["by_type"][doc_type] = count
        timeline[key]["total"] += count
    
    return {
        "months": months,
        "timeline": list(timeline.values())
    }


@router.get("/trends")
async def get_trends_data(
    days: int = Query(30, ge=7, le=365, description="Trend data for last N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get trend data showing document status changes over time.
    """
    from sqlalchemy import cast, Date
    from app.models.audit import AuditLog
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    # Daily document creations
    creations = db.query(
        cast(AuditLog.created_at, Date),
        func.count(AuditLog.id)
    ).filter(
        AuditLog.created_at >= cutoff,
        AuditLog.entity_type == 'document',
        AuditLog.action == 'create'
    ).group_by(
        cast(AuditLog.created_at, Date)
    ).order_by(
        cast(AuditLog.created_at, Date)
    ).all()
    
    # Daily renewals
    renewals = db.query(
        cast(AuditLog.created_at, Date),
        func.count(AuditLog.id)
    ).filter(
        AuditLog.created_at >= cutoff,
        AuditLog.entity_type == 'document',
        AuditLog.action == 'renew'
    ).group_by(
        cast(AuditLog.created_at, Date)
    ).order_by(
        cast(AuditLog.created_at, Date)
    ).all()
    
    # Documents expiring each day
    expiries = db.query(
        Document.primary_expiry_date,
        func.count(Document.id)
    ).filter(
        Document.is_archived == False,
        Document.primary_expiry_date >= cutoff.date(),
        Document.primary_expiry_date <= date.today() + timedelta(days=days)
    ).group_by(
        Document.primary_expiry_date
    ).order_by(
        Document.primary_expiry_date
    ).all()
    
    return {
        "period_days": days,
        "creations": [
            {"date": str(d), "count": c} for d, c in creations
        ],
        "renewals": [
            {"date": str(d), "count": c} for d, c in renewals
        ],
        "expiries": [
            {"date": str(d), "count": c} for d, c in expiries
        ]
    }


@router.get("/kpis")
async def get_kpi_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get Key Performance Indicators for document management.
    """
    today = date.today()
    thirty_days_ago = today - timedelta(days=30)
    
    # Total active documents
    total_active = db.query(func.count(Document.id)).filter(
        Document.is_archived == False
    ).scalar()
    
    # Expired documents
    expired = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.EXPIRED.value
    ).scalar()
    
    # Compliance rate (not expired / total)
    compliance_rate = ((total_active - expired) / total_active * 100) if total_active > 0 else 100
    
    # Critical documents
    critical = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.CRITICAL.value
    ).scalar()
    
    # Documents renewed in last 30 days
    renewed_count = db.query(func.count(Document.id)).filter(
        Document.created_at >= thirty_days_ago,
        Document.previous_version_id.isnot(None)
    ).scalar()
    
    # Average days until expiry for non-expired documents
    avg_days = db.query(func.avg(Document.days_until_expiry)).filter(
        Document.is_archived == False,
        Document.days_until_expiry > 0
    ).scalar()
    
    # Documents with no primary expiry date
    no_expiry = db.query(func.count(Document.id)).filter(
        Document.is_archived == False,
        Document.primary_expiry_date.is_(None)
    ).scalar()
    
    # Most common document type
    top_type = db.query(
        DocumentType.name_en,
        func.count(Document.id).label('count')
    ).join(
        Document, DocumentType.id == Document.document_type_id
    ).filter(
        Document.is_archived == False
    ).group_by(
        DocumentType.name_en
    ).order_by(
        func.count(Document.id).desc()
    ).first()
    
    return {
        "total_active_documents": total_active,
        "expired_documents": expired,
        "critical_documents": critical,
        "compliance_rate": round(compliance_rate, 1),
        "renewals_last_30_days": renewed_count,
        "average_days_until_expiry": round(avg_days, 0) if avg_days else None,
        "documents_without_expiry": no_expiry,
        "most_common_type": top_type[0] if top_type else None,
        "most_common_type_count": top_type[1] if top_type else 0
    }


@router.get("/alerts")
async def get_active_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    Get active alerts requiring attention.
    """
    today = date.today()
    
    # Expired documents
    expired_docs = db.query(Document).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.EXPIRED.value
    ).order_by(Document.primary_expiry_date).limit(10).all()
    
    # Critical documents (1-7 days)
    critical_docs = db.query(Document).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.CRITICAL.value
    ).order_by(Document.primary_expiry_date).limit(10).all()
    
    # Warning documents (8-30 days)
    warning_docs = db.query(Document).filter(
        Document.is_archived == False,
        Document.status == DocumentStatus.WARNING.value
    ).order_by(Document.primary_expiry_date).limit(10).all()
    
    def doc_to_alert(doc, severity):
        return {
            "id": doc.id,
            "document_number": doc.document_number,
            "related_entity": doc.related_entity,
            "document_type_id": doc.document_type_id,
            "primary_expiry_date": str(doc.primary_expiry_date) if doc.primary_expiry_date else None,
            "days_until_expiry": doc.days_until_expiry,
            "severity": severity,
            "owner_id": doc.owner_id
        }
    
    alerts = []
    for doc in expired_docs:
        alerts.append(doc_to_alert(doc, "expired"))
    for doc in critical_docs:
        alerts.append(doc_to_alert(doc, "critical"))
    for doc in warning_docs:
        alerts.append(doc_to_alert(doc, "warning"))
    
    return {
        "total_alerts": len(alerts),
        "expired_count": len(expired_docs),
        "critical_count": len(critical_docs),
        "warning_count": len(warning_docs),
        "alerts": alerts
    }


@router.get("/my-documents")
async def get_my_documents_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get summary of documents owned by current user.
    """
    # Counts by status
    status_counts = db.query(
        Document.status,
        func.count(Document.id)
    ).filter(
        Document.owner_id == current_user.id,
        Document.is_archived == False
    ).group_by(
        Document.status
    ).all()
    
    counts = {s.value: 0 for s in DocumentStatus}
    for status_val, count in status_counts:
        if status_val:
            counts[status_val] = count
    
    total = sum(counts.values())
    
    # Upcoming expirations (next 30 days)
    upcoming = db.query(Document).filter(
        Document.owner_id == current_user.id,
        Document.is_archived == False,
        Document.days_until_expiry <= 30,
        Document.days_until_expiry > 0
    ).order_by(Document.primary_expiry_date).limit(5).all()
    
    return {
        "total_documents": total,
        "by_status": counts,
        "upcoming_expirations": [
            {
                "id": d.id,
                "document_number": d.document_number,
                "related_entity": d.related_entity,
                "primary_expiry_date": str(d.primary_expiry_date),
                "days_until_expiry": d.days_until_expiry,
                "status": d.status
            }
            for d in upcoming
        ]
    }
