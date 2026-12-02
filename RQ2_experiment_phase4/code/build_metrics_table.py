from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]
PHASE4 = ROOT / "RQ2_experiment_phase4"

METRICS = (
    ROOT / "RQ2_experiment_full_data"
    / "rq2_outputs/full_dataset/_work/per_part_metrics"
)

DATABASE = (
    ROOT / "RQ2_experiment_full_data"
    / "rq2_outputs/full_dataset/_work/reuse_counts.duckdb"
)

OUTPUT = PHASE4 / "outputs/metrics_per_content.parquet"
TEMP = PHASE4 / "outputs/metrics_per_content.partial.parquet"

EXPECTED_CONTENTS = 1_877_981
EXPECTED_OCCURRENCES = 3_797_117
EXPECTED_REUSED = 306_088

def sql_path(path):
    return str(path).replace("'", "''")

def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    if TEMP.exists():
        raise RuntimeError(
            f"Incomplete temporary file exists: {TEMP}"
        )

    con = duckdb.connect(str(DATABASE), read_only=True)

    if not OUTPUT.exists():
        pattern = sql_path(METRICS / "part-*.csv.gz")
        destination = sql_path(TEMP)

        print("Combining Phase 3 measurements...", flush=True)

        con.execute(f"""
            COPY (
                SELECT
                    m.file_sha,
                    r.repo_count,
                    r.occurrence_count,
                    TRY_CAST(m.body_chars AS BIGINT) AS body_chars,
                    TRY_CAST(m.headings AS BIGINT) AS headings,
                    TRY_CAST(m.has_references AS BIGINT) AS has_references,
                    TRY_CAST(m.tokens AS BIGINT) AS tokens,
                    TRY_CAST(m.repeated_blocks AS BIGINT) AS repeated_blocks,
                    TRY_CAST(m.repeated_tokens AS BIGINT) AS repeated_tokens
                FROM read_csv(
                    '{pattern}',
                    header = true,
                    all_varchar = true,
                    compression = 'gzip'
                ) AS m
                INNER JOIN reuse_counts AS r
                    ON m.file_sha = r.file_sha
                WHERE m.content_present = '1'
            )
            TO '{destination}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        TEMP.replace(OUTPUT)

    print("Checking combined measurements...", flush=True)

    result = con.execute("""
        SELECT
            COUNT(*) AS contents,
            COUNT(DISTINCT file_sha) AS unique_hashes,
            SUM(occurrence_count) AS occurrences,
            COUNT(*) FILTER (WHERE repo_count >= 2) AS reused,
            COUNT(*) FILTER (
                WHERE tokens IS NULL
                   OR headings IS NULL
                   OR body_chars IS NULL
                   OR repeated_blocks IS NULL
                   OR repeated_tokens IS NULL
            ) AS missing_measurements
        FROM read_parquet(?)
    """, [str(OUTPUT)]).fetchone()

    labels = [
        "Contents",
        "Unique hashes",
        "File occurrences",
        "Cross-repository contents",
        "Missing measurements",
    ]

    for label, value in zip(labels, result):
        print(f"{label}: {value:,}")

    contents, hashes, occurrences, reused, missing = result

    if (
        contents != EXPECTED_CONTENTS
        or hashes != EXPECTED_CONTENTS
        or occurrences != EXPECTED_OCCURRENCES
        or reused != EXPECTED_REUSED
        or missing != 0
    ):
        raise RuntimeError(
            "Validation failed. Do not use this table for Phase 4."
        )

    print("STATUS: Phase 4 measurement table is ready.")
    print("Saved to:", OUTPUT.relative_to(ROOT))

    con.close()

if __name__ == "__main__":
    main()
