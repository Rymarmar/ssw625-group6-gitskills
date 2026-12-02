import json
import math
from pathlib import Path

import duckdb

PHASE4 = Path(__file__).resolve().parents[1]
INPUT = PHASE4 / "outputs/metrics_per_content.parquet"
OUTPUT = PHASE4 / "outputs"
OUTPUT.mkdir(parents=True, exist_ok=True)


def value_at_rank(rows, weight_index, rank):
    cumulative = 0
    for row in rows:
        cumulative += int(row[weight_index])
        if cumulative >= rank:
            return int(row[0])
    raise ValueError("Rank exceeds the total weight")


def summarize(rows, weight_index):
    total = sum(int(row[weight_index]) for row in rows)

    if total == 0:
        raise ValueError("No observations")

    weighted_sum = sum(
        int(row[0]) * int(row[weight_index])
        for row in rows
    )

    def percentile(p):
        rank = max(1, math.ceil(p * total))
        return value_at_rank(rows, weight_index, rank)

    middle_left = value_at_rank(
        rows, weight_index, (total + 1) // 2
    )
    middle_right = value_at_rank(
        rows, weight_index, (total + 2) // 2
    )

    return {
        "n": total,
        "mean": weighted_sum / total,
        "median": (middle_left + middle_right) / 2,
        "p10": percentile(0.10),
        "p25": percentile(0.25),
        "p75": percentile(0.75),
        "p90": percentile(0.90),
        "p99": percentile(0.99),
    }


def cliffs_delta(rows):
    total_single = sum(int(r[1]) for r in rows)
    total_reused = sum(int(r[2]) for r in rows)

    below_single = 0
    numerator = 0

    for row in rows:
        single = int(row[1])
        reused = int(row[2])

        above_single = total_single - below_single - single

        numerator += reused * (
            below_single - above_single
        )

        below_single += single

    return numerator / (total_single * total_reused)


def load_frequencies(con, metric):
    query = f"""
        SELECT
            {metric} AS metric_value,
            COUNT(*) FILTER (
                WHERE repo_count = 1
            ) AS single_count,
            COUNT(*) FILTER (
                WHERE repo_count >= 2
            ) AS reused_count,
            COALESCE(SUM(occurrence_count) FILTER (
                WHERE repo_count = 1
            ), 0) AS single_occurrences,
            COALESCE(SUM(occurrence_count) FILTER (
                WHERE repo_count >= 2
            ), 0) AS reused_occurrences,
            COALESCE(SUM(repo_count) FILTER (
                WHERE repo_count = 1
            ), 0) AS single_repositories,
            COALESCE(SUM(repo_count) FILTER (
                WHERE repo_count >= 2
            ), 0) AS reused_repositories
        FROM read_parquet(?)
        GROUP BY metric_value
        ORDER BY metric_value
    """
    return con.execute(query, [str(INPUT)]).fetchall()


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(INPUT)

    con = duckdb.connect()
    results = {}

    for metric in ("tokens", "headings"):
        print(f"\nANALYZING {metric.upper()}", flush=True)

        rows = load_frequencies(con, metric)

        single = summarize(rows, 1)
        reused = summarize(rows, 2)

        assert single["n"] == 1_571_893
        assert reused["n"] == 306_088

        delta = cliffs_delta(rows)

        occurrence_single = summarize(rows, 3)
        occurrence_reused = summarize(rows, 4)

        repository_single = summarize(rows, 5)
        repository_reused = summarize(rows, 6)

        results[metric] = {
            "cliffs_delta_reused_vs_single": delta,
            "content_weighted": {
                "single": single,
                "reused": reused,
            },
            "occurrence_weighted": {
                "single": occurrence_single,
                "reused": occurrence_reused,
            },
            "repository_weighted": {
                "single": repository_single,
                "reused": repository_reused,
            },
        }

        print("Cliff's delta:", round(delta, 6))
        print("Single median:", single["median"])
        print("Reused median:", reused["median"])
        print("Single mean:", round(single["mean"], 2))
        print("Reused mean:", round(reused["mean"], 2))
        print("Single P25-P75:", single["p25"], single["p75"])
        print("Reused P25-P75:", reused["p25"], reused["p75"])

        print(
            "Occurrence-weighted medians:",
            occurrence_single["median"],
            occurrence_reused["median"],
        )
        print(
            "Repository-weighted medians:",
            repository_single["median"],
            repository_reused["median"],
        )

    results["notes"] = {
        "unit": "distinct content hash",
        "delta_direction": "reused compared with single",
        "quantiles": "nearest-rank, except median",
        "weighted_interpretation": (
            "Occurrence and repository weights measure "
            "dataset representation, not verified agent loads."
        ),
    }

    destination = OUTPUT / "statistical_results.json"
    destination.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("\nAnalysis completed.")
    print("Results saved to:", destination)
    con.close()


if __name__ == "__main__":
    main()
