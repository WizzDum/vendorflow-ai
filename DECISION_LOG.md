# VendorFlow AI — Decision Log

This log records the implementation decisions and their rationale.
Historical decisions are retained; superseded decisions are marked.

## 26 Dec 2026 — Initial product direction

1. **India-only scope.** Focus on Indian vendor identifiers: PAN, GSTIN, CIN and IFSC. A multi-country implementation would have required broader validation rules without improving this prototype.
2. **JavaScript rather than TypeScript.** Kept the frontend simpler for a small React/Vite prototype.
3. **Polling rather than WebSockets.** Simpler local development and debugging. The current implementation does not depend on a real-time WebSocket workflow.
4. **Rules-based decisions rather than an unvalidated ML model.** No reliable labelled fraud dataset was available.
5. **No unsupported authenticity claims.** Extracted identifiers are candidates, not proof that a document is genuine.
6. **Synthetic test data.** Used for demonstrations and local testing.

## 27 Dec 2026 — Application workflow

7. **JSON form data plus named multipart file fields.** Keeps the submission payload aligned with one Pydantic schema while allowing separate document uploads.
8. **Lenient submission with later evidence review.** Legal name is required; missing identifiers and documents can be surfaced for review rather than silently treated as verified.
9. **Validate all supplied files before writing them.** Reduces partial submissions caused by an invalid later file.
10. **Generated storage names.** UUID-based filenames avoid trusting user-supplied filenames for storage paths.
11. **Mask sensitive identifiers in API responses.** PAN, GSTIN, account numbers and other returned identifier candidates are masked. Original extracted values remain stored for backend comparison.
12. **Hand-written hash routing.** Avoided adding a routing dependency for the small frontend.
13. **Pinned Python dependencies.** Makes the backend environment more reproducible.

## 28 Dec 2026 — Extraction, risk and review

14. **PDF text extraction before OCR.** Selectable PDF text is cheaper and generally more direct to process. Scanned PDFs fall back to rendering and Tesseract OCR.
15. **Local OCR rather than requiring a cloud LLM.** Tesseract and pypdfium2 support a local OCR path. The current extraction pipeline does not require Gemini.
16. **Do not autocorrect ambiguous OCR characters.** A guessed correction could silently turn an identifier into a different identifier. Uncertain results should be reviewed against the original.
17. **Separate risk points from evidence gaps.** A mismatch or ambiguity can add points; missing or unreadable evidence is surfaced separately. Missing evidence does not automatically mean fraud.
18. **Explainable rules-based risk score.** The prototype has no labelled dataset or calibration study to justify a predictive model. The score is a review-prioritisation indicator, not a probability.
19. **Human-controlled final review.** The reviewer performs workflow actions. The score does not itself approve or reject a vendor.
20. **Standard-library unittest.** Used because pytest was not installed and the available TestClient setup was blocked by a missing httpx2 dependency. Avoided adding dependencies solely for this test run.
21. **Preserve test records and review history.** Existing test applications and their audit history were retained rather than reset during development.

## Superseded or not implemented

- Earlier notes described Gemini as necessary for scanned documents. This was superseded by the local Tesseract OCR implementation.
- Earlier notes described a ten-stage automated workflow and automatic APPROVED/PENDING/REJECTED decisions. That is not the current implementation. The current workflow uses submission, human review, requests for information, approval and rejection.
- Earlier notes described risk severity as directly setting application status. The current risk score is separate from workflow status.
- No external government, tax, corporate-registry or bank verification integration is implemented.

## 28 Dec 2026: Phase 1 approval safeguards
- Missing registration, tax or bank document blocks approval; no override.
- Any non-MATCH comparison (incl. NOT_FOUND, NOT_PROVIDED), failed extraction, or a mandatory
  document with no identifiers needs acknowledgement plus remarks.
- Rules live in backend/app/approval.py, separate from the risk score (unchanged).
- API field acknowledge_mismatch renamed to acknowledge_exceptions.

## Follow-up and resubmission
- New tables document_replacements and followup_requests; existing tables unchanged.
- Only non-replaced documents count as evidence. Old files and rows are kept.
- Resubmission returns the application to SUBMITTED; the reviewer starts a new review.
- Status and current documents are re-read under SQLite's write lock before saving.
- Vendor message is stored apart from internal remarks and is never sent by the system.

## Execution timeline
- New tables execution_runs and execution_stages, written in the same transaction as the save.
- Snapshot only, not live progress. Failed or rejected requests leave no run.
- Extraction covers files processed in that run; carried-over files are counted separately.
