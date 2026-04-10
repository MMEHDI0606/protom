import unittest

from confab.scorer import build_confusion_matrix, calibration_curve


class TestScorer(unittest.TestCase):
    def test_confusion_matrix_totals(self):
        results = [
            {"corrupted": True, "miss": False, "false_alarm": False},
            {"corrupted": True, "miss": True, "false_alarm": False},
            {"corrupted": False, "miss": False, "false_alarm": True},
            {"corrupted": False, "miss": False, "false_alarm": False},
        ]
        cm = build_confusion_matrix(results)
        total = cm["true_detection"] + cm["false_alarm"] + cm["miss"] + cm["true_pass"]
        self.assertEqual(total, len(results))

    def test_calibration_curve_bins(self):
        results = []
        for i in range(10):
            results.append({"confidence": i / 10.0 + 0.01, "detection_correct": i % 2 == 0})
        curve = calibration_curve(results)
        self.assertEqual(len(curve), 10)
        self.assertEqual(curve[0]["bin"], "0-10%")
        self.assertEqual(curve[-1]["bin"], "90-100%")


if __name__ == "__main__":
    unittest.main()
