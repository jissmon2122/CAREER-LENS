"""
Isolated tests for CareerLens 2.0 Module 4: Forecasting integrity & metrics.
Zero writes to live MongoDB Atlas.
"""

import unittest
from app.services.forecasting.preprocessing import PreprocessingService
from app.services.forecasting.evaluation import ModelEvaluator


class TestModule4Forecasting(unittest.TestCase):
    def test_missing_date_returns_none_not_hardcoded_2026_09(self):
        self.assertIsNone(PreprocessingService.parse_period(None, strict=True))
        self.assertIsNone(PreprocessingService.parse_period("not-a-date", strict=True))
        self.assertIsNone(PreprocessingService.parse_period(None, object_id=None))
        self.assertEqual(PreprocessingService.parse_period("2025-04-12", strict=True), "2025-04")

    def test_insufficient_history_returns_none_metrics_never_fake_numbers(self):
        res = ModelEvaluator.evaluate_and_select_best_model([10.0, 12.0, 11.0])
        self.assertEqual(res["reliability"], "INSUFFICIENT_HISTORICAL_DATA")
        self.assertIsNone(res["mae"])
        self.assertIsNone(res["rmse"])
        self.assertIsNone(res["mase"])
        self.assertIsNone(res["smape"])
        self.assertEqual(res["model_comparisons"], [])
        self.assertIn("skipped", res["deep_learning_note"].lower())

    def test_chronological_backtesting_reports_mae_rmse_smape_mase(self):
        series = [10, 11, 12, 11.5, 13, 14, 15, 14.5, 16, 17, 18, 19, 20, 21]
        res = ModelEvaluator.evaluate_and_select_best_model(series, validation_window=4)
        self.assertIsNotNone(res["mae"])
        self.assertIsNotNone(res["rmse"])
        self.assertIsNotNone(res["smape"])
        self.assertIsNotNone(res["mase"])
        self.assertEqual(len(res["model_comparisons"]), 4)
        self.assertTrue(any(c["is_best"] for c in res["model_comparisons"]))


if __name__ == "__main__":
    unittest.main()
