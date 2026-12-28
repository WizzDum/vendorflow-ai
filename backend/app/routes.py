from datetime import datetime, timezone
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy import select

from .db import UPLOADS, Session
from .models import (
    Application,
    AuditEvent,
    Document,
    DocumentExtraction,
)
from .schemas import Submission, ReviewAction
from .pipeline.extraction import extract_pdf, extract_image
from .risk import assess_risk
from .approval import approval_requirements


router = APIRouter(prefix="/api")

MAX_BYTES = 5 * 1024 * 1024

TYPES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def read_upload(doc_type, f):
    """Return (bytes, extension, MIME, original name) or raise 400."""
    name = Path(f.filename).name[:200]
    ext = Path(name).suffix.lower()

    if ext not in TYPES:
        raise HTTPException(
            400,
            f"{doc_type}: only PDF, JPG or PNG files are accepted",
        )

    mime, magic = TYPES[ext]
    body = f.file.read(MAX_BYTES + 1)

    if not body or len(body) > MAX_BYTES:
        raise HTTPException(
            400,
            f"{doc_type}: file is empty or larger than 5 MB",
        )

    if f.content_type != mime or not body.startswith(magic):
        raise HTTPException(
            400,
            f"{doc_type}: file content does not match its {ext} extension",
        )

    return body, ext, mime, name


def mask(value):
    """Hide all but the last four characters."""
    if not value:
        return ""
    if len(value) <= 4:
        return "X" * len(value)
    return "X" * (len(value) - 4) + value[-4:]


def safe_extraction(path, extension):
    """Run extraction without allowing an OCR failure to block submission."""
    try:
        if extension == ".pdf":
            return extract_pdf(path)

        return extract_image(path)

    except Exception:
        return {
            "status": "PROCESSING_ERROR",
            "extraction_method": None,
            "page_count": 0,
            "character_count": 0,
            "fields": {
                "PAN": [],
                "GSTIN": [],
                "CIN": [],
                "IFSC": [],
            },
            "warnings": [
                "Document processing encountered an unexpected error. "
                "Manual review is required."
            ],
        }


def summary(a, verification=None, risk_assessment=None):
    if verification is None:
        verification = compare_identifiers(a)

    if risk_assessment is None:
        risk_assessment = assess_risk(verification, a.documents)

    statuses = [item["status"] for item in verification.values()]

    if any(status == "MISMATCH" for status in statuses):
        verification_status = "MISMATCH"
    elif statuses and all(status == "MATCH" for status in statuses):
        verification_status = "ALL_MATCH"
    else:
        verification_status = "NEEDS_REVIEW"

    return {
        "id": a.id,
        "legal_name": a.legal_name,
        "status": a.status,
        "created_at": a.created_at,
        "document_count": len(a.documents),
        "verification_status": verification_status,
        "reviewer_name": a.reviewer_name,
        "review_remarks": a.review_remarks,
        "review_started_at": a.review_started_at,
        "reviewed_at": a.reviewed_at,
        "risk_score": risk_assessment["score"],
        "risk_level": risk_assessment["level"],
        "risk_manual_review_required": risk_assessment["manual_review_required"],
        "processing_seconds": None,
    }



IDENTIFIER_FIELDS = {
    "PAN": ("pan", "PAN"),
    "GSTIN": ("gstin", "GSTIN"),
    "CIN": ("registration_number", "CIN"),
    "IFSC": ("ifsc", "IFSC"),
}


def compare_identifiers(a):
    """
    Compare submitted form identifiers with raw extracted candidates.

    Raw values are used only inside the backend.
    Only masked values are returned by this function.
    """
    results = {}

    for identifier, (form_key, extraction_key) in IDENTIFIER_FIELDS.items():
        submitted = str(
            (a.data or {}).get(form_key) or ""
        ).strip().upper()

        # Collect unique candidates across every uploaded document.
        candidates = set()

        for document in a.documents:
            extraction = document.extraction

            if not extraction:
                continue

            values = (extraction.fields or {}).get(extraction_key, [])

            for value in values:
                normalized = "".join(str(value).split()).upper()

                if normalized:
                    candidates.add(normalized)

        if not submitted:
            status = "NOT_PROVIDED"
        elif not candidates:
            status = "NOT_FOUND"
        elif len(candidates) > 1:
            status = "AMBIGUOUS"
        else:
            candidate = next(iter(candidates))
            submitted_normalized = "".join(submitted.split())

            status = (
                "MATCH"
                if submitted_normalized == candidate
                else "MISMATCH"
            )

        results[identifier] = {
            "status": status,
            "submitted": mask(submitted),
            "candidates": [
                mask(value) for value in sorted(candidates)
            ],
            "candidate_count": len(candidates),
        }

    return results


