import unittest
from types import SimpleNamespace

from app.risk import assess_risk, risk_band


def document(doc_type, status="EXTRACTED", method="TEXT", fields=None):
    extraction = SimpleNamespace(
        status=status,
        extraction_method=method,
        fields=fields or {},
    )
    return SimpleNamespace(
        doc_type=doc_type,
        extraction=extraction,
    )


def verification(status="MATCH", candidate_count=1):
    return {
        "PAN": {
            "status": status,
            "candidate_count": candidate_count,
        }
    }


class RiskBandTests(unittest.TestCase):

    def test_risk_bands(self):
        self.assertEqual(risk_band(0), "LOW")
        self.assertEqual(risk_band(19), "LOW")
        self.assertEqual(risk_band(20), "MEDIUM")
        self.assertEqual(risk_band(39), "MEDIUM")
        self.assertEqual(risk_band(40), "HIGH")
        self.assertEqual(risk_band(69), "HIGH")
        self.assertEqual(risk_band(70), "CRITICAL")
        self.assertEqual(risk_band(100), "CRITICAL")


class RiskAssessmentTests(unittest.TestCase):

    def test_matching_identifier_has_zero_score(self):
        result = assess_risk(
            verification("MATCH"),
            [
                document("registration"),
                document("tax"),
                document("bank"),
            ],
        )
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["level"], "LOW")
        self.assertFalse(result["manual_review_required"])

    def test_one_mismatch_adds_35_points(self):
        result = assess_risk(
            verification("MISMATCH"),
            [],
        )
        self.assertEqual(result["score"], 35)
        self.assertEqual(result["level"], "MEDIUM")
        self.assertEqual(len(result["factors"]), 1)

    def test_two_mismatches_reach_critical(self):
        result = assess_risk(
            {
                "PAN": {"status": "MISMATCH"},
                "GSTIN": {"status": "MISMATCH"},
            },
            [],
        )
        self.assertEqual(result["score"], 70)
        self.assertEqual(result["level"], "CRITICAL")

    def test_ambiguous_identifier_adds_20_points(self):
        result = assess_risk(
            verification("AMBIGUOUS", 2),
            [],
        )
        self.assertEqual(result["score"], 20)
        self.assertEqual(result["level"], "MEDIUM")

    def test_missing_identifier_is_evidence_gap_not_risk_points(self):
        result = assess_risk(
            verification("NOT_PROVIDED", 0),
            [],
        )
        self.assertEqual(result["score"], 0)
        self.assertTrue(result["manual_review_required"])
        self.assertTrue(
            any("no identifier was provided" in gap
                for gap in result["evidence_gaps"])
        )

    def test_missing_required_documents_are_reported(self):
        result = assess_risk(
            verification(),
            [document("registration")],
        )
        gaps = result["evidence_gaps"]
        self.assertTrue(any(gap.startswith("bank:") for gap in gaps))
        self.assertTrue(any(gap.startswith("tax:") for gap in gaps))
        self.assertTrue(result["manual_review_required"])

    def test_unavailable_extraction_is_reported(self):
        result = assess_risk(
            verification(),
            [
                SimpleNamespace(
                    doc_type="registration",
                    extraction=None,
                )
            ],
        )
        self.assertTrue(
            any("extraction information is unavailable" in gap
                for gap in result["evidence_gaps"])
        )

    def test_failed_extraction_is_reported(self):
        result = assess_risk(
            verification(),
            [document("registration", status="OCR_FAILED")],
        )
        self.assertTrue(
            any("OCR_FAILED" in gap for gap in result["evidence_gaps"])
        )

    def test_ocr_uses_uppercase_extraction_field_names(self):
        result = assess_risk(
            verification("MATCH"),
            [
                document(
                    "registration",
                    status="OCR_EXTRACTED",
                    method="TESSERACT_OCR",
                    fields={"PAN": ["ABCDE1234F"]},
                ),
                document("tax"),
                document("bank"),
            ],
        )
        self.assertFalse(
            any("PAN: no candidate was detected" in gap
                for gap in result["evidence_gaps"])
        )

    def test_ocr_missing_candidate_is_reported_when_comparison_expected(self):
        result = assess_risk(
            verification("MATCH"),
            [
                document(
                    "registration",
                    status="OCR_EXTRACTED",
                    method="TESSERACT_OCR",
                    fields={"GSTIN": []},
                ),
            ],
        )
        self.assertTrue(
            any("PAN: no candidate was detected" in gap
                for gap in result["evidence_gaps"])
        )

    def test_ocr_warning_not_duplicated_for_unprovided_identifier(self):
        result = assess_risk(
            verification("NOT_PROVIDED", 0),
            [
                document(
                    "registration",
                    status="OCR_EXTRACTED",
                    method="TESSERACT_OCR",
                    fields={"PAN": []},
                ),
            ],
        )
        pan_gaps = [
            gap for gap in result["evidence_gaps"]
            if gap.startswith("PAN:")
        ]
        self.assertEqual(len(pan_gaps), 1)
        self.assertIn("no identifier was provided", pan_gaps[0])

    def test_not_found_does_not_duplicate_ocr_warning(self):
        result = assess_risk(
            verification("NOT_FOUND", 0),
            [
                document(
                    "registration",
                    status="OCR_EXTRACTED",
                    method="TESSERACT_OCR",
                    fields={"PAN": []},
                ),
            ],
        )
        pan_gaps = [
            gap for gap in result["evidence_gaps"]
            if gap.startswith("PAN:")
        ]
        self.assertEqual(len(pan_gaps), 1)
        self.assertIn("no candidate was extracted", pan_gaps[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
