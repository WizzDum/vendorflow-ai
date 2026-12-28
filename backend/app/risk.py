"""Explainable preliminary vendor risk assessment.

This is a rules-based prototype, not a fraud or authenticity detector.
"""

SUCCESS_STATUSES = {"EXTRACTED", "OCR_EXTRACTED"}

EXPECTED_DOCUMENT_TYPES = {"registration", "tax", "bank"}


def risk_band(score):
    if score >= 70:
        return "CRITICAL"
    if score >= 40:
        return "HIGH"
    if score >= 20:
        return "MEDIUM"
    return "LOW"


def assess_risk(verification, documents):
    score = 0
    factors = []
    evidence_gaps = []

    uploaded_types = {document.doc_type for document in documents}

    for doc_type in sorted(EXPECTED_DOCUMENT_TYPES - uploaded_types):
        evidence_gaps.append(
            f"{doc_type}: supporting document was not uploaded; "
            "manual review is recommended."
        )

    ocr_documents = [
        document for document in documents
        if document.extraction
        and document.extraction.extraction_method == "TESSERACT_OCR"
    ]

    for identifier, result in verification.items():
        status = result.get("status")
        candidate_count = result.get("candidate_count", 0)

        if status == "MISMATCH":
            score += 35
            factors.append({
                "identifier": identifier,
                "points": 35,
                "reason": (
                    "The submitted identifier differs from "
                    "the extracted candidate."
                ),
            })

        elif status == "AMBIGUOUS":
            score += 20
            factors.append({
                "identifier": identifier,
                "points": 20,
                "reason": "Multiple distinct candidates were extracted.",
            })

        elif status == "NOT_FOUND":
            evidence_gaps.append(
                f"{identifier}: no candidate was extracted."
            )

        elif status == "NOT_PROVIDED":
            evidence_gaps.append(
                f"{identifier}: no identifier was provided."
            )

        elif status != "MATCH":
            evidence_gaps.append(
                f"{identifier}: comparison requires manual review."
            )

        ocr_candidates = set()
        field_key = identifier

        for document in ocr_documents:
            fields = document.extraction.fields or {}
            values = fields.get(field_key, [])
            if isinstance(values, str):
                values = [values]

            for value in values:
                normalized = "".join(str(value).split()).upper()
                if normalized:
                    ocr_candidates.add(normalized)

        if (ocr_documents and not ocr_candidates and status not in {"NOT_PROVIDED", "NOT_FOUND"}):
            evidence_gaps.append(
                f"{identifier}: no candidate was detected in the "
                "OCR-processed documents. Review the original "
                "document because OCR may miss or misread characters."
            )

    for document in documents:
        extraction = document.extraction

        if extraction is None:
            evidence_gaps.append(
                f"{document.doc_type}: extraction information is unavailable."
            )
            continue

        status = extraction.status

        if status not in SUCCESS_STATUSES:
            evidence_gaps.append(
                f"{document.doc_type}: document processing status is {status}."
            )

    score = min(score, 100)

    return {
        "score": score,
        "level": risk_band(score),
        "factors": factors,
        "evidence_gaps": evidence_gaps,
        "manual_review_required": bool(factors or evidence_gaps),
        "assessment_type": "PRELIMINARY_RULES_BASED",
        "disclaimer": (
            "This score is a preliminary indicator based on extracted "
            "document evidence. It does not establish fraud, authenticity, "
            "legitimacy, or creditworthiness."
        ),
    }
