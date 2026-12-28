# VendorFlow AI — Handoff

## Current state

The local prototype has its main submission, extraction, comparison, risk and human-review workflow implemented.

### Run locally

Backend terminal:

    cd ~/Downloads/vendorflow/backend
    .venv/bin/python -m uvicorn app.main:app --reload --port 8000

Frontend terminal:

    cd ~/Downloads/vendorflow/frontend
    npm run dev -- --port 5174

Open:

- Dashboard: http://localhost:5174/#/
- New vendor: http://localhost:5174/#/new
- API health: http://127.0.0.1:8000/api/health

The frontend Vite configuration proxies `/api` requests to the local FastAPI server.

## Verified during this development session

- Backend risk tests: 13 tests passed using unittest.
- Frontend production build: passed.
- Live API list output returned risk levels and scores for the retained test applications.
- Dashboard risk column was checked in the browser.
- Existing match, mismatch and OCR test applications were retained.
- The download route and local access-control limitation were inspected.

These checks are not a complete automated end-to-end or security test.

## Current implementation

- Vendor submission with optional registration, tax, bank and other documents.
- PDF/JPG/PNG upload validation, with a 5 MB per-file limit.
- PDF text extraction and OCR fallback for scanned PDFs.
- Identifier candidate extraction for PAN, GSTIN, CIN and IFSC.
- Identifier comparison and masked API output.
- Preliminary rules-based risk assessment with factors and evidence gaps.
- Human review actions and audit events.
- Dashboard with application status, identifier comparison and risk summary.

## Important limitations

- No authentication or reviewer identity verification.
- Document download endpoint has no authentication or authorisation check.
- No external registry or bank verification.
- Risk weights and thresholds are illustrative and uncalibrated.
- OCR and regex extraction can miss or misread identifiers.
- No production-grade file scanning or comprehensive resource limits.
- SQLite is used; no migration framework is configured.
- Tesseract executable path is currently configured for this Mac.
- No automated API integration test suite has been established.

## Safe next steps

1. Preserve the current working state with Git.
2. Review the initial staged file list before committing.
3. Run the backend tests and frontend build once more.
4. Prepare a clean demonstration application using synthetic documents.
5. Prepare the demo narrative and interview explanations.

Do not delete existing test applications, database backups or review history as part of routine cleanup.

## Latest: Phase 1 done, awaiting owner's verification
Next (not started): follow-up message and processing stages; then auth and deployment.
Still open from audit: hardcoded Tesseract path, mixed-PDF OCR, account holder vs legal name check.

## Latest: follow-up and resubmission done, awaiting owner's verification
Next: processing-stage view, then authentication and deployment. Still open: hardcoded Tesseract
path, mixed-PDF OCR, account holder vs legal name check.

## Latest: execution timeline done, awaiting owner's verification
Next: hardcoded Tesseract path, then authentication and deployment.
