"""
Audit Log API Endpoints
View and export audit trail data
"""
from typing import Optional, List
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import csv
import io

from app.core.database import get_db
from app.core.security import Permission
from app.api.deps import get_current_active_user, require_permission, get_client_ip
from app.models.user import User
from app.models.audit import AuditLog, SavedView
from app.schemas.common import (
    AuditLogResponse,
    AuditLogListResponse,
    AuditLogFilter,
    SavedViewCreate,
    SavedViewUpdate,
    SavedViewResponse
)
from app.services.audit_service import AuditService

router = APIRouter()


@router.get("/logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    # Filters
    user_id: Optional[int] = Query(None, description="Filter by user"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    entity_id: Optional[int] = Query(None, description="Filter by entity ID"),
    date_from: Optional[date] = Query(None, description="From date"),
    date_to: Optional[date] = Query(None, description="To date"),
    ip_address: Optional[str] = Query(None, description="Filter by IP address"),
    # Pagination
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    # Dependencies
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.AUDIT_VIEW))
):
    """
    Get paginated audit logs with filters.
    Requires AUDIT_VIEW permission (admin/manager).
    """
    service = AuditService(db)
    
    filters = AuditLogFilter(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        date_from=date_from,
        date_to=date_to,
        ip_address=ip_address
    )
    
    logs, total = service.get_logs(
        filters=filters,
        page=page,
        page_size=page_size
    )
    
    return AuditLogListResponse(
        items=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.get("/logs/entity/{entity_type}/{entity_id}", response_model=List[AuditLogResponse])
async def get_entity_history(
    entity_type: str,
    entity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.AUDIT_VIEW))
):
    """
    Get complete audit history for a specific entity.
    Useful for viewing all changes to a document.
    """
    service = AuditService(db)
    logs = service.get_entity_history(entity_type, entity_id)
    return [AuditLogResponse.model_validate(log) for log in logs]


@router.get("/logs/{log_id}", response_model=AuditLogResponse)
async def get_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.AUDIT_VIEW))
):
    """
    Get a single audit log entry with full details.
    """
    log = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log not found"
        )
    
    return AuditLogResponse.model_validate(log)


