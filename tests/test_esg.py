import unittest

from esg_telemetry.esg import ESGScorer, GreenFinanceReadiness
from esg_telemetry.sample_data import load_demo_dataset
from esg_telemetry.telemetry import TelemetryPipeline


class TestESGScorer(unittest.TestCase):
    def test_demo_dataset_scorecard_and_green_finance(self) -> None:
        facilities, suppliers, events = load_demo_dataset()
        pipeline = TelemetryPipeline(facilities=facilities, suppliers=suppliers)
        report = pipeline.ingest_events(events)

        scorecard = ESGScorer.score(report, facilities, suppliers)
        readiness = GreenFinanceReadiness.evaluate(report, facilities, suppliers)

        self.assertGreater(scorecard.overall_score, 50.0)
        self.assertLessEqual(scorecard.overall_score, 100.0)
        self.assertIn(scorecard.rating, {"AAA", "AA", "A", "BBB", "BB", "B", "CCC"})
        self.assertGreater(scorecard.total_tonnes, 0.0)
        self.assertTrue(readiness.eligible_for_green_loan)
        self.assertEqual(len(readiness.passed_checks), 4)
        self.assertGreaterEqual(len(scorecard.recommendations), 1)

    def test_empty_dataset_handles_zero_division(self) -> None:
        pipeline = TelemetryPipeline()
        report = pipeline.ingest_events([])
        scorecard = ESGScorer.score(report, {}, {})
        readiness = GreenFinanceReadiness.evaluate(report, {}, {})

        self.assertEqual(scorecard.total_tonnes, 0.0)
        self.assertEqual(scorecard.primary_data_share_pct, 0.0)
        self.assertFalse(readiness.eligible_for_green_loan)
        self.assertEqual(readiness.readiness_score_pct, 0.0)


if __name__ == "__main__":
    unittest.main()
