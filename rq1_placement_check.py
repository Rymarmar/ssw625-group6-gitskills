"""Check the automated collection/mirror rule against the manual placement labels.

Phase 3 reported two numbers that seemed to disagree:
  * manual coding: 25 of the 40 reused contents (groups A and B) were labelled
    collection/mirror;
  * automated rule (code/rq1_extra.py): only 5.4% of all files and 3.4% of the
    top-100 files sit in collection/mirror paths (full dataset).
This script compares several rules on the same contents and on all files:
  path        - the Phase 3 rule: keyword in the file path, agent config folders
                (.claude/, .agents/, ...) excluded;
  name        - the same keywords in the file path OR the repository name;
  name+sizeN  - name rule, OR a repository that holds at least N SKILL.md files.
Run after: python code/rq1_reuse.py sample <db>   (or fetch, for the full dataset)
Usage: python code/rq1_placement_check.py [data/occ.parquet] [out_dir]
The coders labelled the sample, so the columns that compare with the manual
labels are most meaningful on the sample. The file shares are valid on both inputs."""
import sys
import duckdb
import pandas as pd

OCC = sys.argv[1] if len(sys.argv) > 1 else "data/occ.parquet"
OUT = sys.argv[2] if len(sys.argv) > 2 else "results/rq1"
MANUAL = "results/rq1/manual_final.csv"      # adjudicated codes (Q3 = placement pattern)
CODING = "results/rq1/manual_coding.csv"     # holds the file_sha of each coded content
KW = "awesome|mirror|collection|vendor|third_party|external"
SIZES = (50, 200, 1000)

con = duckdb.connect()
con.sql(f"CREATE VIEW occ AS SELECT repo_full_name, path, file_sha FROM '{OCC}'")
size_cols = ",\n".join(f"(name_rule OR n_skill_files >= {n}) AS \"name+size{n}\"" for n in SIZES)
con.sql(f"""
  CREATE TABLE f AS
  WITH s AS (SELECT repo_full_name, count(*) AS n_skill_files FROM occ GROUP BY 1),
  b AS (
    SELECT o.*, s.n_skill_files,
      (NOT regexp_matches(o.path, '^\\.[a-z]+/')
       AND regexp_matches(lower(o.path), '{KW}'))                       AS path_rule,
      (regexp_matches(lower(o.path), '{KW}')
       OR regexp_matches(lower(o.repo_full_name), '{KW}'))              AS name_rule
    FROM occ o JOIN s USING (repo_full_name))
  SELECT *, {size_cols} FROM b""")
RULES = ["path_rule", "name_rule"] + [f"name+size{n}" for n in SIZES]

man = pd.read_csv(MANUAL, dtype=str).merge(pd.read_csv(CODING, dtype=str)[["id", "file_sha"]], on="id")
man = man[man.group.str[0].isin(["A", "B"])]
man["coll"] = man.Q3 == "collection/mirror"
con.register("man", man[["id", "name", "Q3", "coll", "file_sha"]])

# Per coded content: number of copies each rule flags
agg = ", ".join(f'sum("{r}"::INT)::INT AS "{r}"' for r in RULES)
per = con.sql(f"""SELECT m.id::INT AS id, m.name, m.Q3 AS manual_label, m.coll,
                         count(*) AS copies, count(DISTINCT f.repo_full_name) AS n_repos, {agg}
                  FROM man m JOIN f USING (file_sha) GROUP BY ALL ORDER BY id""").df()
per.drop(columns="coll").to_csv(f"{OUT}/placement_check.csv", index=False)

# Summary: one row per rule
top100 = con.sql("""SELECT file_sha FROM occ GROUP BY file_sha
                    ORDER BY count(DISTINCT repo_full_name) DESC, count(*) DESC, file_sha
                    LIMIT 100""").df().file_sha.tolist()
con.register("top", pd.DataFrame({"file_sha": top100}))
rows = []
c, o = per[per.coll], per[~per.coll]
for r in RULES:
    shares = con.execute(f"""SELECT round(100.0 * avg("{r}"::INT), 1) AS a,
                                round(100.0 * avg("{r}"::INT) FILTER (WHERE file_sha IN (SELECT file_sha FROM top)), 1) AS t
                         FROM f""").fetchone()
    rows.append({"rule": r,
                 f"coll_found_of_{len(c)}": int((c[r] > 0).sum()),
                 f"other_found_of_{len(o)}": int((o[r] > 0).sum()),
                 "coll_mean_pct_copies": round(100 * (c[r] / c.copies).mean(), 1),
                 "other_mean_pct_copies": round(100 * (o[r] / o.copies).mean(), 1),
                 "pct_all_files": shares[0], "pct_top100_files": shares[1]})
summary = pd.DataFrame(rows)
summary.to_csv(f"{OUT}/placement_rules.csv", index=False)

missed = per[per.coll & (per.name_rule == 0)]
text = (f"Input: {OCC}\n"
        f"Coded reused contents: {len(per)} ({len(c)} labelled collection/mirror)\n\n"
        + summary.to_string(index=False) + "\n\n"
        + "collection/mirror contents not found by name_rule: "
        + ", ".join(f"{r.id} {r['name'] if isinstance(r['name'], str) else '(no name)'}"
                    for _, r in missed.iterrows()) + "\n")
open(f"{OUT}/placement_check.txt", "w").write(text)
print(text)
