"""
Attachment Management API Endpoints
File upload, download, and management for documents
"""
import os
import uuid
import shutil
from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.security import Permission
from app.api.deps import get_current_active_user, require_permission, get_client_ip
from app.models.user import User
from app.models.document import Document
from app.models.attachment import Attachment
from app.services.audit_service import AuditService

router = APIRouter()

# Allowed file types
ALLOWED_EXTENSIONS = {
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff',
    'txt', 'csv', 'zip', 'rar'
}

ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-powerpoint',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/tiff',
    'text/plain', 'text/csv',
    'application/zip', 'application/x-rar-compressed'
}


def get_file_extension(filename: str) -> str:
    """Extract file extension."""
    return filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''


def validate_file(file: UploadFile) -> None:
    """Validate file type and size."""
    # Check extension
    ext = get_file_extension(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check MIME type if available
    if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
        # Some browsers report different MIME types, so just warn
        pass


def generate_storage_path(document_id: int, filename: str) -> tuple:
    """Generate unique storage path for file."""
    ext = get_file_extension(filename)
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    
    # Organize by document ID
    relative_dir = f"documents/{document_id}"
    full_dir = os.path.join(settings.UPLOAD_DIR, relative_dir)
    
    # Create directory if needed
    os.makedirs(full_dir, exist_ok=True)
    
    relative_path = f"{relative_dir}/{unique_name}"
    full_path = os.path.join(settings.UPLOAD_DIR, relative_path)
    
    return relative_path, full_path


@router.post("/{document_id}/attachments", status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    document_id: int,
    file: UploadFile = File(...),
    description: str = Form(None),
    is_primary: bool = Form(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_EDIT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Upload a file attachment to a document.
    """
    # Verify document exists
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Validate file
    validate_file(file)
    
    # Check file size (read in chunks)
    file_size = 0
    chunk_size = 1024 * 1024  # 1MB chunks
    
    # Generate storage path
    relative_path, full_path = generate_storage_path(document_id, file.filename)
    
    try:
        # Save file
        with open(full_path, "wb") as buffer:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                file_size += len(chunk)
                
                # Check max size
                if file_size > settings.MAX_FILE_SIZE:
                    # Clean up partial file
                    if os.path.exists(full_path):
                        os.remove(full_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE // (1024*1024)}MB"
                    )
                
                buffer.write(chunk)
        
        # If setting as primary, unset other primaries
        if is_primary:
            db.query(Attachment).filter(
                Attachment.document_id == document_id,
                Attachment.is_primary == True
            ).update({"is_primary": False})
        
        # Create attachment record
        attachment = Attachment(
            document_id=document_id,
            filename=file.filename,
            file_path=relative_path,
            file_type=file.content_type or 'application/octet-stream',
            file_size=file_size,
            description=description,
            is_primary=is_primary,
            uploaded_by_id=current_user.id
        )
        db.add(attachment)
        
        # Log audit
        audit_service = AuditService(db)
        audit_service.log_action(
            user_id=current_user.id,
            action="upload",
            entity_type="attachment",
            entity_id=0,  # Will be updated after commit
            entity_name=file.filename,
            new_values={
                "document_id": document_id,
                "filename": file.filename,
                "file_size": file_size,
                "file_type": file.content_type
            },
            ip_address=client_ip
        )
        
        db.commit()
        db.refresh(attachment)
        
        return {
            "id": attachment.id,
            "filename": attachment.filename,
            "file_type": attachment.file_type,
            "file_size": attachment.file_size,
            "description": attachment.description,
            "is_primary": attachment.is_primary,
            "uploaded_at": attachment.uploaded_at.isoformat(),
            "uploaded_by_id": attachment.uploaded_by_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Clean up file on error
        if os.path.exists(full_path):
            os.remove(full_path)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )


@router.get("/{document_id}/attachments")
async def list_attachments(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW))
):
    """
    List all attachments for a document.
    """
    # Verify document exists
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    attachments = db.query(Attachment).filter(
        Attachment.document_id == document_id
    ).order_by(Attachment.is_primary.desc(), Attachment.uploaded_at.desc()).all()
    
    return [
        {
            "id": a.id,
            "filename": a.filename,
            "file_type": a.file_type,
            "file_size": a.file_size,
            "description": a.description,
            "is_primary": a.is_primary,
            "uploaded_at": a.uploaded_at.isoformat(),
            "uploaded_by_id": a.uploaded_by_id
        }
        for a in attachments
    ]


@router.get("/{document_id}/attachments/{attachment_id}/download")
async def download_attachment(
    document_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_VIEW)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Download an attachment file.
    """
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.document_id == document_id
    ).first()
    
    if not attachment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found"
        )
    
    full_path = os.path.join(settings.UPLOAD_DIR, attachment.file_path)
    
    if not os.path.exists(full_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    # Log download
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="download",
        entity_type="attachment",
        entity_id=attachment.id,
        entity_name=attachment.filename,
        ip_address=client_ip
    )
    db.commit()
    
    return FileResponse(
        path=full_path,
        filename=attachment.filename,
        media_type=attachment.file_type
    )


@router.put("/{document_id}/attachments/{attachment_id}")
async def update_attachment(
    document_id: int,
    attachment_id: int,
    description: str = Form(None),
    is_primary: bool = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_EDIT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Update attachment metadata (description, primary status).
    """
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.document_id == document_id
    ).first()
    
    if not attachment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found"
        )
    
    old_values = {
        "description": attachment.description,
        "is_primary": attachment.is_primary
    }
    
    if description is not None:
        attachment.description = description
    
    if is_primary is not None:
        if is_primary:
            # Unset other primaries
            db.query(Attachment).filter(
                Attachment.document_id == document_id,
                Attachment.id != attachment_id,
                Attachment.is_primary == True
            ).update({"is_primary": False})
        attachment.is_primary = is_primary
    
    # Log audit
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="attachment",
        entity_id=attachment.id,
        entity_name=attachment.filename,
        old_values=old_values,
        new_values={"description": attachment.description, "is_primary": attachment.is_primary},
        ip_address=client_ip
    )
    
    db.commit()
    db.refresh(attachment)
    
    return {
        "id": attachment.id,
        "filename": attachment.filename,
        "file_type": attachment.file_type,
        "file_size": attachment.file_size,
        "description": attachment.description,
        "is_primary": attachment.is_primary,
        "uploaded_at": attachment.uploaded_at.isoformat(),
        "uploaded_by_id": attachment.uploaded_by_id
    }


@router.delete("/{document_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    document_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_DELETE)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Delete an attachment and its file.
    """
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.document_id == document_id
    ).first()
    
    if not attachment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found"
        )
    
    filename = attachment.filename
    file_path = attachment.file_path
    
    # Log audit before deletion
    audit_service = AuditService(db)
    audit_service.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="attachment",
        entity_id=attachment.id,
        entity_name=filename,
        old_values={
            "document_id": document_id,
            "filename": filename,
            "file_size": attachment.file_size
        },
        ip_address=client_ip
    )
    
    # Delete from database
    db.delete(attachment)
    db.commit()
    
    # Delete file from disk
    full_path = os.path.join(settings.UPLOAD_DIR, file_path)
    if os.path.exists(full_path):
        os.remove(full_path)


