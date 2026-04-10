import unittest

from protom.paraphrase import build_paraphrase_variants, consistency_score


class TestProToMParaphrase(unittest.TestCase):
    def test_consistency_score(self):
        original = {"answer": "Helix"}
        paraphrases = [
            {"answer": "helix"},
            {"answer": "Helix"},
            {"answer": "Atria"},
        ]
        score = consistency_score(original, paraphrases)
        self.assertAlmostEqual(score, 2 / 3)

    def test_build_paraphrase_variants_count(self):
        dataset = [
            {"id": "protom-0001", "scenario_text": "Ari moves Orin to Helix.", "correct_answer": "Helix"}
        ]
        variants = build_paraphrase_variants(dataset, seed=7)
        self.assertEqual(len(variants), 2)
        self.assertEqual(variants[0]["original_item_id"], "protom-0001")


if __name__ == "__main__":
    unittest.main()