def detail(a):
    data = dict(a.data)

    for key in (
        "pan",
        "gstin",
        "registration_number",
        "ifsc",
        "account_number",
    ):
        data[key] = mask(data.get(key, ""))

    documents = []

    for d in a.documents:
        extraction = d.extraction

        extraction_data = None

        if extraction:
            # Keep the original extracted values in the database.
            # Only masked candidates are returned through this API.
            masked_fields = {
                field: [mask(value) for value in values]
                for field, values in (extraction.fields or {}).items()
            }

            extraction_data = {
                "status": extraction.status,
                "extraction_method": extraction.extraction_method,
                "page_count": extraction.page_count,
                "character_count": extraction.character_count,
                "fields": masked_fields,
                "warnings": extraction.warnings or [],
                "processed_at": extraction.processed_at,
            }

        documents.append({
            "id": d.id,
            "doc_type": d.doc_type,
            "name": d.original_name,
            "mime": d.mime,
            "size": d.size,
            "extraction": extraction_data,
        })

    verification = compare_identifiers(a)
    risk_assessment = assess_risk(verification, a.documents)

    return {
        **summary(a, verification, risk_assessment),
        "data": data,
        "verification": verification,
        "risk_assessment": risk_assessment,
        "approval": approval_requirements(verification, a.documents),
        "review": {
            "reviewer_name": a.reviewer_name,
            "review_remarks": a.review_remarks,
            "review_started_at": a.review_started_at,
            "reviewed_at": a.reviewed_at,
        },
        "documents": documents,
        "audit": [
            {"action": e.action, "at": e.at}
            for e in a.events
        ],
    }


@router.post("/applications", status_code=201)
def create(
    data: str = Form(...),
    registration: UploadFile | None = File(None),
    tax: UploadFile | None = File(None),
    bank: UploadFile | None = File(None),
    other: UploadFile | None = File(None),
):
    try:
        form = Submission.model_validate_json(data)
    except ValidationError as e:
        fields = ", ".join(
            str(x["loc"][0]) if x["loc"] else "data"
            for x in e.errors()
        )
        raise HTTPException(422, f"Check these fields: {fields}")

    given = {
        "registration": registration,
        "tax": tax,
        "bank": bank,
        "other": other,
    }

    # Validate all uploaded files before writing any of them.
    files = {
        k: read_upload(k, f)
        for k, f in given.items()
        if f and f.filename
    }

    app_id = f"VF-{uuid.uuid4().hex[:12].upper()}"
    folder = UPLOADS / app_id

    try:
        folder.mkdir()

        record = Application(
            id=app_id,
            legal_name=form.legal_name,
            data=form.model_dump(),
        )

        for doc_type, (body, ext, mime, name) in files.items():
            doc_id = uuid.uuid4().hex
            stored_name = f"{doc_id}{ext}"
            stored_path = folder / stored_name

            stored_path.write_bytes(body)

            # Extract identifiers immediately after saving the file.
            result = safe_extraction(stored_path, ext)

            document = Document(
                id=doc_id,
                doc_type=doc_type,
                original_name=name,
                stored_name=stored_name,
                mime=mime,
                size=len(body),
            )

            document.extraction = DocumentExtraction(
                status=result["status"],
                extraction_method=result.get("extraction_method"),
                page_count=result.get("page_count", 0),
                character_count=result.get("character_count", 0),
                fields=result.get("fields", {}),
                warnings=result.get("warnings", []),
            )

            record.documents.append(document)

        record.events.append(
            AuditEvent(
                action=(
                    f"Submitted with {len(files)} document(s); "
                    "document extraction attempted"
                )
            )
        )

        with Session.begin() as s:
            s.add(record)

    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(
            500,
            "The application was not saved. Please try again.",
        )

    with Session() as s:
        return detail(s.get(Application, app_id))


@router.get("/applications")
def list_applications():
    with Session() as s:
        return [
            summary(a)
            for a in s.scalars(
                select(Application).order_by(
                    Application.created_at.desc()
                )
            )
        ]


@router.get("/applications/{app_id}")
def get_application(app_id: str):
    with Session() as s:
        a = s.get(Application, app_id)

        if not a:
            raise HTTPException(404, "Application not found")

        return detail(a)




