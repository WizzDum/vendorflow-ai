import os
import tempfile
import unittest
import uuid
from pathlib import Path

# Must be set before app modules are imported, so tests never open the real database
_TMP = tempfile.TemporaryDirectory()
os.environ["VENDORFLOW_DATA"] = _TMP.name

from fastapi import HTTPException

from app import db

if db.DATA != Path(_TMP.name):
    raise RuntimeError("Refusing to run: tests are not using an isolated database")

from app.models import Application, Document, DocumentExtraction
from app.routes import get_application, review_application
from app.schemas import ReviewAction

db.Base.metadata.create_all(db.engine)

VALUES = {"PAN": "ABCCA1234F", "GSTIN": "27ABCCA1234F1Z5",
          "CIN": "U28999MH2020PTC123456", "IFSC": "HDFC0001234"}
FORM = {"pan": VALUES["PAN"], "gstin": VALUES["GSTIN"],
        "registration_number": VALUES["CIN"], "ifsc": VALUES["IFSC"]}
ALL = ("registration", "tax", "bank")


def make(docs=ALL, form=None, extra=None, status="EXTRACTED", state="UNDER_REVIEW"):
    """Store an application. extra adds values to the tax document; status sets the bank's."""
    app_id = "T-" + uuid.uuid4().hex
    record = Application(id=app_id, legal_name="Test", data=form or FORM, status=state)
    for doc_type in docs:
        fields = {name: [value] for name, value in VALUES.items()}
        if extra and doc_type == "tax":
            for name, value in extra.items():
                fields[name] = [value]
        doc = Document(id=uuid.uuid4().hex, doc_type=doc_type, original_name="x.pdf",
                       stored_name="x.pdf", mime="application/pdf", size=1)
        doc.extraction = DocumentExtraction(
            status=status if doc_type == "bank" else "EXTRACTED", fields=fields)
        record.documents.append(doc)
    with db.Session.begin() as s:
        s.add(record)
    return app_id


def act(app_id, action, remarks="checked", ack=False):
    return review_application(app_id, ReviewAction(
        action=action, reviewer_name="Tester", remarks=remarks,
        acknowledge_exceptions=ack))


class ApprovalTests(unittest.TestCase):

    def assertBlocked(self, app_id, text, **kwargs):
        with self.assertRaises(HTTPException) as caught:
            act(app_id, "APPROVE", **kwargs)
        self.assertEqual(caught.exception.status_code, 422)
        self.assertIn(text, caught.exception.detail)
        result = get_application(app_id)
        self.assertEqual(result["status"], "UNDER_REVIEW")
        self.assertEqual(result["audit"], [])

    def test_all_documents_missing(self):
        self.assertBlocked(make(docs=()), "Missing mandatory document: bank")

    def test_one_document_missing_even_if_acknowledged(self):
        for missing in ALL:
            app_id = make(docs=[d for d in ALL if d != missing])
            for ack in (False, True):
                self.assertBlocked(app_id, f"Missing mandatory document: {missing}", ack=ack)

    def test_mismatch(self):
        app_id = make(form={**FORM, "pan": "ZZZZZ9999Z"})
        self.assertBlocked(app_id, "PAN: submitted value differs")

    def test_ambiguous(self):
        app_id = make(extra={"GSTIN": "29ABCCA1234F1Z3"})
        self.assertBlocked(app_id, "GSTIN: documents contain more than one value")

    def test_failed_extraction(self):
        for status in ("OCR_FAILED", "OCR_NO_TEXT", "UNREADABLE", "PROCESSING_ERROR"):
            self.assertBlocked(make(status=status), "bank document: could not be read")

    def test_value_not_submitted_or_not_found(self):
        self.assertBlocked(make(form={**FORM, "ifsc": ""}), "IFSC: no value was submitted")

    def test_clean_application_is_approved(self):
        self.assertEqual(act(make(), "APPROVE")["status"], "APPROVED")

    def test_acknowledged_exception_is_approved_and_recorded(self):
        app_id = make(extra={"GSTIN": "29ABCCA1234F1Z3"})
        result = act(app_id, "APPROVE", remarks="confirmed by phone", ack=True)
        self.assertEqual(result["status"], "APPROVED")
        self.assertIn("GSTIN", result["audit"][-1]["action"])

    def test_remarks_are_required(self):
        app_id = make(extra={"GSTIN": "29ABCCA1234F1Z3"})
        self.assertBlocked(app_id, "Remarks are required", remarks="   ", ack=True)

    def test_other_transitions_still_work(self):
        app_id = make(docs=(), state="SUBMITTED")
        self.assertEqual(act(app_id, "START_REVIEW", remarks="")["status"], "UNDER_REVIEW")
        self.assertEqual(act(app_id, "REQUEST_INFO")["status"], "MORE_INFO_REQUIRED")
        self.assertEqual(act(app_id, "START_REVIEW", remarks="")["status"], "UNDER_REVIEW")
        self.assertEqual(act(app_id, "REJECT")["status"], "REJECTED")
        with self.assertRaises(HTTPException) as caught:
            act(app_id, "APPROVE")
        self.assertEqual(caught.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
