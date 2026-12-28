# VendorFlow AI — Progress Log

Last updated: 28 Dec 2026

## Implemented

### Application and persistence
- FastAPI backend with SQLAlchemy and SQLite.
- Vendor application submission, listing and detail APIs.
- Document storage in per-application folders.
- Audit events for submission and review actions.
- Dashboard summary endpoint.
- Database location can be configured through VENDORFLOW_DATA.

### Upload and extraction
- PDF, PNG and JPEG/JPG allowlist.
- Per-file 5 MB upload limit.
- Extension, client MIME type and file-signature checks.
- UUID-generated stored filenames.
- PDF text extraction using pdfplumber.
- Scanned PDF rendering using pypdfium2 and OCR using Tesseract.
- Image OCR using Tesseract.
- Regex-based candidate extraction for PAN, GSTIN, CIN and IFSC.
- Extraction errors are represented as processing outcomes and warnings.

### Verification and risk
- Submitted identifiers are compared with extracted candidates.
- API responses mask sensitive identifiers and extracted candidates.
- Rules-based risk score, level, factors and evidence gaps.
- Risk score is explicitly preliminary and does not establish fraud, authenticity, legitimacy or creditworthiness.
- Missing evidence can require manual review without adding risk points.

### Human review and frontend
- React 18 and Vite frontend.
- Dashboard, new-vendor form and application detail pages.
- Review actions: START_REVIEW, REQUEST_INFO, APPROVE and REJECT.
- Mismatch acknowledgement required before approval.
- Review remarks and timestamps.
- Dashboard displays risk level and score.
- Vite development proxy connects frontend API requests to FastAPI.

## Validation performed

- 13 backend risk unit tests passed with Python unittest.
- Frontend Vite production build passed.
- Live backend API list results checked for risk fields.
- Dashboard risk display visually checked.
- Match, mismatch and OCR test applications retained for demonstration.

## Not yet established

- Full automated API integration coverage.
- Full browser end-to-end regression suite.
- Security testing or production deployment.
- Authentication, authorisation and reviewer roles.
- External identity or registry verification.
- Risk-model calibration against labelled outcomes.
- Automated malware scanning and comprehensive PDF/image resource limits.
- Database migrations and backup/restore procedure.

## Current assessment

The project is a functional local prototype suitable for a controlled demonstration with synthetic data. It is not a production-ready vendor verification, KYC or fraud-detection service.

## Phase 1 (28 Dec 2026)
Server-side approval safeguards. 23 unittest tests and Vite build passed in Claude's Linux sandbox;
browser check of blocked and acknowledged approval passed. Not yet run on the owner's Mac.
Open: documents cannot be added after REQUEST_INFO; earlier approvals are unchanged.

## Follow-up and resubmission
31 unittest tests, Vite build, upgrade check and browser flow (text PDFs) passed in Claude's Linux
sandbox. Not yet run on the owner's Mac.
Limits: submitted form fields cannot be corrected; reviewer uploads for the vendor; no sending.
Rolling code back after a resubmission would count replaced documents again.

## Execution timeline
37 unittest tests, Vite build, upgrade check and browser check passed in Claude's Linux sandbox.
Not yet run on the owner's Mac. Older applications have no recorded history.
