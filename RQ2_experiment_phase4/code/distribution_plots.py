import json
from pathlib import Path

import duckdb
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PHASE4 = Path(__file__).resolve().parents[1]
INPUT = PHASE4 / "outputs/metrics_per_content.parquet"
STATS = PHASE4 / "outputs/statistical_results.json"
FIGURES = PHASE4 / "figures"
OUTPUTS = PHASE4 / "outputs"

FIGURES.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)

METHODS = [
    ("content_weighted", "Unique contents", 1, 2),
    ("occurrence_weighted", "File occurrences", 3, 4),
    ("repository_weighted", "Repository presences", 5, 6),
]


def load_distribution(con, metric):
    query = f"""
        SELECT
            {metric} AS value,
            COUNT(*) FILTER (WHERE repo_count = 1) AS single_content,
            COUNT(*) FILTER (WHERE repo_count >= 2) AS reused_content,
            COALESCE(SUM(occurrence_count) FILTER
                (WHERE repo_count = 1), 0) AS single_occurrences,
            COALESCE(SUM(occurrence_count) FILTER
                (WHERE repo_count >= 2), 0) AS reused_occurrences,
            COALESCE(SUM(repo_count) FILTER
                (WHERE repo_count = 1), 0) AS single_repositories,
            COALESCE(SUM(repo_count) FILTER
                (WHERE repo_count >= 2), 0) AS reused_repositories
        FROM read_parquet(?)
        GROUP BY value
        ORDER BY value
    """
    rows = con.execute(query, [str(INPUT)]).fetchall()
    return np.asarray(rows, dtype=np.int64)


def draw_ecdf(ax, values, weights, label):
    mask = weights > 0

    selected_values = values[mask]
    selected_weights = weights[mask]

    cumulative = np.cumsum(
        selected_weights, dtype=np.float64
    )
    cumulative /= float(selected_weights.sum())

    ax.step(
        selected_values,
        cumulative,
        where="post",
        linewidth=1.7,
        label=label,
    )


def create_figure(metric, data):
    values = data[:, 0]

    fig, axes = plt.subplots(
        1, 3, figsize=(16, 5), sharey=True
    )

    for ax, (_, method_label, single_col, reused_col) in zip(
        axes, METHODS
    ):
        draw_ecdf(
            ax, values, data[:, single_col],
            "Single-repository"
        )
        draw_ecdf(
            ax, values, data[:, reused_col],
            "Cross-repository"
        )

        ax.set_title(method_label)
        ax.set_xlabel(
            "Instruction tokens"
            if metric == "tokens"
            else "Markdown headings"
        )

        ax.set_xscale(
            "symlog",
            linthresh=100 if metric == "tokens" else 10,
        )
        ax.set_ylim(0, 1.02)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="lower right", fontsize=9)

    axes[0].set_ylabel("Cumulative proportion")

    title = (
        "Distribution of instruction token counts"
        if metric == "tokens"
        else "Distribution of Markdown heading counts"
    )

    fig.suptitle(title, fontsize=15)
    fig.tight_layout()

    path = FIGURES / f"rq2_{metric}_distributions.png"
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)

    print("Saved:", path.relative_to(PHASE4))
    return path


def write_accessible_notes(results):
    lines = [
        "RQ2 PHASE 4: DISTRIBUTION FIGURE NOTES",
        "",
        "Both figures use empirical cumulative distributions (ECDFs).",
        "At a given x-value, the curve shows the proportion of",
        "weighted observations at or below that value.",
        "",
        "The x-axis uses a symmetric-log scale: small values are",
        "shown linearly, while larger values are compressed.",
        "",
        "The three panels use the same underlying unique contents",
        "but apply different counting methods.",
        "",
    ]

    for metric in ("tokens", "headings"):
        lines.append(metric.upper())
        lines.append("")

        for key, title, _, _ in METHODS:
            single = results[metric][key]["single"]
            reused = results[metric][key]["reused"]

            difference = reused["median"] - single["median"]

            lines.extend([
                f"{title}:",
                f"  Single median: {single['median']}",
                f"  Cross-repository median: {reused['median']}",
                f"  Median difference: {difference}",
                f"  Single weighted count: {single['n']}",
                f"  Cross-repository weighted count: {reused['n']}",
                "",
            ])

    lines.extend([
        "INTERPRETATION LIMITATIONS",
        "",
        "Repository weights count distinct repository presences.",
        "Occurrence weights count recorded file occurrences.",
        "These do not measure actual AI-agent loading frequency.",
        "Differences in weighted medians do not establish causation.",
    ])

    path = OUTPUTS / "distribution_figure_notes.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Saved:", path.relative_to(PHASE4))


def main():
    if not INPUT.exists():
        raise FileNotFoundError(INPUT)

    if not STATS.exists():
        raise FileNotFoundError(STATS)

    results = json.loads(STATS.read_text(encoding="utf-8"))

    con = duckdb.connect()

    try:
        for metric in ("tokens", "headings"):
            print(f"Preparing {metric} distribution...", flush=True)
            data = load_distribution(con, metric)
            create_figure(metric, data)
    finally:
        con.close()

    write_accessible_notes(results)
    print("STATUS: Distribution figures completed.")


if __name__ == "__main__":
    main()
