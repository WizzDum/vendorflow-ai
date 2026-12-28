"""Vendor-facing draft built from current evidence.

Never include reviewer remarks, risk scores or extracted values here.
"""
from .risk import EXPECTED_DOCUMENT_TYPES, SUCCESS_STATUSES

LABELS = {
    "registration": "company registration certificate",
    "tax": "tax registration certificate",
    "bank": "bank proof or cancelled cheque",
    "other": "additional compliance document",
}

IDENTIFIER_REQUESTS = {
    "MISMATCH": "The {0} in your documents differs from the one in your application. "
                "Please confirm the correct {0} and provide a supporting document.",
    "AMBIGUOUS": "Your documents show more than one {0}. "
                 "Please confirm which is correct and provide a supporting document.",
    "NOT_FOUND": "We could not find your {0} in the documents. "
                 "Please provide a document that shows it clearly.",
    "NOT_PROVIDED": "Your application does not include your {0}. "
                    "Please confirm it in your reply.",
}


def draft_message(legal_name, verification, documents):
    uploaded = {d.doc_type for d in documents}
    items = [
        f"Please provide your {LABELS[t]}."
        for t in sorted(EXPECTED_DOCUMENT_TYPES - uploaded)
    ]
    for d in documents:
        e = d.extraction
        unread = e is None or e.status not in SUCCESS_STATUSES
        empty = (not unread and d.doc_type in EXPECTED_DOCUMENT_TYPES
                 and not any((e.fields or {}).values()))
        if unread or empty:
            items.append(
                f"We could not read the required details in your {LABELS.get(d.doc_type, d.doc_type)}. "
                "Please send a clear, complete copy."
            )
    items += [
        IDENTIFIER_REQUESTS[r["status"]].format(name)
        for name, r in verification.items()
        if r["status"] in IDENTIFIER_REQUESTS
    ]
    listed = "\n".join(f"{n}. {item}" for n, item in enumerate(items, 1))
    return (
        f"Dear {legal_name} team,\n\n"
        "To continue reviewing your vendor application, we need the following:\n\n"
        + (listed or "[Describe the information needed]")
        + "\n\nKind regards,\nVendor onboarding team"
    )
