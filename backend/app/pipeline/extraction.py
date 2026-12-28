import os
import re
import shutil
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium
import pytesseract
from PIL import Image


pytesseract.pytesseract.tesseract_cmd = (
    os.getenv("TESSERACT_CMD")
    or shutil.which("tesseract")
    or "/opt/local/bin/tesseract"
)


PATTERNS = {
    "PAN": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
    "GSTIN": re.compile(
        r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"
    ),
    "CIN": re.compile(
        r"\b[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}\b"
    ),
    "IFSC": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
}


def extract_fields(text: str) -> dict:
    """
    Extract format-matching identifier candidates.

    Also checks individual lines with internal whitespace removed.
    This helps recover identifiers split by OCR, without changing
    ambiguous characters such as 2 and Z.
    """
    text = text.upper()
    candidates = {name: set() for name in PATTERNS}

    lines = text.splitlines()

    # Check the original text and whitespace-normalised individual lines.
    search_texts = [text]

    for line in lines:
        compact_line = re.sub(r"\s+", "", line)
        search_texts.append(compact_line)

    for candidate_text in search_texts:
        for name, pattern in PATTERNS.items():
            candidates[name].update(pattern.findall(candidate_text))

    return {
        name: sorted(values)
        for name, values in candidates.items()
    }


def extract_pdf(path: str | Path) -> dict:
    """
    Extract text from a PDF, falling back to Tesseract OCR
    when the PDF has no selectable text.

    Extracted identifiers are format candidates only.
    They are not proof of authenticity or validity.
    """
    path = Path(path)

    if not path.is_file():
        return {
            "status": "FILE_NOT_FOUND",
            "extraction_method": None,
            "page_count": 0,
            "character_count": 0,
            "fields": {},
            "warnings": ["The stored document could not be found."],
        }

    # Attempt normal PDF text extraction.
    try:
        with pdfplumber.open(path) as pdf:
            page_text = [
                page.extract_text() or ""
                for page in pdf.pages
            ]
            page_count = len(page_text)

    except Exception:
        return {
            "status": "UNREADABLE",
            "extraction_method": None,
            "page_count": 0,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "The PDF could not be read. Manual review or a replacement "
                "document may be required."
            ],
        }

    if page_count == 0:
        return {
            "status": "EMPTY_PDF",
            "extraction_method": None,
            "page_count": 0,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "The PDF contains zero pages. Upload a complete document."
            ],
        }

    text = "\n".join(page_text).strip()

    # Use selectable text when available.
    if text:
        fields = extract_fields(text)
        warnings = []

        if not any(fields.values()):
            warnings.append(
                "Text was extracted, but no PAN, GSTIN, CIN or IFSC "
                "candidate matched the expected format."
            )

        return {
            "status": "EXTRACTED",
            "extraction_method": "PDF_TEXT",
            "page_count": page_count,
            "character_count": len(text),
            "fields": fields,
            "warnings": warnings,
        }

    # Fall back to OCR for scanned PDFs.
    pdf_document = None

    try:
        pdf_document = pdfium.PdfDocument(str(path))
        ocr_pages = []

        for page_index in range(len(pdf_document)):
            page = pdf_document[page_index]

            try:
                bitmap = page.render(scale=300 / 72)
                image = bitmap.to_pil()

                try:
                    page_ocr = pytesseract.image_to_string(
                        image,
                        lang="eng",
                        config="--psm 3",
                    )
                    ocr_pages.append(page_ocr)
                finally:
                    image.close()
            finally:
                page.close()

        ocr_text = "\n".join(ocr_pages).strip()

    except Exception:
        return {
            "status": "OCR_FAILED",
            "extraction_method": "OCR",
            "page_count": page_count,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "The PDF contains no selectable text and OCR could not "
                "complete. Manual review is required."
            ],
        }

    finally:
        if pdf_document is not None:
            pdf_document.close()

    if not ocr_text:
        return {
            "status": "OCR_NO_TEXT",
            "extraction_method": "OCR",
            "page_count": page_count,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "OCR completed but no readable text was detected. "
                "Manual review may be required."
            ],
        }

    fields = extract_fields(ocr_text)
    warnings = []

    missing_fields = [
        name for name, values in fields.items() if not values
    ]

    if missing_fields:
        warnings.append(
            "OCR did not produce format-matching candidates for: "
            + ", ".join(missing_fields)
            + ". Review the original document; OCR may have missed or "
            "misread characters."
        )

    return {
        "status": "OCR_EXTRACTED",
        "extraction_method": "TESSERACT_OCR",
        "page_count": page_count,
        "character_count": len(ocr_text),
        "fields": fields,
        "warnings": warnings,
    }


def extract_image(path: str | Path) -> dict:
    """
    Extract identifiers from JPG and PNG files using Tesseract OCR.
    Identifier candidates are not proof of authenticity or validity.
    """
    path = Path(path)

    if not path.is_file():
        return {
            "status": "FILE_NOT_FOUND",
            "extraction_method": None,
            "page_count": 0,
            "character_count": 0,
            "fields": {},
            "warnings": ["The stored document could not be found."],
        }

    try:
        with Image.open(path) as source:
            image = source.convert("RGB")

        try:
            ocr_text = pytesseract.image_to_string(
                image,
                lang="eng",
                config="--psm 3",
            ).strip()
        finally:
            image.close()

    except Exception:
        return {
            "status": "OCR_FAILED",
            "extraction_method": "IMAGE_OCR",
            "page_count": 1,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "The image could not be processed by OCR. "
                "Manual review is required."
            ],
        }

    if not ocr_text:
        return {
            "status": "OCR_NO_TEXT",
            "extraction_method": "IMAGE_OCR",
            "page_count": 1,
            "character_count": 0,
            "fields": {},
            "warnings": [
                "OCR completed but no readable text was detected."
            ],
        }

    fields = extract_fields(ocr_text)

    missing_fields = [
        name for name, values in fields.items() if not values
    ]

    warnings = []

    if missing_fields:
        warnings.append(
            "OCR did not produce format-matching candidates for: "
            + ", ".join(missing_fields)
            + ". Review the original document."
        )

    return {
        "status": "OCR_EXTRACTED",
        "extraction_method": "IMAGE_OCR",
        "page_count": 1,
        "character_count": len(ocr_text),
        "fields": fields,
        "warnings": warnings,
    }
