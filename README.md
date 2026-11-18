# Medicare provider fraud

MST0052 Predictive Modelling with Machine Learning (BI, Fall 2026), semester project.

Predict which providers billing US Medicare (doctors, therapists, labs) will be excluded for fraud
within the next three years, from how they bill Medicare today. Binary classification, one row per
provider per billing year. Classical ML only (scikit-learn). Scope approved by the lecturer 2026-09-25.

An earlier idea, Kommune Debt Watch (Norwegian household debt from SSB), was explored and dropped
because "same as last year" left too little for a model to add. Its notebook and SSB data were removed
on 2026-09-30 and are in the git history (commit `8e39ac5`).

This repo holds the code, the report source and the provenance records of the downloaded data. The
downloaded files themselves are not committed (see Setup and `.gitignore`).

## Setup

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name predictive-modelling \
    --display-name "Python 3.12 (predictive-modelling)"
.venv/bin/jupyter lab
```

Open notebooks with the **Python 3.12 (predictive-modelling)** kernel.

## Contents

| Path | What |
|---|---|
| `01_medicare_fraud_explore.ipynb` | Exploration of the OIG exclusion list (labels) and CMS 2023 Part B billing (features), joined on NPI, plus positives per billing year 2013–2023. No models. |
| `02_build_panel.ipynb` | Builds the modelling panel: one row per provider and billing year 2013–2022 with the label (excluded for fraud within 3 years), the validation folds and a leakage audit. Writes the timeline figure and per-year table for the report. |
| `03_baselines.ipynb` | Baselines on the dev folds 2018–2020: random, two peer-percentile rules, two logistic regressions. PR-AUC, ROC-AUC and recall/precision in the top 0.1/1/5% of providers. Writes the comparison table and two figures for the report. |
| `03b_features_v1.ipynb` | Features v1 (drug vs medical payments, dual share, year-over-year change, specialty) with logistic regression on the dev folds, paired bootstrap 95% CIs against the rule and the baselines, and holes checks (fairness of dual share, "already in trouble" signal). |
| `04_random_forest.ipynb` | Week 43: check that subsampling training negatives does no harm, tune the logistic regression's penalty, tune a random forest, compare with bootstrap CIs, fairness and overfitting checks. |
| `04b_gradient_boosting.ipynb` | Week 44: gradient boosting tuned on the dev folds (including beyond the grid's edge), then rule, logistic regression, forest and boosting side by side with paired bootstrap CIs, seed stability and fairness checks. |
| `04c_forest_sensitivity.ipynb` | Before the model freeze: the chosen forest with one setting changed at a time (trees, max_features up to plain bagging, leaf size, class weights, share of negatives, seeds), with a decision rule fixed in advance. |
| `05_final_evaluation.ipynb` | The lockbox (2021–2022), opened once on 2026-10-27 with the frozen models: results with paired bootstrap CIs, dev vs lockbox, the auditor's view, the risk gradient. `results/lockbox_record.json` holds the first opening; re-runs must match it. |
| `06_interpretation.ipynb` | Reads the frozen models: permutation importance by feature group, recall by provider group (specialty, state, rural/urban, individual/organisation, low-income share) and robustness checks. |
| `07b_clustered_bootstrap.ipynb` | Paired intervals with one bootstrap weight per provider (shared by its rows in every year) next to the row-level ones, validation and test years. Changes no model or reported result. |
| `07c_first_year_flag.ipynb` | Validation years scored again with a separate column for the first panel year (2013), so the missing-value flag means only new or returning providers. |
| `07e_exclusion_funnel.ipynb` | Counts from the 84,001 LEIE rows down to the 712 positive providers (NPI, fraud reason, exclusion window, Part B billing). No models. |
| `07d_drop_late_rows.ipynb` | How many training rows the late-excluded label variant removes, and how many of them were in the 10% sample of negatives. |
| `07f_shrinking_billing.ipynb` | Test-year recall of the frozen models for providers whose payment or patients fell by more than half in the billing year, and for positives excluded after the year's data could be used (1 May of t+2). Refits the frozen models and checks the lockbox record; changes no model. |
| `07_bootstrap_check.ipynb` | Are 500 and 1,000 bootstrap replicates enough? A pool of 5,000 replicates per test year with the original seeds, simulation noise of the interval ends by replicate count, and a decision rule fixed in advance. Changes no model or reported result. |
| `tests/` | Unit tests for the metrics, the bootstrap, the features (no cross-year leakage) and the validation folds: `.venv/bin/python -m pytest -q tests` |
| `GLOSSARY.md` | Every term, abbreviation and data column in plain language (NPI, LEIE, HCPCS, the 81 CMS columns, the LEIE columns). Same file as the wiki's `glossary.md`. |
| `src/medfraud/` | Code shared by the notebooks. `data.py`: download with provenance, CMS URLs per billing year, conversion to Parquet. `panel.py`: the decided label, folds and lockbox guard as constants; builds and loads the panel. `report.py`: writes figures, tables and number macros into `report/`. `features.py`: baseline features and features v1 (logs, ratios, peer percentiles within specialty and year, drug/medical split, year-over-year change). `evaluate.py`: ranking metrics and the paired Poisson bootstrap for confidence intervals. `train.py`: negative subsampling for training and the matching probability correction. `models.py`: the frozen headline and benchmark models. `style.py`: plot style. |
| `report/` | LaTeX source of the report (`main.tex`, `sections/`, `references.bib`). Text is edited in Overleaf; `figures/` and `tables/` are written by the notebooks and not edited by hand. |
| `data/raw/*.csv` | Large downloads (LEIE, CMS Part B 2013–2023, ~5 GB), **not in git**. Fetched on first use by `medfraud.data` (or notebook 01). Each has a committed `.meta.json` with URL, download time, size, SHA-256 and the server's Last-Modified. |
| `data/processed/*.parquet` | Parquet copies of the CMS files (all columns), **not in git**, rebuilt from the raw CSVs. Each `.parquet.meta.json` records the SHA-256 of the CSV it came from. `panel_2013_2022.parquet` is the modelling panel (notebook 02 or `PYTHONPATH=src .venv/bin/python -m medfraud.panel`). |
| `data/raw/cms_partb_leie_npi_lookup.json` | Cached CMS API answer: which excluded NPIs billed Part B in each year 2013–2023. Tied to the exclusion-list snapshot by SHA-256. |

## Data sources

| Source | Dataset | Used for |
|---|---|---|
| HHS Office of Inspector General | [LEIE, `UPDATED.csv`](https://oig.hhs.gov/exclusions/exclusions_list.asp) | Labels: providers excluded from federal health programs, with reason and date. Replaced monthly |
| CMS | [Medicare Physician & Other Practitioners, by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider), 2013–2023 | Features: Part B billing per provider (NPI) and year, one CSV per billing year |

LEIE and CMS data are US government public data, free to use. LEIE and the 2023 CMS file were downloaded
2026-09-24 (LEIE version last modified 2026-09-10), CMS 2013–2022 on 2026-09-30.

To download and convert the CMS files for billing years 2013–2023:

```bash
PYTHONPATH=src .venv/bin/python -m medfraud.data 2013 2023
```

Reproducibility: pinned direct dependencies in `requirements.txt`, fixed seed (`SEED = 42`),
cached raw data with provenance files.

## Report

The report is LaTeX, edited on Overleaf. The notebooks save figures to `report/figures/`, tables to `report/tables/`
(`DataFrame.to_latex`), and key in-text numbers as `\newcommand` macros in `report/tables/numbers.tex`, so no
number in the PDF is typed by hand. To check that it compiles locally (optional, `brew install tectonic`):

```bash
tectonic -X compile report/main.tex --outdir /tmp/report-build
```