@router.get("/logs/export/csv")
async def export_audit_logs_csv(
    user_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.EXPORT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Export audit logs to CSV file.
    Limited to 10,000 records.
    """
    service = AuditService(db)
    
    filters = AuditLogFilter(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        date_from=date_from,
        date_to=date_to
    )
    
    # Get all matching logs (up to limit)
    logs, total = service.get_logs(filters=filters, page=1, page_size=10000)
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'ID', 'Timestamp', 'User ID', 'Username', 'Action',
        'Entity Type', 'Entity ID', 'Entity Name',
        'IP Address', 'Request Path', 'Request Method'
    ])
    
    # Data rows
    for log in logs:
        writer.writerow([
            log.id,
            log.created_at.isoformat() if log.created_at else '',
            log.user_id or '',
            log.user.username if log.user else '',
            log.action or '',
            log.entity_type or '',
            log.entity_id or '',
            log.entity_name or '',
            log.ip_address or '',
            log.request_path or '',
            log.request_method or ''
        ])
    
    # Log the export
    service.log_action(
        user_id=current_user.id,
        action="export",
        entity_type="audit_log",
        entity_id=0,
        entity_name=f"Audit logs export ({len(logs)} records)",
        ip_address=client_ip
    )
    db.commit()
    
    # Return as downloadable file
    output.seek(0)
    filename = f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/statistics")
async def get_audit_statistics(
    days: int = Query(30, ge=1, le=365, description="Statistics for last N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.AUDIT_VIEW))
):
    """
    Get audit log statistics.
    """
    from datetime import timedelta
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    # Total actions
    total = db.query(func.count(AuditLog.id)).filter(
        AuditLog.created_at >= cutoff
    ).scalar()
    
    # By action type
    by_action = db.query(
        AuditLog.action,
        func.count(AuditLog.id)
    ).filter(
        AuditLog.created_at >= cutoff
    ).group_by(
        AuditLog.action
    ).all()
    
    # By entity type
    by_entity = db.query(
        AuditLog.entity_type,
        func.count(AuditLog.id)
    ).filter(
        AuditLog.created_at >= cutoff
    ).group_by(
        AuditLog.entity_type
    ).all()
    
    # By user (top 10)
    by_user = db.query(
        AuditLog.user_id,
        User.username,
        func.count(AuditLog.id)
    ).join(
        User, AuditLog.user_id == User.id, isouter=True
    ).filter(
        AuditLog.created_at >= cutoff
    ).group_by(
        AuditLog.user_id,
        User.username
    ).order_by(
        func.count(AuditLog.id).desc()
    ).limit(10).all()
    
    # Daily counts
    from sqlalchemy import cast, Date
    daily = db.query(
        cast(AuditLog.created_at, Date),
        func.count(AuditLog.id)
    ).filter(
        AuditLog.created_at >= cutoff
    ).group_by(
        cast(AuditLog.created_at, Date)
    ).order_by(
        cast(AuditLog.created_at, Date)
    ).all()
    
    return {
        "period_days": days,
        "total_actions": total,
        "by_action": {action: count for action, count in by_action},
        "by_entity_type": {entity: count for entity, count in by_entity},
        "top_users": [
            {"user_id": uid, "username": uname, "count": count}
            for uid, uname, count in by_user
        ],
        "daily_counts": [
            {"date": str(d), "count": count}
            for d, count in daily
        ]
    }


# Saved Views Management

@router.get("/saved-views", response_model=List[SavedViewResponse])
async def list_saved_views(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get user's saved views plus shared views.
    """
    views = db.query(SavedView).filter(
        (SavedView.user_id == current_user.id) | (SavedView.is_shared == True)
    ).order_by(
        SavedView.is_default.desc(),
        SavedView.name
    ).all()
    
    return [SavedViewResponse.model_validate(v) for v in views]


@router.post("/saved-views", response_model=SavedViewResponse, status_code=status.HTTP_201_CREATED)
async def create_saved_view(
    view_in: SavedViewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new saved view.
    """
    # If setting as default, unset other defaults for this user
    if view_in.is_default:
        db.query(SavedView).filter(
            SavedView.user_id == current_user.id,
            SavedView.is_default == True
        ).update({"is_default": False})
    
    view = SavedView(
        user_id=current_user.id,
        name=view_in.name,
        name_ar=view_in.name_ar,
        filters=view_in.filters,
        columns=view_in.columns,
        sort_by=view_in.sort_by,
        sort_desc=view_in.sort_desc,
        is_default=view_in.is_default,
        is_shared=view_in.is_shared
    )
    db.add(view)
    db.commit()
    db.refresh(view)
    
    return SavedViewResponse.model_validate(view)


@router.get("/saved-views/{view_id}", response_model=SavedViewResponse)
async def get_saved_view(
    view_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get a saved view.
    """
    view = db.query(SavedView).filter(
        SavedView.id == view_id,
        (SavedView.user_id == current_user.id) | (SavedView.is_shared == True)
    ).first()
    
    if not view:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved view not found"
        )
    
    return SavedViewResponse.model_validate(view)


@router.put("/saved-views/{view_id}", response_model=SavedViewResponse)
async def update_saved_view(
    view_id: int,
    view_in: SavedViewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update a saved view. Only the owner can update.
    """
    view = db.query(SavedView).filter(
        SavedView.id == view_id,
        SavedView.user_id == current_user.id
    ).first()
    
    if not view:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved view not found or access denied"
        )
    
    # Handle default flag
    if view_in.is_default is True:
        db.query(SavedView).filter(
            SavedView.user_id == current_user.id,
            SavedView.id != view_id,
            SavedView.is_default == True
        ).update({"is_default": False})
    
    # Update fields
    update_data = view_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(view, field, value)
    
    db.commit()
    db.refresh(view)
    
    return SavedViewResponse.model_validate(view)


@router.delete("/saved-views/{view_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_view(
    view_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a saved view. Only the owner can delete.
    """
    view = db.query(SavedView).filter(
        SavedView.id == view_id,
        SavedView.user_id == current_user.id
    ).first()
    
    if not view:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved view not found or access denied"
        )
    
    db.delete(view)
    db.commit()


@router.post("/saved-views/{view_id}/set-default", response_model=SavedViewResponse)
async def set_default_view(
    view_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Set a view as the default for this user.
    """
    view = db.query(SavedView).filter(
        SavedView.id == view_id,
        (SavedView.user_id == current_user.id) | (SavedView.is_shared == True)
    ).first()
    
    if not view:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved view not found"
        )
    
    # Unset other defaults
    db.query(SavedView).filter(
        SavedView.user_id == current_user.id,
        SavedView.is_default == True
    ).update({"is_default": False})
    
    # Set this one as default (clone if shared and not owned)
    if view.user_id != current_user.id:
        # Create a copy for this user
        new_view = SavedView(
            user_id=current_user.id,
            name=view.name,
            name_ar=view.name_ar,
            filters=view.filters,
            columns=view.columns,
            sort_by=view.sort_by,
            sort_desc=view.sort_desc,
            is_default=True,
            is_shared=False
        )
        db.add(new_view)
        db.commit()
        db.refresh(new_view)
        return SavedViewResponse.model_validate(new_view)
    else:
        view.is_default = True
        db.commit()
        db.refresh(view)
        return SavedViewResponse.model_validate(view)
