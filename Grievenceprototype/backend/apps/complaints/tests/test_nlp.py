from unittest.mock import patch

from django.test import SimpleTestCase

from apps.complaints.services.dataset_intelligence import DatasetRecommendation
from apps.complaints.services.nlp import TfidfKnnProvider


class TfidfKnnProviderTests(SimpleTestCase):
    def setUp(self):
        self.provider = TfidfKnnProvider()

    def test_classifies_complaint_text_without_changing_review_requirement(self):
        prediction = self.provider.classify(
            {
                "title": "Incorrect bill",
                "description": "My electricity bill is much higher than my usage.",
            }
        )

        self.assertEqual(prediction.category, "billing")
        self.assertEqual(prediction.subcategory, "Bill Revision")
        self.assertTrue(prediction.needs_officer_review)

    def test_flags_reported_live_electrical_hazard_for_urgent_review(self):
        prediction = self.provider.classify(
            {"title": "Wire down", "description": "A live wire is on the road."}
        )

        self.assertEqual(prediction.category, "safety")
        self.assertEqual(prediction.subcategory, "Power Line Fault")
        self.assertTrue(prediction.safety_critical)
        self.assertEqual(prediction.urgency, "critical")
        self.assertTrue(prediction.needs_officer_review)

    def test_classifies_voltage_problems_as_power_quality(self):
        prediction = self.provider.classify(
            {"title": "Low voltage", "description": "The lights are very dim."}
        )

        self.assertEqual(prediction.category, "power_quality")
        self.assertEqual(prediction.subcategory, "Low Voltage")

    def test_subcategory_matches_the_predicted_category(self):
        prediction = self.provider.classify(
            {
                "title": "Electricity connection unavailable",
                "description": "My electricity connection is not available.",
            }
        )

        self.assertEqual(prediction.category, "meter")
        self.assertEqual(prediction.subcategory, "Meter Faulty")

    def test_unknown_text_remains_unclassified_for_officer_review(self):
        prediction = self.provider.classify(
            {"title": "Garden", "description": "I need help with my plants."}
        )

        self.assertIsNone(prediction.category)
        self.assertTrue(prediction.needs_officer_review)

    @patch("apps.complaints.services.nlp.get_dataset_recommendation")
    def test_dataset_history_adds_office_time_and_response_target(self, recommend):
        recommend.return_value = DatasetRecommendation(
            suggested_office="Billing Group",
            predicted_resolution_hours=513.82,
            historical_sample_count=4754,
            response_target_hours=720,
            response_target_basis="Electricity bill rule: 30 days",
        )

        prediction = self.provider.classify(
            {"title": "Incorrect bill", "description": "My electricity bill is wrong."}
        )

        self.assertEqual(prediction.suggested_office, "Billing Group")
        self.assertEqual(prediction.predicted_resolution_hours, 513.82)
        self.assertEqual(prediction.historical_sample_count, 4754)
        self.assertEqual(prediction.response_target_hours, 720)
        self.assertIn("statement-6-train-val-v1", prediction.model_version)