@router.post("/applications/{app_id}/review")
def review_application(app_id: str, payload: ReviewAction):
    action = payload.action.upper()
    reviewer = payload.reviewer_name.strip()
    remarks = payload.remarks.strip()

    allowed_actions = {
        "START_REVIEW",
        "REQUEST_INFO",
        "APPROVE",
        "REJECT",
    }

    if action not in allowed_actions:
        raise HTTPException(422, "Invalid review action.")

    if action in {"REQUEST_INFO", "APPROVE", "REJECT"} and not remarks:
        raise HTTPException(
            422,
            "Remarks are required for this action."
        )

    now = datetime.now(timezone.utc).isoformat()

    with Session.begin() as s:
        a = s.get(Application, app_id)

        if not a:
            raise HTTPException(404, "Application not found.")

        if action == "START_REVIEW":
            if a.status not in {"SUBMITTED", "MORE_INFO_REQUIRED"}:
                raise HTTPException(
                    409,
                    "Review can only start for submitted applications or applications with additional information supplied."
                )

            a.status = "UNDER_REVIEW"
            if not a.review_started_at:
                a.review_started_at = now

            audit_text = f"Review started by {reviewer}"

        elif action == "REQUEST_INFO":
            if a.status != "UNDER_REVIEW":
                raise HTTPException(
                    409,
                    "Additional information can only be requested during review."
                )

            a.status = "MORE_INFO_REQUIRED"
            audit_text = f"Additional information requested by {reviewer}: {remarks}"

        elif action in {"APPROVE", "REJECT"}:
            if a.status != "UNDER_REVIEW":
                raise HTTPException(
                    409,
                    "A decision can only be made while an application is under review."
                )

            if action == "APPROVE":
                # Recalculated from stored records; nothing from the browser is trusted
                needs = approval_requirements(compare_identifiers(a), a.documents)
                exceptions = "; ".join(needs["exceptions"])

                if needs["blockers"]:
                    message = (
                        "Approval blocked. " + "; ".join(needs["blockers"])
                        + ". Acknowledgement cannot override this. "
                        "Use Request information or Reject."
                    )
                    if exceptions:
                        message += " Also unresolved: " + exceptions + "."
                    raise HTTPException(422, message)

                if exceptions and not payload.acknowledge_exceptions:
                    raise HTTPException(
                        422,
                        "Acknowledge these unresolved exceptions before approving: "
                        + exceptions + "."
                    )

                a.status = "APPROVED"
                audit_text = (
                    f"Approved by {reviewer}; "
                    f"exceptions acknowledged: "
                    f"{exceptions or 'none'}; remarks: {remarks}"
                )
            else:
                a.status = "REJECTED"
                audit_text = f"Rejected by {reviewer}: {remarks}"

            a.reviewed_at = now

        a.reviewer_name = reviewer
        a.review_remarks = remarks

        s.add(AuditEvent(
            application_id=a.id,
            action=audit_text,
        ))

    with Session() as s:
        return detail(s.get(Application, app_id))


@router.get("/documents/{doc_id}/file")
def download(doc_id: str):
    with Session() as s:
        d = s.get(Document, doc_id)

        path = (
            UPLOADS / d.application_id / d.stored_name
            if d else None
        )

        if not path or not path.is_file():
            raise HTTPException(404, "Document not found")

        return FileResponse(
            path,
            media_type=d.mime,
            filename=d.original_name,
            headers={"X-Content-Type-Options": "nosniff"},
        )


@router.get("/dashboard")
def dashboard():
    with Session() as s:
        applications = list(s.scalars(select(Application)))

        statuses = [a.status for a in applications]

        all_match = 0
        mismatch = 0
        needs_review = 0

        for application in applications:
            results = compare_identifiers(application)
            identifier_statuses = [
                item["status"] for item in results.values()
            ]

            if identifier_statuses and all(
                status == "MATCH" for status in identifier_statuses
            ):
                all_match += 1
            elif any(status == "MISMATCH" for status in identifier_statuses):
                mismatch += 1
            else:
                needs_review += 1

        return {
            "total": len(statuses),
            **{
                k.lower(): statuses.count(k)
                for k in ("SUBMITTED", "UNDER_REVIEW", "MORE_INFO_REQUIRED", "APPROVED", "REJECTED")
            },
            "all_identifiers_match": all_match,
            "has_mismatch": mismatch,
            "needs_manual_review": needs_review,
            "approval_rate": None,
            "average_processing_seconds": None,
        }
