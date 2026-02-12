"""
Security Utilities - JWT, Password Hashing, RBAC
"""
from datetime import datetime, timedelta
from typing import Optional, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status

from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate password hash."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Create JWT refresh token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Role-Based Access Control
class Permission:
    """Permission constants."""
    # Document permissions
    DOC_CREATE = "document:create"
    DOC_READ = "document:read"
    DOC_UPDATE = "document:update"
    DOC_DELETE = "document:delete"
    DOC_RENEW = "document:renew"
    
    # Document type permissions
    DOCTYPE_MANAGE = "doctype:manage"
    
    # User management
    USER_MANAGE = "user:manage"
    
    # Audit log
    AUDIT_VIEW = "audit:view"
    
    # Notifications
    NOTIF_MANAGE = "notification:manage"
    
    # Admin
    ADMIN_ALL = "admin:all"


# Role definitions with permissions
ROLE_PERMISSIONS = {
    "admin": [
        Permission.ADMIN_ALL,
        Permission.DOC_CREATE, Permission.DOC_READ, Permission.DOC_UPDATE, 
        Permission.DOC_DELETE, Permission.DOC_RENEW,
        Permission.DOCTYPE_MANAGE,
        Permission.USER_MANAGE,
        Permission.AUDIT_VIEW,
        Permission.NOTIF_MANAGE,
    ],
    "manager": [
        Permission.DOC_CREATE, Permission.DOC_READ, Permission.DOC_UPDATE,
        Permission.DOC_RENEW,
        Permission.DOCTYPE_MANAGE,
        Permission.AUDIT_VIEW,
        Permission.NOTIF_MANAGE,
    ],
    "staff": [
        Permission.DOC_CREATE, Permission.DOC_READ, Permission.DOC_UPDATE,
        Permission.DOC_RENEW,
    ],
    "viewer": [
        Permission.DOC_READ,
    ],
}


def check_permission(user_role: str, required_permission: str) -> bool:
    """Check if a role has a specific permission."""
    if user_role not in ROLE_PERMISSIONS:
        return False
    
    user_perms = ROLE_PERMISSIONS[user_role]
    
    # Admin has all permissions
    if Permission.ADMIN_ALL in user_perms:
        return True
    
    return required_permission in user_perms