@router.post("/{document_id}/attachments/bulk-upload", status_code=status.HTTP_201_CREATED)
async def bulk_upload_attachments(
    document_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DOC_EDIT)),
    client_ip: str = Depends(get_client_ip)
):
    """
    Upload multiple attachments at once.
    """
    # Verify document exists
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    if len(files) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 files per upload"
        )
    
    uploaded = []
    errors = []
    
    for file in files:
        try:
            validate_file(file)
            
            relative_path, full_path = generate_storage_path(document_id, file.filename)
            
            # Save file
            file_size = 0
            with open(full_path, "wb") as buffer:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    file_size += len(chunk)
                    if file_size > settings.MAX_FILE_SIZE:
                        if os.path.exists(full_path):
                            os.remove(full_path)
                        raise ValueError(f"File too large: {file.filename}")
                    buffer.write(chunk)
            
            attachment = Attachment(
                document_id=document_id,
                filename=file.filename,
                file_path=relative_path,
                file_type=file.content_type or 'application/octet-stream',
                file_size=file_size,
                is_primary=False,
                uploaded_by_id=current_user.id
            )
            db.add(attachment)
            uploaded.append({
                "filename": file.filename,
                "file_size": file_size
            })
            
        except Exception as e:
            errors.append({
                "filename": file.filename,
                "error": str(e)
            })
    
    if uploaded:
        # Log audit
        audit_service = AuditService(db)
        audit_service.log_action(
            user_id=current_user.id,
            action="upload",
            entity_type="attachment",
            entity_id=document_id,
            entity_name=f"Bulk upload: {len(uploaded)} files",
            new_values={"files": [f["filename"] for f in uploaded]},
            ip_address=client_ip
        )
        db.commit()
    
    return {
        "uploaded": uploaded,
        "errors": errors,
        "total_uploaded": len(uploaded),
        "total_errors": len(errors)
    }
