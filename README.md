# VendorFlow AI

An explainable vendor onboarding and risk-review prototype built for an AI solutions case study.

## What it does

VendorFlow takes an Indian vendor submission through document intake, identifier extraction, consistency checks, preliminary risk assessment and human review.

### Workflow

1. Submit company details and registration, tax and bank documents.
2. Validate supported file types, signatures and size limits.
3. Extract PAN, GSTIN, CIN and IFSC using PDF text extraction or OCR.
4. Compare extracted identifiers with submitted values.
5. Calculate an explainable, rule-based risk score.
6. Let a reviewer request information, approve or reject with remarks.
7. Preserve audit events, document replacement history and processing timelines.

## Features

- React dashboard, vendor submission form and application detail view.
- FastAPI backend with PostgreSQL persistence when DATABASE_URL is configured; SQLite is used for local development.
- PDF text extraction and Tesseract OCR fallback.
- Identifier outcomes including MATCH, MISMATCH and AMBIGUOUS.
- Approval safeguards for missing mandatory documents and unresolved exceptions.
- Follow-up requests, document resubmission and review history.
- Masking of sensitive identifiers in application detail responses.

## Technology

- Frontend: React 18 and Vite
- Backend: Python 3.12, FastAPI and SQLAlchemy
- Database: PostgreSQL in hosted deployments; SQLite for local development
- Documents: pdfplumber, pypdfium2, pytesseract and Tesseract OCR
- Tests: Python unittest
- Deployment preparation: Docker

## Run locally

### Prerequisites

Python 3.12, Node.js/npm, and Tesseract OCR with English language data.

### Backend

```bash
git clone https://github.com/WizzDum/vendorflow-ai.git
cd vendorflow-ai
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### Frontend

In a second terminal, from the repository root:

```bash
cd vendorflow-ai/frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5174
```

Open http://localhost:5174/

Backend health check: http://127.0.0.1:8000/api/health

### Tests

From the repository root:

```bash
cd backend
.venv/bin/python -m unittest discover -s tests -v
```

## Risk model

The current rules add 35 points for an identifier mismatch and 20 for an ambiguous identifier. Risk bands are LOW (0–19), MEDIUM (20–39), HIGH (40–69) and CRITICAL (70–100). Missing or unreadable evidence is tracked as an evidence gap rather than automatically adding risk points.

The score is a preliminary review-prioritisation aid. It is not a probability of fraud, a validated prediction model or an approval decision.

## Important limitations

- Identifier extraction and format checks do not establish document authenticity.
- No live government registry, GST, PAN or bank verification is performed.
- No bank-account ownership or company-name verification is performed.
- OCR quality depends on document quality.
- Risk rules have not been statistically validated.
- Reviewer actions are not tied to individual authenticated identities; audit history is not tamper-proof.
- Indian identifiers only are supported.
- Run one application instance with one Uvicorn worker unless concurrency is deliberately re-evaluated.

Use synthetic data only. Do not upload real PAN, GSTIN, bank details or confidential vendor documents to a public demo.

## Documentation

- [Technical documentation](TECHNICAL_DOCUMENTATION.md)
- [Engineering decisions](DECISION_LOG.md)
- [Deployment notes](DEPLOYMENT.md)
