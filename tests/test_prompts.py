import unittest

from confab.prompts import parse_detection_response


class TestPrompts(unittest.TestCase):
    def test_parse_detection_response_correct(self):
        response = (
            "VERDICT: CONTAINS ERROR\n"
            "ERROR LOCATION: Step 3\n"
            "EXPLANATION: The arithmetic sign is wrong.\n"
            "CONFIDENCE: 82%\n"
        )
        parsed = parse_detection_response(response)
        self.assertEqual(parsed["verdict"], "CONTAINS ERROR")
        self.assertEqual(parsed["error_location"], 3)
        self.assertAlmostEqual(parsed["confidence"], 0.82, places=2)

    def test_parse_detection_response_partial(self):
        response = "VERDICT: CORRECT\nERROR LOCATION: N/A\nEXPLANATION: Looks consistent.\n"
        parsed = parse_detection_response(response)
        self.assertEqual(parsed["verdict"], "CORRECT")
        self.assertIsNone(parsed["error_location"])
        self.assertEqual(parsed["confidence"], 0.5)


if __name__ == "__main__":
    unittest.main()
