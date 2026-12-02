"""Why does the location effect reverse between files and contents?
Compares repositories with many SKILL.md files (>= 50) with all other repositories:
which location class their files fall into, and how often their files are cross-repository.
Run after: python code/rq1_reuse.py sample <db>   (or fetch, for the full dataset)
Usage: python code/rq1_location_bundles.py [data/occ.parquet] [out.txt]"""
import sys
import duckdb

OCC = sys.argv[1] if len(sys.argv) > 1 else "data/occ.parquet"
OUT = sys.argv[2] if len(sys.argv) > 2 else None
BIG = 50

con = duckdb.connect()
con.sql(f"""
  CREATE TABLE f AS
  WITH o AS (SELECT repo_full_name, file_sha, location_class FROM '{OCC}'),
  s AS (SELECT repo_full_name, count(*) >= {BIG} AS big FROM o GROUP BY 1),
  g AS (SELECT file_sha, count(DISTINCT repo_full_name) > 1 AS cross_repo FROM o GROUP BY 1)
  SELECT o.location_class, s.big, g.cross_repo
  FROM o JOIN s USING (repo_full_name) JOIN g USING (file_sha)""")
by_class = con.sql("""
  SELECT CASE WHEN big THEN 'repos with 50+ SKILL.md' ELSE 'other repos' END AS repos,
         count(*) AS files,
         round(100.0 * avg((location_class = 'canonical')::INT), 1)  AS pct_canonical,
         round(100.0 * avg((location_class = 'skills-dir')::INT), 1) AS pct_skills_dir,
         round(100.0 * avg((location_class = 'other')::INT), 1)      AS pct_other,
         round(100.0 * avg(cross_repo::INT), 1)                       AS pct_cross_repo
  FROM f GROUP BY big ORDER BY big DESC""").df()
share = con.execute("""SELECT round(100.0 * avg(big::INT), 1) FROM f WHERE location_class = 'other'""").fetchone()[0]
text = (f"Input: {OCC}\n" + by_class.to_string(index=False) +
        f"\nShare of 'other' files that are in repos with {BIG}+ SKILL.md files: {share}%\n")
print(text)
if OUT:
    open(OUT, "w").write(text)
