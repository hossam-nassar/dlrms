"""
Notification Service
Handles notification scheduling and delivery
"""
from datetime import date, datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

from app.core.config import settings
from app.core.database import SessionLocal
from app.models import (
    Notification, NotificationSchedule, NotificationType, NotificationChannel,
    Document, DateEvent, User
)

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for notification management."""
    
    def __init__(self, db: Session = None):
        self.db = db
    
    def _get_db(self) -> Session:
        """Get database session."""
        if self.db:
            return self.db
        return SessionLocal()
    
    def create_notification(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
        title_ar: Optional[str] = None,
        message_ar: Optional[str] = None,
        document_id: Optional[int] = None,
        date_event_id: Optional[int] = None,
        priority: int = 0,
        channel: NotificationChannel = NotificationChannel.BOTH,
        metadata: Optional[dict] = None
    ) -> Notification:
        """Create a new notification."""
        db = self._get_db()
        
        notification = Notification(
            user_id=user_id,
            document_id=document_id,
            date_event_id=date_event_id,
            notification_type=notification_type,
            title=title,
            title_ar=title_ar,
            message=message,
            message_ar=message_ar,
            priority=priority,
            channel=channel,
            metadata=metadata
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        # Send email if enabled
        if channel in [NotificationChannel.EMAIL, NotificationChannel.BOTH]:
            self._send_email_notification(notification, db)
        
        return notification
    
    def _send_email_notification(self, notification: Notification, db: Session):
        """Send email notification."""
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            logger.warning("SMTP not configured, skipping email notification")
            return
        
        try:
            user = db.query(User).get(notification.user_id)
            if not user or not user.email:
                return
            
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[DLRMS] {notification.title}"
            msg['From'] = settings.EMAIL_FROM
            msg['To'] = user.email
            
            # Create HTML email
            html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; direction: ltr;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #1a365d;">{notification.title}</h2>
                    <p>{notification.message}</p>
                    
                    {f'<div style="direction: rtl; text-align: right; margin-top: 20px; padding-top: 20px; border-top: 1px solid #e2e8f0;"><h3>{notification.title_ar}</h3><p>{notification.message_ar}</p></div>' if notification.title_ar else ''}
                    
                    <hr style="margin-top: 30px; border: 0; border-top: 1px solid #e2e8f0;">
                    <p style="color: #718096; font-size: 12px;">
                        This is an automated notification from DLRMS.
                        <br>هذا إشعار آلي من نظام إدارة الوثائق.
                    </p>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html, 'html'))
            
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            
            notification.email_sent = True
            notification.email_sent_at = datetime.utcnow()
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            notification.email_error = str(e)
            db.commit()
    
    def process_pending_notifications(self):
        """
        Process pending notifications based on date events.
        Called by scheduled job.
        """
        db = self._get_db()
        today = date.today()
        
        try:
            # Get all active documents with date events
            date_events = db.query(DateEvent).join(Document).filter(
                Document.is_archived == False,
                DateEvent.notifications_enabled == True
            ).all()
            
            notifications_created = 0
            
            for event in date_events:
                days_until = (event.event_date - today).days
                
                # Check if we should notify based on rules
                if days_until in event.notify_rules:
                    # Check if notification already sent for this day
                    existing = db.query(NotificationSchedule).filter(
                        NotificationSchedule.document_id == event.document_id,
                        NotificationSchedule.date_event_id == event.id,
                        NotificationSchedule.days_before == days_until,
                        NotificationSchedule.is_sent == True
                    ).first()
                    
                    if not existing:
                        # Get document and owner
                        document = db.query(Document).get(event.document_id)
                        if document and document.owner_id:
                            # Determine notification type and priority
                            if days_until <= 0:
                                notif_type = NotificationType.EXPIRED
                                priority = 2
                                title = f"Document Expired: {document.document_number or 'N/A'}"
                                title_ar = f"انتهت صلاحية الوثيقة: {document.document_number or 'غير متوفر'}"
                            elif days_until <= 7:
                                notif_type = NotificationType.CRITICAL_ALERT
                                priority = 2
                                title = f"Critical: Document expires in {days_until} days"
                                title_ar = f"تنبيه حرج: الوثيقة تنتهي خلال {days_until} يوم"
                            else:
                                notif_type = NotificationType.EXPIRY_REMINDER
                                priority = 1 if days_until <= 30 else 0
                                title = f"Reminder: Document expires in {days_until} days"
                                title_ar = f"تذكير: الوثيقة تنتهي خلال {days_until} يوم"
                            
                            message = f"""
                            Document: {document.document_number or 'N/A'}
                            Entity: {document.related_entity or 'N/A'}
                            Event: {event.label_en}
                            Date: {event.event_date.strftime('%Y-%m-%d')}
                            """
                            
                            message_ar = f"""
                            الوثيقة: {document.document_number or 'غير متوفر'}
                            الجهة: {document.related_entity_ar or document.related_entity or 'غير متوفر'}
                            الحدث: {event.label_ar}
                            التاريخ: {event.event_date.strftime('%Y-%m-%d')}
                            """
                            
                            # Create notification
                            self.create_notification(
                                user_id=document.owner_id,
                                notification_type=notif_type,
                                title=title,
                                message=message.strip(),
                                title_ar=title_ar,
                                message_ar=message_ar.strip(),
                                document_id=document.id,
                                date_event_id=event.id,
                                priority=priority,
                                metadata={
                                    "days_until": days_until,
                                    "event_key": event.event_key,
                                    "event_date": str(event.event_date)
                                }
                            )
                            
                            # Record schedule
                            schedule = NotificationSchedule(
                                document_id=document.id,
                                date_event_id=event.id,
                                days_before=days_until,
                                scheduled_date=datetime.utcnow(),
                                is_sent=True,
                                sent_at=datetime.utcnow()
                            )
                            db.add(schedule)
                            
                            notifications_created += 1
                            
                            # Escalate to manager if critical/expired
                            if priority == 2 and document.owner:
                                manager = db.query(User).join(User.role).filter(
                                    User.role.has(name="manager"),
                                    User.is_active == True
                                ).first()
                                
                                if manager and manager.id != document.owner_id:
                                    self.create_notification(
                                        user_id=manager.id,
                                        notification_type=notif_type,
                                        title=f"[Escalation] {title}",
                                        message=f"Escalated from {document.owner.full_name or document.owner.username}:\n{message.strip()}",
                                        title_ar=f"[تصعيد] {title_ar}",
                                        message_ar=f"تصعيد من {document.owner.full_name_ar or document.owner.full_name or document.owner.username}:\n{message_ar.strip()}",
                                        document_id=document.id,
                                        priority=priority
                                    )
            
            db.commit()
            logger.info(f"Created {notifications_created} notifications")
            return notifications_created
            
        except Exception as e:
            logger.error(f"Error processing notifications: {str(e)}")
            db.rollback()
            raise
        finally:
            if not self.db:
                db.close()
    
    def get_user_notifications(
        self,
        user_id: int,
        page: int = 1,
        size: int = 20,
        unread_only: bool = False
    ) -> tuple:
        """Get notifications for a user."""
        db = self._get_db()
        
        query = db.query(Notification).filter(Notification.user_id == user_id)
        
        if unread_only:
            query = query.filter(Notification.is_read == False)
        
        total = query.count()
        unread_count = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False
        ).count()
        
        notifications = query.order_by(
            Notification.created_at.desc()
        ).offset((page - 1) * size).limit(size).all()
        
        return notifications, total, unread_count
    
    def mark_as_read(self, notification_ids: List[int], user_id: int):
        """Mark notifications as read."""
        db = self._get_db()
        
        db.query(Notification).filter(
            Notification.id.in_(notification_ids),
            Notification.user_id == user_id
        ).update({
            "is_read": True,
            "read_at": datetime.utcnow()
        }, synchronize_session=False)
        
        db.commit()
    
    def mark_all_as_read(self, user_id: int):
        """Mark all notifications as read for a user."""
        db = self._get_db()
        
        db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False
        ).update({
            "is_read": True,
            "read_at": datetime.utcnow()
        }, synchronize_session=False)
        
        db.commit()
