import unittest

from protom.runner import run_benchmark


class TestProToMRunner(unittest.TestCase):
    def test_oracle_mode_smoke(self):
        summary = run_benchmark(
            seed=1,
            mode="oracle",
            max_items=5,
            include_paraphrases=False,
            output_dir="outputs",
        )
        self.assertEqual(summary["n"], 5)
        self.assertAlmostEqual(summary["accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
