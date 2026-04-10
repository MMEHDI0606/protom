import unittest

from protom.scorer import aggregate_scores, score_item


class TestProToMScorer(unittest.TestCase):
    def test_score_item_exact_match(self):
        scored = score_item(
            {
                "id": "x1",
                "correct_answer": "Atria",
                "model_answer": "atria",
                "difficulty_tier": "T2",
                "trap_type": "standard",
            }
        )
        self.assertTrue(scored["correct"])
        self.assertEqual(scored["pred_answer"], "atria")

    def test_aggregate_scores_by_group(self):
        rows = [
            {"difficulty_tier": "T1", "trap_type": "standard", "correct": True},
            {"difficulty_tier": "T1", "trap_type": "standard", "correct": False},
            {"difficulty_tier": "T2", "trap_type": "reality_lure", "correct": True},
        ]
        summary = aggregate_scores(rows)
        self.assertEqual(summary["n"], 3)
        self.assertAlmostEqual(summary["accuracy"], 2 / 3)
        self.assertIn("T1", summary["by_tier"])
        self.assertIn("standard", summary["by_trap_type"])


if __name__ == "__main__":
    unittest.main()
