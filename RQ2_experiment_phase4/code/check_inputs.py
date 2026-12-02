from pathlib import Path
import csv
import gzip

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data/artifacts"
METRICS_DIR = (
    ROOT
    / "RQ2_experiment_full_data"
    / "rq2_outputs/full_dataset/_work/per_part_metrics"
)

DATABASE = (
    ROOT
    / "RQ2_experiment_full_data"
    / "rq2_outputs/full_dataset/_work/reuse_counts.duckdb"
)

EXPECTED_COLUMNS = [
    "file_sha",
    "repo_count",
    "content_present",
    "body_chars",
    "headings",
    "has_references",
    "tokens",
    "repeated_blocks",
    "repeated_tokens",
]

parquet_files = sorted(DATA_DIR.glob("part-*.parquet"))
metric_files = sorted(METRICS_DIR.glob("part-*.csv.gz"))

parquet_names = {p.stem for p in parquet_files}
metric_names = {
    p.name.removesuffix(".csv.gz")
    for p in metric_files
}

missing = sorted(parquet_names - metric_names)
extra = sorted(metric_names - parquet_names)

bad_headers = []

for path in metric_files:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        header = next(csv.reader(f), [])
    if header != EXPECTED_COLUMNS:
        bad_headers.append(path.name)

print("PHASE 4 INPUT CHECK")
print("Parquet parts:", len(parquet_files))
print("Saved metric parts:", len(metric_files))
print("Reuse database exists:", DATABASE.is_file())
print("Missing metric parts:", missing)
print("Unexpected metric parts:", extra)
print("Files with unexpected columns:", bad_headers)

if (
    parquet_files
    and not missing
    and not extra
    and not bad_headers
    and DATABASE.is_file()
):
    print("STATUS: Input files are ready.")
else:
    print("STATUS: Input files need attention.")
