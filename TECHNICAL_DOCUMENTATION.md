# VendorFlow AI — Technical Documentation

## 1. Architecture

Frontend:
- React 18 with JavaScript.
- Vite development server.
- Hand-written hash-based navigation.
- Shared API helper in `frontend/src/api.js`.

Backend:
- FastAPI application in `backend/app/main.py`.
- Routes in `backend/app/routes.py`.
- Pydantic request schemas in `backend/app/schemas.py`.
- SQLAlchemy models and database setup in `backend/app/models.py` and `backend/app/db.py`.
- Extraction pipeline in `backend/app/pipeline/extraction.py`.
- Risk logic in `backend/app/risk.py`.

Persistence:
- SQLite database.
- SQLAlchemy ORM.
- Foreign-key enforcement enabled for SQLite connections.
- Data directory defaults to `backend/data`, configurable using VENDORFLOW_DATA.
- Uploaded files are stored below `backend/data/uploads/<application_id>/`.

## 2. Main API endpoints

- `GET /api/health` — health response.
- `POST /api/applications` — multipart vendor submission. The `data` field contains JSON; optional files are supplied as `registration`, `tax`, `bank` and `other`.
- `GET /api/applications` — application summaries.
- `GET /api/applications/{app_id}` — application detail, verification, risk assessment, documents and audit events.
- `POST /api/applications/{app_id}/review` — reviewer workflow action.
- `GET /api/documents/{doc_id}/file` — document download.
- `GET /api/dashboard` — dashboard counts and identifier comparison summary.

## 3. Upload handling

Allowed extensions:
- PDF
- PNG
- JPG/JPEG

Each file is limited to 5 MB. The implementation checks the extension, supplied MIME type and leading file-signature bytes. All supplied files are validated before application storage begins.

Stored filenames are generated UUIDs rather than user-supplied names. The original filename is retained as metadata for display/download.

These checks reduce common accidental or trivial upload errors; they do not constitute comprehensive file validation or malware protection.

## 4. Extraction pipeline

PDF:
1. Attempt selectable-text extraction using pdfplumber.
2. If no selectable text is available, render pages using pypdfium2.
3. Run Tesseract OCR on rendered pages.
4. Search extracted text for identifier patterns.

Images:
1. Open and convert the image using PIL.
2. Run Tesseract OCR.
3. Search the OCR text for identifier patterns.

Identifier patterns:
- PAN
- GSTIN
- CIN
- IFSC

The extractor returns candidate values, processing status, method, page/character counts and warnings. Pattern matching checks format, not government registration or authenticity.

OCR quality depends on scan resolution, orientation, contrast, document layout and image quality. The pipeline does not silently autocorrect ambiguous characters.

## 5. Identifier comparison and privacy

Submitted identifiers are compared with extracted candidates. Comparison outcomes include match, mismatch, ambiguity and cases requiring review.

Sensitive identifiers and extracted candidates are masked in the API detail response. Original extracted values remain stored in the database for backend comparison.

Candidate aggregation across documents does not prove that a particular document is authoritative for a particular field.

## 6. Risk assessment

The risk engine is implemented in `backend/app/risk.py`.

Current scoring rules:
- MISMATCH: +35 points.
- AMBIGUOUS: +20 points.
- NOT_FOUND and NOT_PROVIDED: no points; surfaced as evidence gaps.
- Processing failures and missing expected documents: evidence gaps.
- Score is capped at 100.

Risk bands:
- 0–19: LOW
- 20–39: MEDIUM
- 40–69: HIGH
- 70–100: CRITICAL

The score is an explainable preliminary review-prioritisation indicator. It is not a probability, a validated fraud prediction or a creditworthiness assessment. A LOW score does not mean verified or safe. Evidence gaps can still require manual review.

## 7. Human review

The review endpoint supports:
- START_REVIEW
- REQUEST_INFO
- APPROVE
- REJECT

Review actions update application status and reviewer-related fields and create audit events. Approval in the presence of a mismatch requires explicit acknowledgement. Approval/rejection requires remarks.

The reviewer name is entered manually; it is not authenticated identity. The audit events are application records, not tamper-proof compliance logs.

## 8. Data model

The implemented ORM includes:
- Application
- Document
- DocumentExtraction
- AuditEvent

Application records hold submitted vendor data, workflow status and reviewer fields. Documents hold metadata and stored filenames. DocumentExtraction holds extraction status, method, fields, counts and warnings. AuditEvent records actions and timestamps.

SQLAlchemy `Base.metadata.create_all` creates missing tables at startup. It does not provide versioned schema migrations.

## 9. Local development

Backend:

    cd ~/Downloads/vendorflow/backend
    .venv/bin/python -m uvicorn app.main:app --reload --port 8000

Frontend:

    cd ~/Downloads/vendorflow/frontend
    npm run dev -- --port 5174

The Vite `/api` proxy forwards requests to `http://127.0.0.1:8000`.

The extraction module currently configures the Tesseract executable at `/opt/local/bin/tesseract`, which is specific to the development Mac's installation.

## 10. Tests and validation

- Risk engine: 13 Python unittest tests passed in the recorded local run.
- Frontend: Vite production build passed in the recorded local run.
- Live API list response was checked for risk fields.
- Dashboard risk display was visually checked.

A full automated API integration suite, browser end-to-end suite, security assessment and production deployment validation have not been completed.

## 11. Security and production gaps

- No authentication or role-based authorisation.
- Document download endpoint has no access-control check.
- Local database and uploaded files are not encrypted by this prototype.
- No malware scanning.
- Upload size is limited per file, but comprehensive PDF page/rendered-pixel resource limits are not established.
- File signature checks do not guarantee safe or structurally valid documents.
- No retention/deletion policy or production backup/restore procedure.
- No tamper-resistant audit trail.
- No database migration framework.
- No external registry or bank verification.

Use synthetic data for demonstrations. Do not expose this prototype publicly or use it for real vendor onboarding without substantial security and operational work.

## Approval safeguards
`app/approval.py::approval_requirements` returns {blockers, exceptions}. It is used by the review
endpoint (422 on violation) and returned as `approval` in application detail for the UI.

## Follow-up and resubmission API
POST /api/applications/{id}/documents: reviewer_name + one file per type; only in MORE_INFO_REQUIRED.
REQUEST_INFO accepts optional vendor_message. Detail returns followup {draft, requests} and each
document's current / replaced_at.

## Execution timeline
timeline.py records six stages per accepted submission or resubmission. Application detail returns
execution_runs; summaries contain counts and status names only.
