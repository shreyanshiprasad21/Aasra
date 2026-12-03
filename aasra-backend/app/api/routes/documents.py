"""Document upload and retrieval routes.
Every document access is audit-logged. Accepts PDF, JPG, PNG only."""
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.case import Case
from app.models.document import Document
from app.models.audit_log import AuditLog
from app.schemas.document import DocumentResponse
from app.api.routes.auth import get_current_user
from app.services.ocr_service import extract_text_from_bytes
from app.services.storage_service import StorageError, store_document

logger = logging.getLogger(__name__)
router = APIRouter(tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


def _audit_log(db: Session, user_id: str, action: str, resource_type: str, resource_id: str, details: str | None = None):
    """Write a lightweight audit log entry."""
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
    )
    db.add(log)


@router.post("/api/cases/{case_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    case_id: str,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload an evidence document (PDF, JPG, PNG only). Access is audit-logged."""
    # Verify case ownership
    case = db.query(Case).filter(Case.id == case_id, Case.user_id == current_user.id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")

    # Validate file type
    content_type = file.content_type
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{content_type}' not allowed. Accepted: PDF, JPG, PNG",
        )

    # Extract text before storing the original document in private durable storage.
    ext = ALLOWED_TYPES[content_type]
    content = await file.read()
    extracted_text = extract_text_from_bytes(content, ext)
    try:
        file_url = store_document(content, ext, content_type)
    except StorageError as error:
        logger.exception("Document storage failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )

    # Create document record
    doc = Document(
        case_id=case_id,
        document_type=document_type,
        file_url=file_url,
        uploaded_by=current_user.id,
        extracted_text=extracted_text or None,
        verification_status="analyzed" if extracted_text else "ocr_pending",
    )
    db.add(doc)
    db.flush()

    # Audit log
    _audit_log(db, str(current_user.id), "document_upload", "document", str(doc.id), f"type={document_type}")

    db.commit()
    db.refresh(doc)

    logger.info("Document uploaded: %s (type=%s, case=%s)", doc.id, document_type, case_id)
    return doc


@router.get("/api/cases/{case_id}/documents", response_model=List[DocumentResponse])
def list_documents(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all documents for a case."""
    case = db.query(Case).filter(Case.id == case_id, Case.user_id == current_user.id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")

    docs = db.query(Document).filter(Document.case_id == case_id).all()

    # Audit log each access
    for doc in docs:
        _audit_log(db, str(current_user.id), "document_access", "document", str(doc.id))
    db.commit()

    return docs


@router.get("/api/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific document. Access is audit-logged."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Verify case ownership
    case = db.query(Case).filter(Case.id == doc.case_id, Case.user_id == current_user.id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    _audit_log(db, str(current_user.id), "document_access", "document", str(doc.id))
    db.commit()

    return doc
