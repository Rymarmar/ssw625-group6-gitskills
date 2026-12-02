"""Build the coding sheet for the 20 most reused contents of the FULL dataset.

Phase 3 coded 50 contents from the public 13,000-content sample, so its "top 20"
were not the full dataset's top 20. This script takes the full top 20 from
results/rq1_full/t4_top50_reused.csv and writes one Excel sheet that each coder
fills in independently (same codebook and columns as Phase 3).

Run after `python code/rq1_reuse.py fetch` (needs the downloaded hf_raw/ files
for the skill text, and data/occ.parquet for the copies).
Usage: python code/make_full_top20_sheet.py [out.xlsx]
"""
import sys
from pathlib import Path
from urllib.parse import quote

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = sys.argv[1] if len(sys.argv) > 1 else "rq1_full_top20_coding_sheet.xlsx"
RAW = "hf_raw/artifacts/train/*.parquet"
OCC = "data/occ.parquet"
TOP = ROOT / "results/rq1_full/t4_top50_reused.csv"
N, SEED, N_EXAMPLES = 20, 625, 8
KW = "awesome|mirror|collection|vendor|third_party|external"
TEMPLATE = "template|starter|boilerplate|scaffold"

top = pd.read_csv(TOP).head(N)
top.insert(0, "id", range(1, N + 1))
con = duckdb.connect()
con.register("top", top[["id", "file_sha"]])

# Skill text and description from one representative file per content
text = con.sql(f"""
    SELECT a.file_sha, any_value(a.description) AS description, any_value(a.content) AS content
    FROM read_parquet('{RAW}') a JOIN top USING (file_sha)
    WHERE a.dedup_primary = 1 GROUP BY 1""").df()

# Facts about where the copies are stored (data only, no suggested code)
con.sql(f"CREATE VIEW occ AS SELECT repo_full_name, path, file_sha FROM '{OCC}'")
facts = con.sql(f"""
    WITH size AS (SELECT repo_full_name, count(*) AS n_files FROM occ GROUP BY 1),
    o AS (SELECT o.*, s.n_files, split_part(o.repo_full_name, '/', 1) AS owner,
                 regexp_extract(o.path, '(^|/)(\\.[a-z]+)/', 2) AS agent_dir
          FROM occ o JOIN size s USING (repo_full_name) JOIN top USING (file_sha)),
    own AS (SELECT file_sha, owner, count(DISTINCT repo_full_name) AS r FROM o GROUP BY 1, 2)
    SELECT file_sha,
      count(*) AS copies,
      count(DISTINCT owner) AS owners,
      (SELECT max(r) FROM own WHERE own.file_sha = o.file_sha) AS max_repos_one_owner,
      sum((agent_dir <> '')::INT) AS in_agent_dir,
      string_agg(DISTINCT nullif(agent_dir, ''), ' ') AS agent_dirs,
      sum((regexp_matches(lower(path), '{KW}') OR regexp_matches(lower(repo_full_name), '{KW}'))::INT) AS collection_name,
      sum((regexp_matches(lower(path), '{TEMPLATE}') OR regexp_matches(lower(repo_full_name), '{TEMPLATE}'))::INT) AS template_name,
      sum((SELECT count(DISTINCT agent_dir) > 1 FROM o x
           WHERE x.file_sha = o.file_sha AND x.repo_full_name = o.repo_full_name AND x.agent_dir <> '')::INT)
        AS in_repo_with_2plus_agent_dirs
    FROM o GROUP BY file_sha""").df()
facts = facts.fillna({"agent_dirs": ""})
for c in facts.columns.drop(["file_sha", "agent_dirs"]):
    facts[c] = facts[c].astype(int)


def summary(r):
    return (f"copies in agent folders: {r.in_agent_dir} of {r.copies} ({r.agent_dirs or '-'})\n"
            f"copies in repos with 2+ agent folders holding it: {r.in_repo_with_2plus_agent_dirs}\n"
            f"copies with awesome/mirror/collection/vendor in path or repo name: {r.collection_name}\n"
            f"copies with template/starter/boilerplate/scaffold in path or repo name: {r.template_name}\n"
            f"distinct owners: {r.owners}; most repos under one owner: {r.max_repos_one_owner}")


