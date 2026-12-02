# RQ2 Phase 4: Statistical and Weighted Analysis

Prepared by: Rifat Rahman Khan

Course: SSW625
Project: A Data-Driven Analysis of Skill Reuse and Instruction Complexity in GitSkills

## Purpose

This folder contains the Phase 4 extensions to Research Question 2 (RQ2).

RQ2 compares the instruction characteristics of SKILL.md contents
found in one repository with those found across multiple repositories.

The Phase 4 work was completed by Rifat Rahman Khan.

It extends the validated Phase 3 analysis with:
- Cliff's delta effect sizes
- Content-weighted comparisons
- Occurrence-weighted comparisons
- Repository-weighted comparisons
- Empirical cumulative distribution plots
- Bootstrap 95% confidence intervals
- Automated statistical tests

## Dataset

Source: https://huggingface.co/datasets/mvaccargiu/gitskills

Dataset revision:
ebab17454a7c236f8f26b183567f1a126f42e3f8

Original dataset:
- 31 Parquet files
- 3,797,117 file occurrences
- 1,877,981 distinct content hashes

Groups:
- Single-repository: 1,571,893 distinct contents
- Cross-repository: 306,088 distinct contents

See dataset_provenance.txt for additional details.

## Software Environment

Python: 3.10.18

Package versions are pinned in requirements.txt.

## Analysis Methods

Content-weighted analysis counts each distinct content hash once.

Occurrence-weighted analysis uses the number of recorded file
occurrences as the weight for each distinct content.

Repository-weighted analysis uses the number of distinct repositories
containing each content as its weight.

Cliff's delta compares the distributions of distinct contents.
Positive values indicate that cross-repository contents tend to
have larger measurements.

The bootstrap confidence intervals use 400 stratified resamples
with random seed 625. They apply to the distinct-content comparison.

## Main Results

Instruction tokens:

- Content-weighted medians: 1,206 single; 1,257 cross-repository
- Occurrence-weighted medians: 1,213 single; 1,507 cross-repository
- Repository-weighted medians: 1,206 single; 1,490 cross-repository
- Cliff's delta: 0.032880
- Cliff's delta 95% CI: [0.030709, 0.035235]
- Distinct-content median difference: 51 tokens
- Median difference 95% CI: [44.975, 58.0] tokens

Markdown headings:

- Content-weighted medians: 11 single; 12 cross-repository
- Occurrence-weighted medians: 11 single; 14 cross-repository
- Repository-weighted medians: 11 single; 14 cross-repository
- Cliff's delta: 0.140919
- Cliff's delta 95% CI: [0.138898, 0.143010]
- Distinct-content median difference: 1 heading
- Median difference 95% CI: [1, 1] headings

The differences are relatively small when counting distinct contents.
They become larger when repository presences or file occurrences
are used as weights.

## Folder Structure

code/
  check_inputs.py
  build_metrics_table.py
  statistical_analysis.py
  distribution_plots.py
  confidence_intervals.py

outputs/
  metrics_per_content.parquet
  statistical_results.json
  statistical_results.txt
  confidence_intervals.json
  confidence_intervals_log.txt
  distribution_figure_notes.txt
  distribution_run_log.txt
  test_results.txt
  input_inventory.txt
  metrics_validation.txt
  environment_versions.txt
  dataset_revision_check.txt
  reproducibility_inspection.txt

figures/
  rq2_tokens_distributions.png
  rq2_headings_distributions.png

tests/
  test_statistical_analysis.py

requirements.txt
dataset_provenance.txt
README.md

## Reproducing Phase 4

Run commands from the repository root (the folder containing
`RQ2_experiment_phase4` and `RQ2_experiment_full_data`). On Windows,
use `python` instead of `python3` if that is your installed command.
Use a separate virtual environment for the pinned RQ2 dependencies.

Before running the analysis, download `RQ2_metrics_per_content.zip` from
[the data release](https://github.com/Rymarmar/ssw625-group6-gitskills/releases/tag/phase4-data-v1)
and extract `metrics_per_content.parquet` into `RQ2_experiment_phase4/outputs/`.

Install dependencies if needed:

python3 -m pip install -r RQ2_experiment_phase4/requirements.txt

Run the statistical analysis:

python3 RQ2_experiment_phase4/code/statistical_analysis.py

Generate distribution figures:

python3 RQ2_experiment_phase4/code/distribution_plots.py

Calculate confidence intervals:

python3 RQ2_experiment_phase4/code/confidence_intervals.py

Run automated tests:

python3 -m unittest discover -s RQ2_experiment_phase4/tests -p 'test_*.py' -v

The statistical, plotting, and confidence-interval scripts use the separately
downloaded `outputs/metrics_per_content.parquet` file. The six automated tests
use small constructed inputs and saved artifacts; passing them does not
independently reproduce the full analysis.

The measurement table contains no original skill texts and cannot substitute
for reading those texts during manual validation.

## Rebuilding the Measurement Table

The combined measurement table was created from validated Phase 3
individual-content measurements.

To rebuild it, the following original files must also be available:

RQ2_experiment_full_data/rq2_outputs/full_dataset/_work/per_part_metrics/
RQ2_experiment_full_data/rq2_outputs/full_dataset/_work/reuse_counts.duckdb

Run:

python3 RQ2_experiment_phase4/code/check_inputs.py

python3 RQ2_experiment_phase4/code/build_metrics_table.py

The build script reuses an existing combined output if it is present.
It does not overwrite the original Phase 3 measurements.

## Validation

Six Phase 4 automated tests passed.

The tests cover Cliff's delta, weighted summaries, saved statistical
results, and PNG file signatures.

## Limitations

Instruction tokens and heading counts are indicators of instruction
size and structure, not complete measures of semantic complexity.

Repository and occurrence weights represent dataset presence.
They do not measure actual AI-agent loading frequency.

Weighted differences do not establish causation.

Bootstrap confidence intervals assume independent distinct contents
within each reuse group. Related or copied contents may violate
this assumption.

## Manual validation

The submitted RQ2 evaluation includes four selected examples illustrating
repetition-detector behavior. The records are in
`../RQ2_experiment_full_data/rq2_outputs/example_audit/`.
These examples are qualitative checks, not a random validation sample, and
do not establish overall precision, recall, or accuracy.

Additional random manual validation was not completed for this submission.
A future evaluation should review files both with and without detected
repetition against the original SKILL.md text.

The exploratory false positive is not a false positive of the corrected
detector. The false-negative example uses a broader repeated-list criterion
than exact paragraph matching.

## Attribution

The Phase 4 RQ2 statistical analysis, weighted comparisons,
distribution plots, confidence intervals, reproducibility
documentation, and associated validation work were completed
by Rifat Rahman Khan.
