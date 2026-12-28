import io
import threading
import unittest
from unittest import mock

# Imported first: it points VENDORFLOW_DATA at a temporary folder before any app import
from test_approval import act, db

from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers

from app import routes

VALUES = {"PAN": "ABCCA1234F", "GSTIN": "27ABCCA1234F1Z5",
          "CIN": "U28999MH2020PTC123456", "IFSC": "HDFC0001234"}
FORM = ('{"legal_name":"Apex","pan":"ABCCA1234F","gstin":"27ABCCA1234F1Z5",'
        '"registration_number":"U28999MH2020PTC123456","ifsc":"HDFC0001234"}')
WRONG_PAN = "ZZZZZ9999Z"


def upload(text="good", name="d.pdf"):
    return UploadFile(io.BytesIO(b"%PDF-" + text.encode()), filename=name,
                      headers=Headers({"content-type": "application/pdf"}))


def fake_extraction(path, extension):
    """The file body decides the result, so tests need no OCR."""
    text = path.read_bytes()[5:].decode()
    fields = {key: [value] for key, value in VALUES.items()}
    if text == "wrongpan":
        fields["PAN"] = [WRONG_PAN]
    return {"status": "UNREADABLE" if text == "unreadable" else "EXTRACTED",
            "fields": {} if text == "unreadable" else fields}


def new(**docs):
    files = {k: upload(v) for k, v in docs.items()}
    return routes.create(FORM, *(files.get(k) for k in ("registration", "tax", "bank", "other")))["id"]


def request_info(app_id, message=""):
    act(app_id, "START_REVIEW", remarks="")
    return routes.review_application(app_id, routes.ReviewAction(
        action="REQUEST_INFO", reviewer_name="T", remarks="INTERNAL-NOTE",
        vendor_message=message))


def resubmit(app_id, **docs):
    files = {k: v if isinstance(v, list) else [upload(v)] for k, v in docs.items()}
    return routes.resubmit(app_id, "T", *(files.get(k) for k in ("registration", "tax", "bank", "other")))


def current(result):
    return sorted(d["doc_type"] for d in result["documents"] if d["current"])


def stored(app_id):
    return sorted(p.name for p in (db.UPLOADS / app_id).iterdir())


@mock.patch.object(routes, "safe_extraction", fake_extraction)
class ResubmissionTests(unittest.TestCase):

    def assertStatus(self, code, function, *args, **kwargs):
        with self.assertRaises(HTTPException) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.status_code, code)

    def test_message_is_drafted_saved_and_separate_from_remarks(self):
        app_id = new(registration="good", tax="wrongpan")
        result = request_info(app_id)
        message = result["followup"]["requests"][0]["message"]
        self.assertEqual(result["status"], "MORE_INFO_REQUIRED")
        self.assertIn("bank proof", message)
        self.assertIn("more than one PAN", message)
        for secret in ("INTERNAL-NOTE", WRONG_PAN, VALUES["PAN"]):
            self.assertNotIn(secret, message)
        self.assertIn("not sent", result["audit"][-1]["action"])

    def test_edited_message_is_saved_each_round(self):
        app_id = new()
        request_info(app_id, "first")
        resubmit(app_id, bank="good")
        result = request_info(app_id, "second")
        self.assertEqual([r["message"] for r in result["followup"]["requests"]], ["first", "second"])
        self.assertNotIn("bank proof", result["followup"]["draft"])

    def test_partial_then_complete_resubmission(self):
        app_id = new(registration="good")
        history = request_info(app_id)["audit"]
        result = resubmit(app_id, tax="good")
        self.assertEqual((result["id"], result["status"]), (app_id, "SUBMITTED"))
        self.assertEqual(current(result), ["registration", "tax"])
        self.assertEqual(result["audit"][:len(history)], history)
        self.assertIn("Missing mandatory document: bank", result["approval"]["blockers"])
        self.assertStatus(409, act, app_id, "APPROVE")
        request_info(app_id)
        self.assertEqual(resubmit(app_id, bank="good")["approval"], {"blockers": [], "exceptions": []})
        act(app_id, "START_REVIEW", remarks="")
        self.assertEqual(act(app_id, "APPROVE")["status"], "APPROVED")
        self.assertStatus(409, resubmit, app_id, bank="good")

    def test_replaced_evidence_stops_counting_and_stays_downloadable(self):
        app_id = new(registration="good", tax="wrongpan", bank="good")
        before = request_info(app_id)
        self.assertEqual(before["verification"]["PAN"]["status"], "AMBIGUOUS")
        old = next(d for d in before["documents"] if d["doc_type"] == "tax")
        result = resubmit(app_id, tax="good")
        self.assertEqual(result["verification"]["PAN"]["status"], "MATCH")
        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["document_count"], 3)
        self.assertEqual(len(result["documents"]), 4)
        self.assertTrue(routes.download(old["id"]).path.is_file())
        act(app_id, "START_REVIEW", remarks="")
        self.assertEqual(act(app_id, "APPROVE")["status"], "APPROVED")

    def test_repeated_replacement_and_unreadable_replacement(self):
        app_id = new(registration="good", tax="good", bank="good")
        for text in ("wrongpan", "good", "unreadable"):
            request_info(app_id)
            result = resubmit(app_id, bank=text)
        self.assertEqual(len(result["documents"]), 6)
        self.assertEqual(current(result), ["bank", "registration", "tax"])
        self.assertTrue(result["approval"]["exceptions"])
        act(app_id, "START_REVIEW", remarks="")
        self.assertStatus(422, act, app_id, "APPROVE")

    def test_invalid_batches_change_nothing(self):
        app_id = new(tax="good")
        request_info(app_id)
        files = stored(app_id)
        self.assertStatus(400, resubmit, app_id, tax=[upload(), upload()])
        self.assertStatus(400, resubmit, app_id, tax="good", bank=[upload(name="x.exe")])
        self.assertStatus(422, resubmit, app_id)
        self.assertEqual(stored(app_id), files)
        self.assertEqual(routes.get_application(app_id)["document_count"], 1)

    def test_failed_save_rolls_back(self):
        app_id = new(tax="good")
        before = request_info(app_id)
        files = stored(app_id)
        with mock.patch.object(routes, "DocumentReplacement", side_effect=RuntimeError):
            self.assertStatus(500, resubmit, app_id, tax="wrongpan", bank="good")
        self.assertEqual(stored(app_id), files)
        self.assertEqual(routes.get_application(app_id), before)

    def test_concurrent_resubmissions(self):
        app_id = new(tax="good")
        request_info(app_id)
        barrier, outcomes = threading.Barrier(2, timeout=10), []

        def slow_extraction(path, extension):
            barrier.wait()  # both requests have passed the first status check
            return fake_extraction(path, extension)

        def run():
            try:
                resubmit(app_id, tax="good")
                outcomes.append(200)
            except HTTPException as error:
                outcomes.append(error.status_code)

        with mock.patch.object(routes, "safe_extraction", slow_extraction):
            threads = [threading.Thread(target=run) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        self.assertEqual(sorted(outcomes), [200, 409])
        result = routes.get_application(app_id)
        self.assertEqual((result["document_count"], len(result["documents"])), (1, 2))
        self.assertEqual(len(stored(app_id)), 2)
