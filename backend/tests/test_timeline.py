from types import SimpleNamespace

import json
import unittest
from unittest import mock

# Imported first: isolates the database before any app import
import test_resubmission as base

from app import routes
from app.models import ExecutionRun
from app.timeline import extraction_outcome

KEYS = ["received", "validation", "extraction", "comparison", "risk", "ready"]


def stages(result, run=-1):
    return {s["key"]: s for s in result["execution_runs"][run]["stages"]}


def run_count():
    with base.db.Session() as s:
        return s.query(ExecutionRun).count()


@mock.patch.object(routes, "safe_extraction", base.fake_extraction)
class TimelineTests(unittest.TestCase):

    def test_clean_submission(self):
        result = routes.get_application(base.new(registration="good", tax="good", bank="good"))
        self.assertEqual([s["key"] for s in result["execution_runs"][0]["stages"]], KEYS)
        self.assertEqual({s["status"] for s in stages(result).values()}, {"COMPLETED"})

    def test_missing_extraction_record_is_failed_not_a_crash(self):
        document = SimpleNamespace(id="missing", doc_type="registration", extraction=None)
        status, summary = extraction_outcome([document], {"missing"})
        self.assertEqual(status, "FAILED")
        self.assertIn("1 failed", summary)

    def test_no_documents(self):
        run = stages(routes.get_application(base.new()))
        self.assertEqual(run["validation"]["status"], "NOT_APPLICABLE")
        self.assertEqual(run["extraction"]["status"], "NOT_APPLICABLE")
        self.assertEqual(run["comparison"]["status"], "NEEDS_REVIEW")

    def test_processing_error_is_not_success(self):
        def broken(path, extension):
            return {"status": "PROCESSING_ERROR", "fields": {}, "warnings": ["secret trace"]}
        with mock.patch.object(routes, "safe_extraction", broken):
            result = routes.get_application(base.new(bank="good"))
        self.assertEqual(stages(result)["extraction"]["status"], "FAILED")
        self.assertNotIn("secret trace", json.dumps(result["execution_runs"]))

    def test_mismatch_needs_review_and_no_values_are_recorded(self):
        result = routes.get_application(base.new(tax="wrongpan"))
        self.assertEqual(stages(result)["comparison"]["status"], "NEEDS_REVIEW")
        self.assertIn("1 mismatched", stages(result)["comparison"]["summary"])
        text = json.dumps(result["execution_runs"])
        for value in [*base.VALUES.values(), base.WRONG_PAN]:
            self.assertNotIn(value, text)

    def test_resubmission_adds_a_run_using_current_documents(self):
        app_id = base.new(registration="good", tax="wrongpan", bank="good")
        first = routes.get_application(app_id)["execution_runs"]
        base.request_info(app_id)
        result = base.resubmit(app_id, tax="good")
        self.assertEqual(result["execution_runs"][0], first[0])
        self.assertEqual(result["execution_runs"][1]["run_type"], "RESUBMISSION")
        self.assertIn("1 processed", stages(result)["extraction"]["summary"])
        self.assertIn("2 earlier", stages(result)["extraction"]["summary"])
        self.assertIn("4 matched", stages(result)["comparison"]["summary"])
        self.assertIn("Score 0", stages(result)["risk"]["summary"])

    def test_rejected_and_failed_saves_record_nothing(self):
        app_id = base.new(tax="good")
        base.request_info(app_id)
        before = run_count()
        with self.assertRaises(base.HTTPException):
            base.resubmit(app_id, tax=[base.upload(name="x.exe")])
        with mock.patch.object(routes, "assess_risk", side_effect=RuntimeError):
            for action in (lambda: base.new(tax="good"), lambda: base.resubmit(app_id, bank="good")):
                with self.assertRaises(base.HTTPException):
                    action()
        self.assertEqual(run_count(), before)
        self.assertEqual(routes.get_application(app_id)["document_count"], 1)