# Example locations: a seeded random sample, so the list is not biased to one owner
ex = con.sql(f"""SELECT o.file_sha, o.repo_full_name, o.path FROM occ o JOIN top USING (file_sha)""").df()
ex = (ex.sample(frac=1, random_state=SEED).groupby("file_sha").head(N_EXAMPLES)
        .sort_values(["file_sha", "repo_full_name", "path"]))
loc, link = {}, {}
for sha, d in ex.groupby("file_sha"):
    loc[sha] = "\n".join(f"{r.repo_full_name} : {r.path}" for r in d.itertuples())
    link[sha] = [f"https://github.com/{r.repo_full_name}/blob/HEAD/{quote(r.path)}" for r in d.itertuples()][:2]

s = top.merge(text, on="file_sha", how="left").merge(facts, on="file_sha", how="left")
missing = s[s.content.isna()]
if len(missing):
    sys.exit(f"No skill text found for: {', '.join(missing.name)}. Is hf_raw/ complete?")
sheet = pd.DataFrame({
    "id": s.id,
    "group": "F: full-dataset top-20",
    "name": s["name"],
    "description": s.description,
    "n_repos": s.n_repos,
    "copies": s.occurrences,
    "placement_facts": s.apply(summary, axis=1),
    f"example_locations (repo : path, {N_EXAMPLES} random)": s.file_sha.map(loc),
    "link_1": s.file_sha.map(lambda x: link[x][0]),
    "link_2": s.file_sha.map(lambda x: link[x][1] if len(link[x]) > 1 else ""),
    "content_preview (first 1500 chars)": s.content.str.slice(0, 1500),
    "Q1 skill_type": "",
    "Q2 task_category": "",
    "Q3 placement_pattern": "",
    "Q4 notes": "",
    "file_sha": s.file_sha,
})
codebook = pd.read_csv(ROOT / "results/rq1/manual_codebook.csv")
instructions = pd.DataFrame({"Instructions": [
    "Code every row on your own. Do not look at the other coder's sheet until both are finished.",
    "Fill the four yellow columns (Q1-Q4) using the codebook tab. Pick one code per question.",
    "Q3: give the MAIN placement pattern of the copies. placement_facts lists counts to help; they are not codes.",
    "Open link_1 / link_2 or the full text column if the preview is not enough.",
    "Save as CSV with columns id, group, name, Q1, Q2, Q3, notes for code/manual_agreement.py.",
]})

from openpyxl.styles import Alignment, Font, PatternFill
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    instructions.to_excel(w, sheet_name="instructions", index=False)
    sheet.to_excel(w, sheet_name="coding", index=False)
    codebook.to_excel(w, sheet_name="codebook", index=False)
    pd.DataFrame({"id": s.id, "name": s["name"], "full_text": s.content}).to_excel(w, sheet_name="full_text", index=False)
    w.sheets["instructions"].column_dimensions["A"].width = 120
    ws = w.sheets["coding"]
    for col, wdt in zip("ABCDEFGHIJKLMNOP", (5, 18, 24, 40, 8, 8, 48, 60, 14, 14, 70, 16, 16, 20, 30, 12)):
        ws.column_dimensions[col].width = wdt
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for c in (row[8], row[9]):
            if c.value:
                c.hyperlink, c.value, c.font = c.value, "open on GitHub", Font(color="0563C1", underline="single")
    for c in ws[1]:
        c.font = Font(bold=True)
    for col in "LMNO":
        ws[f"{col}1"].fill = PatternFill("solid", fgColor="FFF2CC")
    ws.freeze_panes = "D2"
    cb = w.sheets["codebook"]
    cb.column_dimensions["A"].width, cb.column_dimensions["B"].width, cb.column_dimensions["C"].width = 18, 40, 80
    ft = w.sheets["full_text"]
    ft.column_dimensions["C"].width = 120
    for row in ft.iter_rows(min_row=2):
        row[2].alignment = Alignment(wrap_text=True, vertical="top")
print(f"Wrote {len(sheet)} rows to {OUT}")
