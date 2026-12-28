# VendorFlow AI — Project Context

## Project purpose

VendorFlow AI is a local prototype for vendor onboarding and preliminary document-risk review. It demonstrates how a procurement team could collect vendor details, extract identifier candidates from supporting documents, compare those candidates with submitted information, and route applications for human review.

The prototype uses synthetic data for testing and demonstration.

## Current product workflow

1. A user submits vendor details and optional supporting documents.
2. The backend validates the form and supplied files.
3. Documents are stored under a generated application folder.
4. PDF text is extracted where available; scanned PDFs and images use OCR.
5. The extraction pipeline looks for PAN, GSTIN, CIN and IFSC candidates.
6. Extracted candidates are compared with submitted identifiers.
7. The backend calculates a preliminary, explainable risk score and lists evidence gaps.
8. A human reviewer starts review, requests more information, approves or rejects with the required review details.
9. Submission and review actions are recorded as audit events.

A successful extraction or identifier match does not establish that a document or vendor is genuine.

## Application workflow statuses

- SUBMITTED: application received.
- UNDER_REVIEW: a reviewer has started reviewing it.
- MORE_INFO_REQUIRED: the reviewer has requested additional information.
- APPROVED: reviewer-approved outcome.
- REJECTED: reviewer-rejected outcome.

The risk score does not automatically set the application status.

## Technology

- Frontend: React 18, JavaScript and Vite 6.
- Backend: Python 3, FastAPI and Pydantic.
- Persistence: SQLAlchemy and SQLite.
- PDF text extraction: pdfplumber.
- Scanned PDF rendering: pypdfium2.
- OCR: pytesseract with the Tesseract executable.
- Tests: Python standard-library unittest.

## Scope

The prototype focuses on Indian vendor identifiers:
- PAN
- GSTIN
- CIN
- IFSC

It does not connect to government registries, tax systems, banks or commercial identity-verification services.

## Risk assessment principles

- Rules-based and explainable, not a trained fraud model.
- Mismatches and ambiguous candidate sets can add risk points.
- Missing or failed evidence is reported separately as an evidence gap.
- A low score does not mean the vendor is verified or safe.
- Human review remains responsible for the final workflow decision.

The current weights and score bands are illustrative and have not been calibrated against labelled fraud or loss outcomes.

## Important limitations

- No authentication, reviewer account system or role-based authorisation.
- The document download endpoint is not access-controlled.
- Uploaded documents and the SQLite database are stored locally and are not encrypted by this prototype.
- File signature checks are not full file-content validation.
- No malware scanning or comprehensive page-count/rendered-pixel limits.
- OCR may misread or fail to detect identifiers.
- Extracted candidates are not source-attributed strongly enough to prove which document establishes a particular identifier.
- Tesseract is configured with a machine-specific executable path.
- SQLite table creation uses SQLAlchemy create_all; this is not a schema migration system.
- Not designed or approved for production handling of real vendor identity documents.

## Development approach

Keep changes proportionate to the case-study objective. Prefer explainable behaviour, explicit limitations and reliable demonstration over adding unnecessary integrations or unvalidated AI features.
