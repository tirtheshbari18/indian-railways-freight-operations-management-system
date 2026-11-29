import hashlib
import secrets
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.security import (
    BOOKING_ROLES,
    COMMERCIAL_PRIVILEGED_ROLES,
    OPERATIONAL_ROLES,
    UserRole,
)
from app.db.session import get_db
from app.models.consignment import Consignment
from app.models.document import DocumentMetadata
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.common import MessageResponse
from app.schemas.consignment import DocumentMetadataOut
from app.services.audit_service import record_audit_log
from app.services.reports import (
    generate_consignments_csv,
    generate_freight_summary_pdf,
    generate_wagons_csv,
)

router = APIRouter(tags=["Documents & Reports"])

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "text/plain",
    "text/csv",
    "image/png",
    "image/jpeg",
    "application/json",
}


def _scope_consignments(db: Session, user: User) -> list[Consignment]:
    query = db.query(Consignment).order_by(Consignment.booked_at.desc())
    if UserRole(user.role) == UserRole.CUSTOMER_VIEWER:
        if not user.party_id:
            return []
        query = query.filter(
            (Consignment.consignor_id == user.party_id)
            | (Consignment.consignee_id == user.party_id)
        )
    return query.all()


@router.post(
    "/consignments/{consignment_id}/documents",
    response_model=DocumentMetadataOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_consignment_document(
    consignment_id: int,
    request: Request,
    doc_type: Literal[
        "FORWARDING_NOTE",
        "RAILWAY_RECEIPT_DRAFT",
        "WEIGHBRIDGE_SLIP",
        "CUSTOMS_CLEARANCE",
        "DELIVERY_ORDER",
        "DAMAGE_MEMO",
    ] = Form(...),
    title: str = Form(..., min_length=2, max_length=160),
    visibility: Literal["COMMERCIAL", "OPERATIONAL", "PUBLIC_PARTY"] = Form("COMMERCIAL"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*(BOOKING_ROLES | OPERATIONAL_ROLES))),
) -> DocumentMetadataOut:
    consignment = db.get(Consignment, consignment_id)
    if not consignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consignment not found.")

    settings = get_settings()
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB upload limit.",
        )

    mime_type = file.content_type or "application/octet-stream"
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported MIME type '{mime_type}'. Allowed: PDF, PNG, JPEG, TXT, CSV, JSON.",
        )

    safe_name = Path(file.filename or "attachment.bin").name
    storage_name = f"{consignment.rr_number}_{secrets.token_hex(6)}_{safe_name}"
    target_path = settings.upload_path / storage_name
    target_path.write_bytes(content)
    checksum = hashlib.sha256(content).hexdigest()

    doc = DocumentMetadata(
        consignment_id=consignment.id,
        doc_type=doc_type,
        title=title.strip(),
        file_name=safe_name,
        stored_path=str(target_path),
        mime_type=mime_type,
        file_size_bytes=len(content),
        sha256_checksum=checksum,
        visibility=visibility,
        uploaded_by_id=current_user.id,
    )
    db.add(doc)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="DOCUMENT_UPLOADED",
        entity_type="DOCUMENT",
        entity_id=str(doc.id),
        summary=f"Uploaded {doc_type} '{safe_name}' for {consignment.rr_number}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(doc)
    return DocumentMetadataOut.model_validate(doc)


@router.get("/documents/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    doc = db.get(DocumentMetadata, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    role = UserRole(current_user.role)
    if doc.visibility == "COMMERCIAL" and role not in COMMERCIAL_PRIVILEGED_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Commercial visibility documents require Admin, Commercial Clerk, or Auditor role."
            ),
        )
    if role == UserRole.CUSTOMER_VIEWER:
        consignment = doc.consignment
        if not current_user.party_id or current_user.party_id not in (
            consignment.consignor_id,
            consignment.consignee_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to document outside your linked party.",
            )

    file_path = Path(doc.stored_path)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored attachment file is missing from storage.",
        )
    return FileResponse(path=file_path, media_type=doc.mime_type, filename=doc.file_name)


@router.delete("/documents/{doc_id}", response_model=MessageResponse)
def delete_document(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMMERCIAL_CLERK)),
) -> MessageResponse:
    doc = db.get(DocumentMetadata, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    file_path = Path(doc.stored_path)
    if file_path.exists():
        file_path.unlink()
    record_audit_log(
        db,
        actor=current_user,
        action="DOCUMENT_DELETED",
        entity_type="DOCUMENT",
        entity_id=str(doc.id),
        summary=f"Deleted document '{doc.file_name}'",
        ip_address=request.client.host if request.client else None,
    )
    db.delete(doc)
    db.commit()
    return MessageResponse(message="Document deleted.")


@router.get("/reports/consignments.csv")
def export_consignments_csv(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    consignments = _scope_consignments(db, current_user)
    csv_body = generate_consignments_csv(consignments, current_user)
    record_audit_log(
        db,
        actor=current_user,
        action="REPORT_CSV_EXPORTED",
        entity_type="REPORT",
        entity_id="consignments.csv",
        summary=f"Exported consignments CSV ({len(consignments)} rows)",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="foms_demo_consignments.csv"'},
    )


@router.get("/reports/wagons.csv")
def export_wagons_csv(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.OPERATIONS_CONTROLLER,
            UserRole.YARD_MASTER,
            UserRole.COMMERCIAL_CLERK,
            UserRole.AUDITOR,
        )
    ),
) -> Response:
    wagons = db.query(Wagon).order_by(Wagon.wagon_number.asc()).all()
    csv_body = generate_wagons_csv(wagons)
    record_audit_log(
        db,
        actor=current_user,
        action="REPORT_WAGONS_CSV",
        entity_type="REPORT",
        entity_id="wagons.csv",
        summary=f"Exported wagons CSV ({len(wagons)} rows)",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="foms_demo_wagons.csv"'},
    )


@router.get("/reports/freight-summary.pdf")
def export_freight_summary_pdf(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    consignments = _scope_consignments(db, current_user)
    pdf_bytes = generate_freight_summary_pdf(consignments, current_user)
    record_audit_log(
        db,
        actor=current_user,
        action="REPORT_PDF_EXPORTED",
        entity_type="REPORT",
        entity_id="freight-summary.pdf",
        summary=f"Generated PDF summary report ({len(consignments)} rows)",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="foms_demo_freight_summary.pdf"'},
    )
