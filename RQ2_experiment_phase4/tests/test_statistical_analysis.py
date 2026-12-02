import json
import sys
import unittest
from pathlib import Path

PHASE4 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PHASE4 / "code"))

from statistical_analysis import cliffs_delta, summarize


class TestStatisticalAnalysis(unittest.TestCase):

    def test_cliffs_delta_positive(self):
        rows = [
            (10, 1, 0),
            (20, 0, 1),
        ]
        self.assertEqual(cliffs_delta(rows), 1.0)

    def test_cliffs_delta_negative(self):
        rows = [
            (10, 0, 1),
            (20, 1, 0),
        ]
        self.assertEqual(cliffs_delta(rows), -1.0)

    def test_cliffs_delta_with_ties(self):
        rows = [
            (10, 2, 1),
            (20, 0, 1),
        ]
        self.assertEqual(cliffs_delta(rows), 0.5)

    def test_weighted_summary(self):
        rows = [
            (10, 1),
            (20, 3),
            (30, 2),
        ]
        result = summarize(rows, 1)

        self.assertEqual(result["n"], 6)
        self.assertEqual(result["median"], 20)
        self.assertAlmostEqual(result["mean"], 130 / 6)
        self.assertEqual(result["p25"], 20)
        self.assertEqual(result["p75"], 30)

    def test_saved_results(self):
        path = PHASE4 / "outputs/statistical_results.json"
        results = json.loads(path.read_text(encoding="utf-8"))

        for metric in ("tokens", "headings"):
            data = results[metric]

            self.assertEqual(
                data["content_weighted"]["single"]["n"],
                1_571_893,
            )
            self.assertEqual(
                data["content_weighted"]["reused"]["n"],
                306_088,
            )
            self.assertEqual(
                data["occurrence_weighted"]["single"]["n"]
                + data["occurrence_weighted"]["reused"]["n"],
                3_797_117,
            )

        self.assertEqual(
            results["tokens"]["content_weighted"]
            ["single"]["median"],
            1206,
        )
        self.assertEqual(
            results["tokens"]["content_weighted"]
            ["reused"]["median"],
            1257,
        )
        self.assertEqual(
            results["headings"]["content_weighted"]
            ["single"]["median"],
            11,
        )
        self.assertEqual(
            results["headings"]["content_weighted"]
            ["reused"]["median"],
            12,
        )

    def test_figure_files(self):
        for metric in ("tokens", "headings"):
            path = (
                PHASE4 / "figures"
                / f"rq2_{metric}_distributions.png"
            )
            self.assertTrue(path.is_file())

            with path.open("rb") as file:
                self.assertEqual(
                    file.read(8),
                    b"\x89PNG\r\n\x1a\n",
                )


if __name__ == "__main__":
    unittest.main()
