"""
Database Models - Attachments
File attachment management
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, 
    ForeignKey, Text, BigInteger
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Attachment(Base):
    """
    Attachment model.
    Stores file attachments for documents.
    """
    __tablename__ = "attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # File info
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(100), nullable=True)  # MIME type
    file_extension = Column(String(20), nullable=True)
    file_size = Column(BigInteger, nullable=True)  # Bytes
    
    # Description
    description = Column(Text, nullable=True)
    description_ar = Column(Text, nullable=True)
    
    # Status
    is_primary = Column(Boolean, default=False)  # Primary document image
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    document = relationship("Document", back_populates="attachments")
    
    def __repr__(self):
        return f"<Attachment {self.original_filename}>"
