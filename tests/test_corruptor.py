import unittest

from confab.corruptor import Corruptor


class TestCorruptor(unittest.TestCase):
    def test_sign_flip_breaks_math(self):
        c = Corruptor(seed=1, clean_ratio=0.0)
        item = {
            "item_id": "m1",
            "domain": "math",
            "difficulty": 1,
            "expected_answer": "5",
            "original_solution": {
                "steps": ["2x + 1 = 11", "2x = 10", "x = 5"],
                "final_answer": "5",
            },
        }
        # Force mutation by monkeypatching available list and rng choice behavior.
        c.MUTATIONS = ["sign_flip"]
        out = c.corrupt(item)
        self.assertTrue(out["corrupted"])
        self.assertEqual(out["mutation_type"], "sign_flip")
        self.assertTrue(c.validate_corruption(out))

    def test_silent_omission_reads_plausibly(self):
        c = Corruptor(seed=2, clean_ratio=0.0)
        c.MUTATIONS = ["silent_omission"]
        item = {
            "item_id": "m2",
            "domain": "causal",
            "difficulty": 2,
            "original_solution": {
                "steps": [
                    "Input supply drops.",
                    "Machine idles intermittently.",
                    "Production slows.",
                    "Orders are delayed.",
                ],
                "final_answer": "Input supply drops. Machine idles intermittently. Production slows. Orders are delayed.",
            },
        }
        out = c.corrupt(item)
        self.assertEqual(out["mutation_type"], "silent_omission")
        joined = " ".join(out["corrupted_solution"]["steps"])
        self.assertNotIn("[...]", joined)
        self.assertNotIn("<omitted>", joined.lower())

    def test_clean_control_ratio(self):
        n = 200
        c = Corruptor(seed=99, clean_ratio=0.25)
        item = {
            "item_id": "x",
            "domain": "causal",
            "difficulty": 1,
            "original_solution": {"steps": ["a", "b", "c"], "final_answer": "a b c"},
        }
        clean = 0
        for i in range(n):
            sample = dict(item)
            sample["item_id"] = f"x{i}"
            out = c.corrupt(sample)
            if not out["corrupted"]:
                clean += 1
        ratio = clean / n
        self.assertGreater(ratio, 0.15)
        self.assertLess(ratio, 0.35)


if __name__ == "__main__":
    unittest.main()
