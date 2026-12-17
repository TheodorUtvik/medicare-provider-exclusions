# Predicting Medicare provider exclusions from billing data

Can billing data show which US Medicare providers will later be excluded for fraud? This project ranks about a
million providers a year by their risk of a fraud-related exclusion within the next three years, using only how
they billed Medicare in the current year. It is a binary classification problem with a base rate of roughly
1 in 10,000, built and evaluated with scikit-learn.

**Full write-up:** [`report/report.pdf`](report/report.pdf) (34 pages). The notebooks reproduce every number in it.

## Result

Models were fitted on 2013 up to three years before each test year. The final models were frozen before the
last two billing years (2021 and 2022) were scored, and those years were scored exactly once.

| Method | Recall in top 1% of list | Recall in top 5% of list |
|---|---|---|
| Rule: payment per patient, ranked within specialty | 9.2% [5.8, 12.8] | 23.9% [19.2, 28.7] |
| Logistic regression (benchmark) | 23.1% [18.4, 28.3] | 45.4% [39.8, 51.8] |
| Random forest (headline) | 24.7% [19.6, 29.7] | 44.4% [38.8, 50.5] |

Recall is the share of later-excluded providers caught by auditing the top of the list. Brackets are 95%
paired bootstrap intervals, mean of the two test years.

<img src="docs/lockbox_recall_curve.png" alt="Recall against share of providers audited on the 2021-2022 test years" width="640">

- Both models find about twice as many later-excluded providers as the peer-percentile rule, and nearly three
  times as many in the top 1%. A top-5% list is roughly 48,000–62,000 providers long (depending on the year) and holds one later-excluded provider
  per roughly 1,000 reviews, against one per roughly 8,900 for a random list.
- The random forest and the regularised logistic regression cannot be told apart statistically, so the simpler
  logistic regression is the one the report recommends. Gradient boosting was tuned too and did not beat either.
- The strongest signal for both models is change from the provider's own previous year, followed by services
  and payment per patient compared with specialty peers.
- Part of that signal is billing that is already collapsing, which may mean an investigation under way. Among
  providers whose total payment fell by more than half, recall is about twice as high as for the rest
  (notebook 07f).
- The label is an exclusion, not proven fraud. It covers detected cases only, positives are few (114 to 153 per
  year), and recall differs between provider groups. The ranking can prioritise reviews. It is not evidence
  against anyone.

## How it is evaluated

Rolling-origin validation with a three-year gap, because the label of a billing year is not settled until three
years later. All choices (features, settings, model family) were made on validation years 2018–2020. The test
years 2021–2022 are the lockbox: `results/lockbox_record.json` holds the first scoring, and notebook 05 stops if
a later run does not reproduce it.

<img src="docs/validation_timeline.png" alt="Training, gap and test years for each fold" width="640">

Other safeguards: a leakage audit of the panel (notebook 02), features that only look backwards in time, paired
bootstrap intervals (also clustered by provider, notebook 07b), and robustness checks on the label definition
(notebook 06).

## Data

