"""Records what each processing stage actually did.

Summaries hold counts and fixed status names only, never submitted or extracted values.
"""
from .models import ExecutionRun, ExecutionStage, now
from .risk import EXPECTED_DOCUMENT_TYPES, SUCCESS_STATUSES

NO_TEXT_STATUSES = {"EMPTY_PDF", "OCR_NO_TEXT"}
METHODS = {"PDF_TEXT": "PDF text", "TESSERACT_OCR": "OCR (PDF)",
           "IMAGE_OCR": "OCR (image)", "OCR": "OCR (PDF)"}


def needs_review(document):
    e = document.extraction
    return (e is None or e.status not in SUCCESS_STATUSES or bool(e.warnings)
            or (document.doc_type in EXPECTED_DOCUMENT_TYPES
                and not any((e.fields or {}).values())))


def extraction_outcome(current, processed_ids):
    processed = [d for d in current if d.id in processed_ids]
    carried = [d for d in current if d.id not in processed_ids]
    failed = [d for d in processed
              if d.extraction is None
              or d.extraction.status not in SUCCESS_STATUSES | NO_TEXT_STATUSES]
    review = [d for d in processed if needs_review(d) and d not in failed]
    carried_review = sum(needs_review(d) for d in carried)

    if not processed:
        return "NOT_APPLICABLE", "No documents to extract."

    methods = sorted({
        METHODS.get(d.extraction.extraction_method, "no method completed")
        if d.extraction is not None else "no method completed"
        for d in processed
    })
    summary = (f"{len(processed)} processed ({', '.join(methods)}): "
               f"{len(failed)} failed, {len(review)} need review.")
    if carried:
        summary += (f" {len(carried)} earlier document(s) still current, not re-extracted; "
                    f"{carried_review} need review.")
    status = ("FAILED" if failed
              else "NEEDS_REVIEW" if review or carried_review else "COMPLETED")
    return status, summary


def record_run(application, run_type, processed_ids, times, compare, assess):
    """Attach one completed run. The caller's transaction saves or discards it."""
    run = ExecutionRun(run_type=run_type)

    def add(key, name, status, summary, started, completed=None):
        run.stages.append(ExecutionStage(
            position=len(run.stages) + 1, key=key, name=name, status=status,
            summary=summary, started_at=started, completed_at=completed or now()))

    add("received", "Submission received", "COMPLETED",
        "Resubmitted documents accepted." if run_type == "RESUBMISSION"
        else "Application accepted.", times["received"])

    count = len(processed_ids)
    add("validation", "Document validation",
        "COMPLETED" if count else "NOT_APPLICABLE",
        f"{count} file(s) passed type, content and size checks." if count
        else "No files submitted.", *times["validation"])

    current = application.current_documents
    add("extraction", "Document extraction / OCR",
        *extraction_outcome(current, processed_ids), *times["extraction"])

    started = now()
    verification = compare(application)
    statuses = [r["status"] for r in verification.values()]
    counts = ", ".join(
        f"{statuses.count(s)} {label}" for s, label in (
            ("MATCH", "matched"), ("MISMATCH", "mismatched"), ("AMBIGUOUS", "ambiguous"),
            ("NOT_FOUND", "not found"), ("NOT_PROVIDED", "not provided")))
    add("comparison", "Identifier comparison",
        "COMPLETED" if all(s == "MATCH" for s in statuses) else "NEEDS_REVIEW",
        counts + ".", started)

    started = now()
    risk = assess(verification, current)
    manual = risk["manual_review_required"]
    add("risk", "Preliminary risk assessment",
        "NEEDS_REVIEW" if manual else "COMPLETED",
        f"Score {risk['score']}, band {risk['level']}, manual review "
        f"{'required' if manual else 'not flagged'}. Prioritisation only; not proof of "
        "fraud, authenticity or legitimacy.", started)

    add("ready", "Ready for human review", "COMPLETED",
        "Available for a reviewer. This is not an approval or verification.", now())
    application.execution_runs.append(run)
