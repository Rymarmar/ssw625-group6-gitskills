import json
from pathlib import Path

import duckdb
import numpy as np


PHASE4 = Path(__file__).resolve().parents[1]
INPUT = PHASE4 / "outputs/metrics_per_content.parquet"
STATS = PHASE4 / "outputs/statistical_results.json"
OUTPUT = PHASE4 / "outputs"

BOOTSTRAP_SAMPLES = 400
RANDOM_SEED = 625


def load_frequencies(con, metric):
    if metric not in ("tokens", "headings"):
        raise ValueError("Unsupported metric")

    rows = con.execute(f"""
        SELECT
            {metric} AS value,
            COUNT(*) FILTER (
                WHERE repo_count = 1
            ) AS single_count,
            COUNT(*) FILTER (
                WHERE repo_count >= 2
            ) AS reused_count
        FROM read_parquet(?)
        GROUP BY value
        ORDER BY value
    """, [str(INPUT)]).fetchall()

    return np.asarray(rows, dtype=np.int64)


def weighted_median(values, counts):
    total = int(counts.sum())
    cumulative = np.cumsum(counts)

    left_rank = (total + 1) // 2
    right_rank = (total + 2) // 2

    left = np.searchsorted(cumulative, left_rank)
    right = np.searchsorted(cumulative, right_rank)

    return (
        float(values[left]) + float(values[right])
    ) / 2


def cliffs_delta(single, reused):
    n_single = int(single.sum())
    n_reused = int(reused.sum())

    below = np.cumsum(single) - single
    above = n_single - below - single

    numerator = np.dot(
        reused.astype(np.float64),
        (below - above).astype(np.float64),
    )

    return float(numerator / (n_single * n_reused))


def confidence_interval(samples):
    lower, upper = np.quantile(
        samples, [0.025, 0.975]
    )
    return [float(lower), float(upper)]


def analyze_metric(con, metric, expected, rng):
    data = load_frequencies(con, metric)

    values = data[:, 0]
    single = data[:, 1]
    reused = data[:, 2]

    n_single = int(single.sum())
    n_reused = int(reused.sum())

    assert n_single == 1_571_893
    assert n_reused == 306_088

    observed_delta = cliffs_delta(single, reused)

    observed_difference = (
        weighted_median(values, reused)
        - weighted_median(values, single)
    )

    assert np.isclose(
        observed_delta,
        expected["cliffs_delta_reused_vs_single"],
        atol=1e-10,
    )

    expected_difference = (
        expected["content_weighted"]["reused"]["median"]
        - expected["content_weighted"]["single"]["median"]
    )

    assert observed_difference == expected_difference

    probabilities_single = single / n_single
    probabilities_reused = reused / n_reused

    bootstrap_deltas = []
    bootstrap_differences = []

    print(f"\nAnalyzing {metric}...", flush=True)

    for iteration in range(BOOTSTRAP_SAMPLES):
        sample_single = rng.multinomial(
            n_single, probabilities_single
        )

        sample_reused = rng.multinomial(
            n_reused, probabilities_reused
        )

        bootstrap_deltas.append(
            cliffs_delta(sample_single, sample_reused)
        )

        bootstrap_differences.append(
            weighted_median(values, sample_reused)
            - weighted_median(values, sample_single)
        )

        if (iteration + 1) % 100 == 0:
            print(
                f"  Completed {iteration + 1} "
                f"of {BOOTSTRAP_SAMPLES} samples",
                flush=True,
            )

    result = {
        "single_contents": n_single,
        "reused_contents": n_reused,
        "cliffs_delta": observed_delta,
        "cliffs_delta_ci95": confidence_interval(
            bootstrap_deltas
        ),
        "median_difference": observed_difference,
        "median_difference_ci95": confidence_interval(
            bootstrap_differences
        ),
    }

    print("Cliff's delta:", result["cliffs_delta"])
    print(
        "Cliff's delta 95% CI:",
        result["cliffs_delta_ci95"],
    )
    print(
        "Median difference:",
        result["median_difference"],
    )
    print(
        "Median difference 95% CI:",
        result["median_difference_ci95"],
    )

    return result


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(INPUT)

    expected = json.loads(
        STATS.read_text(encoding="utf-8")
    )

    rng = np.random.default_rng(RANDOM_SEED)
    con = duckdb.connect()

    try:
        results = {
            "method": (
                "Stratified nonparametric bootstrap "
                "of distinct content hashes"
            ),
            "bootstrap_samples": BOOTSTRAP_SAMPLES,
            "random_seed": RANDOM_SEED,
            "confidence_level": 0.95,
            "assumption": (
                "Distinct contents are sampled independently "
                "within each reuse group. Related contents may "
                "violate this assumption."
            ),
        }

        for metric in ("tokens", "headings"):
            results[metric] = analyze_metric(
                con, metric, expected[metric], rng
            )

    finally:
        con.close()

    destination = OUTPUT / "confidence_intervals.json"
    destination.write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSTATUS: Confidence interval analysis completed.")
    print("Saved to:", destination)


if __name__ == "__main__":
    main()
