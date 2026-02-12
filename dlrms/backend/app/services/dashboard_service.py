"""
Dashboard Service
Statistics and analytics for the dashboard
"""
from datetime import date, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models import Document, DocumentType, DateEvent, User, DocumentStatus


class DashboardService:
    """Service for dashboard statistics."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_overview_stats(self) -> Dict[str, int]:
        """Get overview statistics."""
        today = date.today()
        
        # Base query for non-archived documents
        base_query = self.db.query(Document).filter(Document.is_archived == False)
        
        total = base_query.count()
        
        stats = {
            "total_documents": total,
            "expired_count": base_query.filter(Document.status == DocumentStatus.EXPIRED).count(),
            "critical_count": base_query.filter(Document.status == DocumentStatus.CRITICAL).count(),
            "warning_count": base_query.filter(Document.status == DocumentStatus.WARNING).count(),
            "upcoming_count": base_query.filter(Document.status == DocumentStatus.UPCOMING).count(),
            "active_count": base_query.filter(Document.status == DocumentStatus.ACTIVE).count(),
            "expiring_in_7_days": base_query.filter(
                Document.primary_expiry_date <= today + timedelta(days=7),
                Document.primary_expiry_date >= today
            ).count(),
            "expiring_in_30_days": base_query.filter(
                Document.primary_expiry_date <= today + timedelta(days=30),
                Document.primary_expiry_date >= today
            ).count(),
            "expiring_in_60_days": base_query.filter(
                Document.primary_expiry_date <= today + timedelta(days=60),
                Document.primary_expiry_date >= today
            ).count(),
        }
        
        return stats
    
    def get_stats_by_type(self) -> List[Dict[str, Any]]:
        """Get statistics grouped by document type."""
        results = self.db.query(
            DocumentType.id,
            DocumentType.code,
            DocumentType.name_en,
            DocumentType.name_ar,
            func.count(Document.id).label('total'),
            func.sum(func.cast(Document.status == DocumentStatus.EXPIRED, Integer)).label('expired'),
            func.sum(func.cast(Document.status == DocumentStatus.CRITICAL, Integer)).label('critical'),
            func.sum(func.cast(Document.status == DocumentStatus.WARNING, Integer)).label('warning'),
            func.sum(func.cast(Document.status == DocumentStatus.UPCOMING, Integer)).label('upcoming'),
            func.sum(func.cast(Document.status == DocumentStatus.ACTIVE, Integer)).label('active'),
        ).outerjoin(Document, and_(
            Document.document_type_id == DocumentType.id,
            Document.is_archived == False
        )).group_by(
            DocumentType.id,
            DocumentType.code,
            DocumentType.name_en,
            DocumentType.name_ar
        ).all()
        
        return [
            {
                "document_type_id": r[0],
                "document_type_code": r[1],
                "document_type_name_en": r[2],
                "document_type_name_ar": r[3],
                "total": r[4] or 0,
                "expired": r[5] or 0,
                "critical": r[6] or 0,
                "warning": r[7] or 0,
                "upcoming": r[8] or 0,
                "active": r[9] or 0,
            }
            for r in results
        ]
    
    def get_stats_by_owner(self) -> List[Dict[str, Any]]:
        """Get statistics grouped by document owner."""
        results = self.db.query(
            User.id,
            User.full_name,
            User.username,
            func.count(Document.id).label('total'),
            func.sum(func.cast(Document.status == DocumentStatus.EXPIRED, Integer)).label('expired'),
            func.sum(func.cast(Document.status == DocumentStatus.CRITICAL, Integer)).label('critical'),
            func.sum(func.cast(Document.status == DocumentStatus.WARNING, Integer)).label('warning'),
        ).outerjoin(Document, and_(
            Document.owner_id == User.id,
            Document.is_archived == False
        )).filter(
            User.is_active == True
        ).group_by(
            User.id,
            User.full_name,
            User.username
        ).having(func.count(Document.id) > 0).all()
        
        return [
            {
                "owner_id": r[0],
                "owner_name": r[1] or r[2],
                "total": r[3] or 0,
                "expired": r[4] or 0,
                "critical": r[5] or 0,
                "warning": r[6] or 0,
            }
            for r in results
        ]
    
    def get_upcoming_events(self, days: int = 90) -> List[Dict[str, Any]]:
        """Get upcoming date events for timeline."""
        today = date.today()
        end_date = today + timedelta(days=days)
        
        results = self.db.query(
            DateEvent,
            Document,
            DocumentType.name_en
        ).join(Document).join(DocumentType).filter(
            Document.is_archived == False,
            DateEvent.event_date >= today,
            DateEvent.event_date <= end_date
        ).order_by(DateEvent.event_date.asc()).limit(100).all()
        
        return [
            {
                "document_id": doc.id,
                "document_number": doc.document_number,
                "related_entity": doc.related_entity,
                "document_type_name_en": type_name,
                "event_key": event.event_key,
                "event_label_en": event.label_en,
                "event_date": event.event_date,
                "days_until": (event.event_date - today).days,
                "status": doc.status.value if doc.status else "unknown"
            }
            for event, doc, type_name in results
        ]
    
    def get_recent_expired(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently expired documents."""
        today = date.today()
        thirty_days_ago = today - timedelta(days=30)
        
        documents = self.db.query(Document).join(DocumentType).filter(
            Document.is_archived == False,
            Document.primary_expiry_date < today,
            Document.primary_expiry_date >= thirty_days_ago
        ).order_by(Document.primary_expiry_date.desc()).limit(limit).all()
        
        return [
            {
                "id": doc.id,
                "document_number": doc.document_number,
                "related_entity": doc.related_entity,
                "document_type_name": doc.document_type.name_en if doc.document_type else None,
                "expiry_date": doc.primary_expiry_date,
                "days_overdue": (today - doc.primary_expiry_date).days,
                "owner_name": doc.owner.full_name if doc.owner else None
            }
            for doc in documents
        ]
    
    def get_risk_heatmap_data(self) -> List[Dict[str, Any]]:
        """Get data for risk heatmap (by type and status)."""
        results = self.db.query(
            DocumentType.code,
            DocumentType.name_en,
            Document.status,
            func.count(Document.id).label('count')
        ).join(DocumentType).filter(
            Document.is_archived == False
        ).group_by(
            DocumentType.code,
            DocumentType.name_en,
            Document.status
        ).all()
        
        # Transform to heatmap format
        heatmap = {}
        for code, name, status, count in results:
            if code not in heatmap:
                heatmap[code] = {
                    "code": code,
                    "name": name,
                    "active": 0,
                    "upcoming": 0,
                    "warning": 0,
                    "critical": 0,
                    "expired": 0
                }
            if status:
                heatmap[code][status.value] = count
        
        return list(heatmap.values())


# Import Integer for SQL casting
from sqlalchemy import Integer
