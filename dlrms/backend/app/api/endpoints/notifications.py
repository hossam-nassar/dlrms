"""
Notification Management API Endpoints
User notifications, read status, and preferences
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.security import Permission
from app.api.deps import get_current_active_user, require_permission
from app.models.user import User
from app.models.notification import Notification, NotificationType
from app.schemas.common import NotificationResponse, NotificationListResponse
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("", response_model=NotificationListResponse)
async def get_notifications(
    is_read: Optional[bool] = Query(None, description="Filter by read status"),
    notification_type: Optional[str] = Query(None, description="Filter by type"),
    priority: Optional[int] = Query(None, ge=0, le=2, description="Filter by priority (0-2)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's notifications with pagination.
    Returns notifications sorted by created_at descending (newest first).
    """
    service = NotificationService(db)
    notifications, total, unread_count = service.get_user_notifications(
        user_id=current_user.id,
        is_read=is_read,
        notification_type=notification_type,
        priority=priority,
        page=page,
        page_size=page_size
    )
    
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(n) for n in notifications],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
        unread_count=unread_count
    )


@router.get("/unread-count")
async def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get count of unread notifications.
    Useful for badge display in UI.
    """
    count = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).scalar()
    
    # Also get count by priority
    high_priority = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,
        Notification.priority >= 1
    ).scalar()
    
    critical = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,
        Notification.priority == 2
    ).scalar()
    
    return {
        "unread_count": count,
        "high_priority_count": high_priority,
        "critical_count": critical
    }


@router.get("/summary")
async def get_notification_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get notification statistics summary.
    """
    # Count by type
    type_counts = db.query(
        Notification.notification_type,
        func.count(Notification.id)
    ).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).group_by(
        Notification.notification_type
    ).all()
    
    by_type = {t.value: 0 for t in NotificationType}
    for ntype, count in type_counts:
        if ntype:
            by_type[ntype] = count
    
    # Recent (last 24 hours)
    from datetime import timedelta
    yesterday = datetime.utcnow() - timedelta(days=1)
    recent = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.created_at >= yesterday
    ).scalar()
    
    # Total unread
    unread = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).scalar()
    
    return {
        "unread_total": unread,
        "recent_24h": recent,
        "by_type": by_type
    }


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get a single notification.
    """
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    return NotificationResponse.model_validate(notification)


@router.put("/{notification_id}/read", response_model=NotificationResponse)
async def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Mark a single notification as read.
    """
    service = NotificationService(db)
    notification = service.mark_as_read(notification_id, current_user.id)
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    db.commit()
    return NotificationResponse.model_validate(notification)


@router.put("/{notification_id}/unread", response_model=NotificationResponse)
async def mark_as_unread(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Mark a notification as unread.
    """
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    notification.is_read = False
    notification.read_at = None
    
    db.commit()
    db.refresh(notification)
    
    return NotificationResponse.model_validate(notification)


@router.post("/read-all")
async def mark_all_as_read(
    notification_type: Optional[str] = Query(None, description="Only mark this type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Mark all notifications as read.
    Optionally filter by notification type.
    """
    service = NotificationService(db)
    count = service.mark_all_as_read(current_user.id, notification_type)
    db.commit()
    
    return {
        "message": f"Marked {count} notifications as read",
        "count": count
    }


@router.post("/read-multiple")
async def mark_multiple_as_read(
    notification_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Mark multiple notifications as read by ID.
    """
    now = datetime.utcnow()
    
    count = db.query(Notification).filter(
        Notification.id.in_(notification_ids),
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).update(
        {"is_read": True, "read_at": now},
        synchronize_session=False
    )
    
    db.commit()
    
    return {
        "message": f"Marked {count} notifications as read",
        "count": count
    }


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a notification.
    """
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    db.delete(notification)
    db.commit()


@router.delete("/clear-read")
async def clear_read_notifications(
    older_than_days: int = Query(30, ge=1, le=365, description="Delete read notifications older than N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete all read notifications older than specified days.
    """
    from datetime import timedelta
    
    cutoff = datetime.utcnow() - timedelta(days=older_than_days)
    
    count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == True,
        Notification.read_at < cutoff
    ).delete(synchronize_session=False)
    
    db.commit()
    
    return {
        "message": f"Deleted {count} read notifications",
        "count": count
    }


# Admin endpoints for managing system notifications

@router.post("/send", status_code=status.HTTP_201_CREATED)
async def send_notification(
    user_id: int,
    title: str,
    message: str,
    title_ar: Optional[str] = None,
    message_ar: Optional[str] = None,
    notification_type: str = "system",
    channel: str = "in_app",
    priority: int = 0,
    document_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.NOTIFY_SEND))
):
    """
    Send a notification to a user (admin/manager only).
    """
    # Verify target user exists
    from app.models.user import User as UserModel
    target_user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user not found"
        )
    
    service = NotificationService(db)
    notification = service.create_notification(
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        title_ar=title_ar,
        message_ar=message_ar,
        document_id=document_id,
        channel=channel,
        priority=priority
    )
    
    db.commit()
    db.refresh(notification)
    
    return NotificationResponse.model_validate(notification)


@router.post("/broadcast", status_code=status.HTTP_201_CREATED)
async def broadcast_notification(
    title: str,
    message: str,
    title_ar: Optional[str] = None,
    message_ar: Optional[str] = None,
    role_ids: Optional[List[int]] = Query(None, description="Send to users with these roles"),
    channel: str = "in_app",
    priority: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.NOTIFY_SEND))
):
    """
    Broadcast a notification to multiple users (admin only).
    If role_ids is provided, only users with those roles receive the notification.
    """
    from app.models.user import User as UserModel
    
    query = db.query(UserModel).filter(UserModel.is_active == True)
    
    if role_ids:
        query = query.filter(UserModel.role_id.in_(role_ids))
    
    users = query.all()
    
    if not users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No users found matching criteria"
        )
    
    service = NotificationService(db)
    count = 0
    
    for user in users:
        service.create_notification(
            user_id=user.id,
            notification_type="system",
            title=title,
            message=message,
            title_ar=title_ar,
            message_ar=message_ar,
            channel=channel,
            priority=priority
        )
        count += 1
    
    db.commit()
    
    return {
        "message": f"Notification sent to {count} users",
        "count": count
    }


@router.post("/process-pending")
async def trigger_notification_processing(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.NOTIFY_SEND))
):
    """
    Manually trigger notification processing for pending date events.
    Normally runs automatically via scheduler at 7 AM.
    """
    service = NotificationService(db)
    count = service.process_pending_notifications()
    db.commit()
    
    return {
        "message": f"Processed {count} notifications",
        "count": count
    }
