import subprocess
import sys
from pathlib import Path
import unittest


class TestRunBenchmarkCli(unittest.TestCase):
    def test_protom_cli_smoke(self):
        repo_root = Path(__file__).resolve().parents[1]
        command = [
            sys.executable,
            "run_benchmark.py",
            "--benchmark",
            "protom",
            "--mode",
            "oracle",
            "--max-items",
            "3",
            "--seed",
            "5",
            "--no-paraphrases",
        ]
        completed = subprocess.run(
            command,
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        self.assertIn("ProToM run complete.", completed.stdout)


if __name__ == "__main__":
    unittest.main()
