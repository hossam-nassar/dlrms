"""
Audit Service
Handles audit logging for compliance
"""
from datetime import datetime
from typing import Optional, Any, Dict, List
from sqlalchemy.orm import Session

from app.models import AuditLog, AuditAction


class AuditService:
    """Service for audit logging."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_action(
        self,
        user_id: Optional[int],
        action: str,
        entity_type: str,
        entity_id: Optional[int] = None,
        entity_name: Optional[str] = None,
        description: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_path: Optional[str] = None,
        request_method: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> AuditLog:
        """Create an audit log entry."""
        # Calculate diff
        diff = None
        if old_values and new_values:
            diff = {}
            all_keys = set(old_values.keys()) | set(new_values.keys())
            for key in all_keys:
                old_val = old_values.get(key)
                new_val = new_values.get(key)
                if old_val != new_val:
                    diff[key] = {"old": old_val, "new": new_val}
        
        audit_log = AuditLog(
            user_id=user_id,
            user_email=user_email,
            action=AuditAction(action) if action in [e.value for e in AuditAction] else AuditAction.UPDATE,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            description=description,
            old_values=old_values,
            new_values=new_values,
            diff=diff,
            ip_address=ip_address,
            user_agent=user_agent,
            request_path=request_path,
            request_method=request_method
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def get_logs(
        self,
        page: int = 1,
        size: int = 50,
        user_id: Optional[int] = None,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> tuple:
        """Get audit logs with filters."""
        query = self.db.query(AuditLog)
        
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        
        if action:
            query = query.filter(AuditLog.action == action)
        
        if entity_type:
            query = query.filter(AuditLog.entity_type == entity_type)
        
        if entity_id:
            query = query.filter(AuditLog.entity_id == entity_id)
        
        if from_date:
            query = query.filter(AuditLog.created_at >= from_date)
        
        if to_date:
            query = query.filter(AuditLog.created_at <= to_date)
        
        total = query.count()
        
        logs = query.order_by(
            AuditLog.created_at.desc()
        ).offset((page - 1) * size).limit(size).all()
        
        return logs, total
    
    def get_entity_history(
        self,
        entity_type: str,
        entity_id: int
    ) -> List[AuditLog]:
        """Get full history for an entity."""
        return self.db.query(AuditLog).filter(
            AuditLog.entity_type == entity_type,
            AuditLog.entity_id == entity_id
        ).order_by(AuditLog.created_at.desc()).all()