| Source | Dataset | Used for |
|---|---|---|
| HHS Office of Inspector General | [LEIE, `UPDATED.csv`](https://oig.hhs.gov/exclusions/exclusions_list.asp) | Labels: providers excluded from federal health programs, with reason and date |
| CMS | [Medicare Physician & Other Practitioners, by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider), 2013–2023 | Features: Part B billing per provider (NPI) and year |

Both are US government public data. The panel has 10,972,714 provider-years (2013–2022), of which 1,359 are
positive, from 712 distinct providers. Names and addresses are never loaded.

The downloads (about 5 GB) are not in the repository. Each one has a committed `.meta.json` with its URL,
download time, size and SHA-256. LEIE and the 2023 CMS file were downloaded on 2026-09-24 (LEIE version last
modified 2026-09-10), the other CMS years on 2026-09-30. The exclusion list is replaced monthly, so a fresh
download gives slightly different counts.

## Reproduce

Python 3.12.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name predictive-modelling \
    --display-name "Python 3.12 (predictive-modelling)"
```

Download and convert the CMS files for billing years 2013–2023 (notebook 01 fetches the exclusion list):

```bash
PYTHONPATH=src .venv/bin/python -m medfraud.data 2013 2023
```

Then run the notebooks in order with the **Python 3.12 (predictive-modelling)** kernel (`.venv/bin/jupyter lab`).
Notebook 02 builds the panel, which can also be built with `PYTHONPATH=src .venv/bin/python -m medfraud.panel`.
Tests:

```bash
.venv/bin/python -m pytest -q tests
```

## Notebooks

| Notebook | What it does |
|---|---|
| `01_medicare_fraud_explore` | Explores the exclusion list (labels) and the CMS 2023 billing file (features), joins them on NPI and counts positives per billing year. No models. |
| `02_build_panel` | Builds the modelling panel (one row per provider and billing year, 2013–2022) with the label, the validation folds and a leakage audit. |
| `03_baselines` | Random order, two peer-percentile rules and two logistic regressions on the validation folds. PR-AUC, ROC-AUC and recall at the top 0.1%, 1% and 5% of the list. |
| `03b_features_v1` | Adds drug vs medical payments, year-over-year change and specialty. Paired bootstrap intervals, fairness and "already in trouble" checks. |
| `04_random_forest` | Checks that subsampling negatives does no harm, tunes the logistic regression's penalty and a random forest, and compares them. |
| `04b_gradient_boosting` | Tunes gradient boosting (also beyond the grid's edge) and compares all three model families. |
| `04c_forest_sensitivity` | Moves each setting of the chosen forest one at a time, with a decision rule fixed in advance. |
| `05_final_evaluation` | Scores the frozen models once on the lockbox years 2021–2022. |
| `06_interpretation` | Permutation importance by feature group, recall by provider group (specialty, state, rural/urban, individual/organisation, low-income share) and label-definition robustness. |
| `07_bootstrap_check` | Whether 500 or 1,000 bootstrap replicates are enough. |
| `07b_clustered_bootstrap` | Intervals that resample whole providers instead of rows. |
| `07c_first_year_flag` | A separate column for the first panel year, so the missing-value flag means only "new or returning provider". |
| `07d_drop_late_rows` | How many training rows the late-excluded label variant removes. |
| `07e_exclusion_funnel` | Counts from the 84,001 exclusion-list rows down to the 712 positive providers. |
| `07f_shrinking_billing` | Test-year recall for providers whose billing fell by more than half, and for exclusions that came after the year's data could have been used. |

Notebooks 07 to 07f only check or describe. None of them changes a model or a reported result.

## Code layout

| Path | What |
|---|---|
| `src/medfraud/` | Code shared by the notebooks: data download with provenance and conversion to Parquet (`data.py`), the panel, label and folds (`panel.py`), features (`features.py`), ranking metrics and the paired bootstrap (`evaluate.py`), negative subsampling (`train.py`), the frozen models (`models.py`), and the writers for report figures, tables and number macros (`report.py`). |
| `tests/` | Unit tests for the metrics, the bootstrap, the features (no cross-year leakage) and the validation folds. |
| `report/` | LaTeX source of the report. `figures/` and `tables/` are written by the notebooks, so no number in the PDF is typed by hand. Build with `tectonic -X compile report/main.tex` (needs biber 2.17). |
| `data/raw/*.meta.json` | Provenance records of the downloads. |
| `results/lockbox_record.json` | The first scoring of the test years. |
| `GLOSSARY.md` | Terms, abbreviations and data columns in plain language (NPI, LEIE, HCPCS, the CMS and LEIE columns). |

## Notes

Written with Claude Code (Anthropic), which wrote the code, notebooks and tests. The report describes what was
used and how it was checked. Released under the [MIT License](LICENSE). The data belongs to its publishers and is
public US government data.
