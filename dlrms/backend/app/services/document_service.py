"""
Document Service
Core business logic for document management
"""
from datetime import date, datetime
from typing import List, Optional, Tuple, Any, Dict
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_, func
import math

from app.models import (
    Document, DocumentType, FieldDefinition, FieldValue, DateEvent,
    DocumentStatus, Attachment, User
)
from app.schemas import (
    DocumentCreate, DocumentUpdate, DocumentResponse, DocumentListItem,
    DocumentRenewRequest, FieldValueInput, DateEventInput,
    SearchFilters
)
from app.services.audit_service import AuditService


class DocumentService:
    """Service for document management."""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
    
    def create_document(
        self, 
        data: DocumentCreate, 
        user_id: int,
        ip_address: Optional[str] = None
    ) -> Document:
        """Create a new document with field values and date events."""
        # Create base document
        document = Document(
            document_type_id=data.document_type_id,
            document_number=data.document_number,
            related_entity=data.related_entity,
            related_entity_ar=data.related_entity_ar,
            issuing_authority=data.issuing_authority,
            issuing_authority_ar=data.issuing_authority_ar,
            owner_id=data.owner_id,
            tags=data.tags,
            confidentiality=data.confidentiality,
            source=data.source,
            reference_link=data.reference_link,
            qr_value=data.qr_value,
            notes=data.notes,
            notes_ar=data.notes_ar,
            created_by=user_id
        )
        self.db.add(document)
        self.db.flush()  # Get document ID
        
        # Add field values
        for fv in data.field_values:
            self._add_field_value(document.id, fv)
        
        # Add date events and track primary expiry
        primary_expiry = None
        for de in data.date_events:
            date_event = self._add_date_event(document.id, de)
            if de.is_primary_expiry:
                primary_expiry = date_event.event_date
        
        # Update cached status fields
        document.primary_expiry_date = primary_expiry
        document.days_until_expiry = (primary_expiry - date.today()).days if primary_expiry else None
        document.status = document.calculate_status()
        
        self.db.commit()
        self.db.refresh(document)
        
        # Audit log
        self.audit_service.log_action(
            user_id=user_id,
            action="create",
            entity_type="document",
            entity_id=document.id,
            entity_name=document.document_number or f"Document #{document.id}",
            new_values={"document_type_id": document.document_type_id, "document_number": document.document_number},
            ip_address=ip_address
        )
        
        return document
    
    def _add_field_value(self, document_id: int, fv: FieldValueInput) -> FieldValue:
        """Add a field value to a document."""
        field_def = self.db.query(FieldDefinition).get(fv.field_definition_id)
        if not field_def:
            raise ValueError(f"Field definition {fv.field_definition_id} not found")
        
        field_value = FieldValue(
            document_id=document_id,
            field_definition_id=fv.field_definition_id
        )
        
        # Store value in appropriate column based on type
        if field_def.field_type.value in ["text", "textarea", "email", "phone", "url"]:
            field_value.value_text = str(fv.value) if fv.value else None
        elif field_def.field_type.value == "number":
            field_value.value_number = float(fv.value) if fv.value else None
        elif field_def.field_type.value == "date":
            if isinstance(fv.value, str):
                field_value.value_date = datetime.strptime(fv.value, "%Y-%m-%d").date()
            else:
                field_value.value_date = fv.value
        elif field_def.field_type.value == "boolean":
            field_value.value_bool = bool(fv.value)
        elif field_def.field_type.value in ["dropdown", "multi_select"]:
            field_value.value_json = fv.value
        
        self.db.add(field_value)
        return field_value
    
    def _add_date_event(self, document_id: int, de: DateEventInput) -> DateEvent:
        """Add a date event to a document."""
        date_event = DateEvent(
            document_id=document_id,
            event_key=de.event_key,
            label_en=de.label_en,
            label_ar=de.label_ar,
            event_date=de.event_date,
            is_primary_expiry=de.is_primary_expiry,
            notify_rules=de.notify_rules,
            notifications_enabled=de.notifications_enabled
        )
        self.db.add(date_event)
        return date_event
    
    def get_document(self, document_id: int) -> Optional[Document]:
        """Get a document by ID with all related data."""
        return self.db.query(Document).options(
            joinedload(Document.document_type),
            joinedload(Document.owner),
            joinedload(Document.field_values).joinedload(FieldValue.field_definition),
            joinedload(Document.date_events),
            joinedload(Document.attachments)
        ).filter(Document.id == document_id).first()
    
    def update_document(
        self,
        document_id: int,
        data: DocumentUpdate,
        user_id: int,
        ip_address: Optional[str] = None
    ) -> Optional[Document]:
        """Update a document."""
        document = self.db.query(Document).get(document_id)
        if not document:
            return None
        
        old_values = {
            "document_number": document.document_number,
            "related_entity": document.related_entity,
            "owner_id": document.owner_id,
            "tags": document.tags
        }
        
        # Update base fields
        update_data = data.model_dump(exclude_unset=True, exclude={"field_values", "date_events"})
        for key, value in update_data.items():
            setattr(document, key, value)
        
        # Update field values if provided
        if data.field_values is not None:
            # Delete existing values
            self.db.query(FieldValue).filter(FieldValue.document_id == document_id).delete()
            # Add new values
            for fv in data.field_values:
                self._add_field_value(document_id, fv)
        
        # Update date events if provided
        if data.date_events is not None:
            # Delete existing events
            self.db.query(DateEvent).filter(DateEvent.document_id == document_id).delete()
            # Add new events
            primary_expiry = None
            for de in data.date_events:
                date_event = self._add_date_event(document_id, de)
                if de.is_primary_expiry:
                    primary_expiry = date_event.event_date
            
            document.primary_expiry_date = primary_expiry
            document.days_until_expiry = (primary_expiry - date.today()).days if primary_expiry else None
            document.status = document.calculate_status()
        
        document.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(document)
        
        # Audit log
        self.audit_service.log_action(
            user_id=user_id,
            action="update",
            entity_type="document",
            entity_id=document.id,
            entity_name=document.document_number or f"Document #{document.id}",
            old_values=old_values,
            new_values=update_data,
            ip_address=ip_address
        )
        
        return document
    
    def delete_document(
        self,
        document_id: int,
        user_id: int,
        ip_address: Optional[str] = None
    ) -> bool:
        """Delete a document."""
        document = self.db.query(Document).get(document_id)
        if not document:
            return False
        
        doc_number = document.document_number
        
        self.db.delete(document)
        self.db.commit()
        
        # Audit log
        self.audit_service.log_action(
            user_id=user_id,
            action="delete",
            entity_type="document",
            entity_id=document_id,
            entity_name=doc_number or f"Document #{document_id}",
            ip_address=ip_address
        )
        
        return True
    
    def renew_document(
        self,
        document_id: int,
        data: DocumentRenewRequest,
        user_id: int,
        ip_address: Optional[str] = None
    ) -> Tuple[Document, Document]:
        """
        Renew a document:
        1. Archive the current document
        2. Create a new version with updated dates
        3. Link them together
        """
        original = self.get_document(document_id)
        if not original:
            raise ValueError("Document not found")
        
        # Archive original
        original.is_archived = True
        original.status = DocumentStatus.ARCHIVED
        
        # Create new document based on original
        new_doc = Document(
            document_type_id=original.document_type_id,
            document_number=data.new_document_number or original.document_number,
            related_entity=original.related_entity,
            related_entity_ar=original.related_entity_ar,
            issuing_authority=original.issuing_authority,
            issuing_authority_ar=original.issuing_authority_ar,
            owner_id=original.owner_id,
            tags=original.tags,
            confidentiality=original.confidentiality,
            source=original.source,
            reference_link=original.reference_link,
            qr_value=original.qr_value,
            notes=data.notes or original.notes,
            notes_ar=original.notes_ar,
            created_by=user_id,
            previous_version_id=original.id,
            renewal_count=original.renewal_count + 1
        )
        self.db.add(new_doc)
        self.db.flush()
        
        # Copy field values
        for fv in original.field_values:
            new_fv = FieldValue(
                document_id=new_doc.id,
                field_definition_id=fv.field_definition_id,
                value_text=fv.value_text,
                value_number=fv.value_number,
                value_date=fv.value_date,
                value_bool=fv.value_bool,
                value_json=fv.value_json
            )
            self.db.add(new_fv)
        
        # Copy and update date events
        for de in original.date_events:
            new_de = DateEvent(
                document_id=new_doc.id,
                event_key=de.event_key,
                label_en=de.label_en,
                label_ar=de.label_ar,
                is_primary_expiry=de.is_primary_expiry,
                notify_rules=de.notify_rules,
                notifications_enabled=de.notifications_enabled,
                # Update dates based on event key
                event_date=data.new_issue_date if "issue" in de.event_key else (
                    data.new_expiry_date if de.is_primary_expiry or "expiry" in de.event_key or "end" in de.event_key
                    else de.event_date
                )
            )
            self.db.add(new_de)
            
            if new_de.is_primary_expiry:
                new_doc.primary_expiry_date = new_de.event_date
        
        # Update status
        new_doc.days_until_expiry = (new_doc.primary_expiry_date - date.today()).days if new_doc.primary_expiry_date else None
        new_doc.status = new_doc.calculate_status()
        
        self.db.commit()
        self.db.refresh(original)
        self.db.refresh(new_doc)
        
        # Audit log
        self.audit_service.log_action(
            user_id=user_id,
            action="renew",
            entity_type="document",
            entity_id=new_doc.id,
            entity_name=new_doc.document_number or f"Document #{new_doc.id}",
            old_values={"previous_version_id": original.id},
            new_values={"new_expiry_date": str(data.new_expiry_date)},
            ip_address=ip_address
        )
        
        return original, new_doc
    
    def search_documents(
        self,
        filters: SearchFilters,
        page: int = 1,
        size: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Document], int]:
        """Search and filter documents."""
        query = self.db.query(Document).options(
            joinedload(Document.document_type),
            joinedload(Document.owner)
        )
        
        # Apply filters
        if filters.query:
            search_term = f"%{filters.query}%"
            query = query.filter(or_(
                Document.document_number.ilike(search_term),
                Document.related_entity.ilike(search_term),
                Document.related_entity_ar.ilike(search_term),
                Document.notes.ilike(search_term)
            ))
        
        if filters.document_type_ids:
            query = query.filter(Document.document_type_id.in_(filters.document_type_ids))
        
        if filters.status:
            query = query.filter(Document.status.in_(filters.status))
        
        if filters.owner_ids:
            query = query.filter(Document.owner_id.in_(filters.owner_ids))
        
        if filters.tags:
            query = query.filter(Document.tags.overlap(filters.tags))
        
        if filters.expiry_from:
            query = query.filter(Document.primary_expiry_date >= filters.expiry_from)
        
        if filters.expiry_to:
            query = query.filter(Document.primary_expiry_date <= filters.expiry_to)
        
        if filters.expiring_in_days:
            target_date = date.today()
            from datetime import timedelta
            end_date = target_date + timedelta(days=filters.expiring_in_days)
            query = query.filter(and_(
                Document.primary_expiry_date >= target_date,
                Document.primary_expiry_date <= end_date
            ))
        
        if filters.confidentiality:
            query = query.filter(Document.confidentiality.in_(filters.confidentiality))
        
        if filters.issuing_authority:
            query = query.filter(Document.issuing_authority.ilike(f"%{filters.issuing_authority}%"))
        
        # Archive filter
        query = query.filter(Document.is_archived == filters.is_archived)
        
        # Get total count
        total = query.count()
        
        # Apply sorting
        sort_column = getattr(Document, sort_by, Document.created_at)
        if sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())
        
        # Apply pagination
        offset = (page - 1) * size
        documents = query.offset(offset).limit(size).all()
        
        return documents, total
    
    def update_all_statuses(self) -> int:
        """
        Update status for all documents.
        Called by scheduled job.
        Returns count of updated documents.
        """
        documents = self.db.query(Document).filter(Document.is_archived == False).all()
        updated = 0
        
        for doc in documents:
            old_status = doc.status
            
            # Update days until expiry
            if doc.primary_expiry_date:
                doc.days_until_expiry = (doc.primary_expiry_date - date.today()).days
            
            # Calculate new status
            new_status = doc.calculate_status()
            
            if old_status != new_status:
                doc.status = new_status
                updated += 1
        
        self.db.commit()
        return updated
    
    def get_expiring_documents(self, days: int) -> List[Document]:
        """Get documents expiring within specified days."""
        from datetime import timedelta
        target_date = date.today() + timedelta(days=days)
        
        return self.db.query(Document).filter(
            Document.is_archived == False,
            Document.primary_expiry_date <= target_date,
            Document.primary_expiry_date >= date.today()
        ).all()
