"""Approval safeguards. Separate from the risk score, which cannot override them."""
from .risk import EXPECTED_DOCUMENT_TYPES, SUCCESS_STATUSES

COMPARISON_PROBLEMS = {
    "MISMATCH": "submitted value differs from the documents",
    "AMBIGUOUS": "documents contain more than one value",
    "NOT_FOUND": "submitted value was not found in any document",
    "NOT_PROVIDED": "no value was submitted",
}


def approval_requirements(verification, documents):
    """blockers can never be overridden; exceptions need acknowledgement and remarks."""
    uploaded = {d.doc_type for d in documents}
    blockers = [
        f"Missing mandatory document: {doc_type}"
        for doc_type in sorted(EXPECTED_DOCUMENT_TYPES - uploaded)
    ]
    exceptions = [
        f"{name}: {COMPARISON_PROBLEMS.get(result['status'], 'needs review')}"
        for name, result in verification.items()
        if result["status"] != "MATCH"
    ]
    for document in documents:
        extraction = document.extraction
        if extraction is None or extraction.status not in SUCCESS_STATUSES:
            status = extraction.status if extraction else "NOT_PROCESSED"
            exceptions.append(f"{document.doc_type} document: could not be read ({status})")
        elif (document.doc_type in EXPECTED_DOCUMENT_TYPES
              and not any((extraction.fields or {}).values())):
            exceptions.append(f"{document.doc_type} document: no identifiers could be read")
    return {"blockers": blockers, "exceptions": exceptions}
