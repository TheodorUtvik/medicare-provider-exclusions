# Medicare provider fraud

MST0052 Predictive Modelling with Machine Learning (BI, Fall 2026), semester project.

Predict which providers billing US Medicare (doctors, therapists, labs) will be excluded for fraud
within the next three years, from how they bill Medicare today. Binary classification, one row per
provider per billing year. Classical ML only (scikit-learn). Scope approved by the lecturer 2026-09-25.

An earlier idea, Kommune Debt Watch (Norwegian household debt from SSB), was explored in
`01_explore.ipynb` and dropped because "same as last year" left too little for a model to add.

Project notes, decisions and the course wiki live in the Obsidian vault
(`~/Desktop/bi/bi-vault/Predictive Modelling/`), not here. This repo holds code and cached data only.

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
| `02_medicare_fraud_explore.ipynb` | Exploration of the OIG exclusion list (labels) and CMS 2023 Part B billing (features), joined on NPI, plus positives per billing year 2013–2023. No models. |
| `01_explore.ipynb` | Dropped idea: exploration of SSB 08781 (household debt) and 06035 (house prices). No models. |
| `report/` | LaTeX source of the report (`main.tex`, `sections/`, `references.bib`). Text is edited in Overleaf; `figures/` and `tables/` are written by the notebooks and not edited by hand. |
| `data/raw/*.csv` | Large downloads for notebook 02 (~510 MB), **not in git**. The notebook downloads them on first run. Each has a committed `.meta.json` with URL, download time, size and SHA-256. |
| `data/raw/cms_partb_leie_npi_lookup.json` | Cached CMS API answer: which excluded NPIs billed Part B in each year 2013–2023. Tied to the exclusion-list snapshot by SHA-256. |
| `data/raw/ssb_*` | Cached SSB API responses for notebook 01, with the exact query used for each. |

## Data sources

| Source | Dataset | Used for |
|---|---|---|
| HHS Office of Inspector General | [LEIE, `UPDATED.csv`](https://oig.hhs.gov/exclusions/exclusions_list.asp) | Labels: providers excluded from federal health programs, with reason and date. Replaced monthly |
| CMS | [Medicare Physician & Other Practitioners, by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider), 2013–2023 | Features: Part B billing per provider (NPI) and year. 2023 file downloaded; other years via the CMS data API |
| Statistics Norway (SSB) | [08781](https://data.ssb.no/api/v0/en/table/08781), [06035](https://data.ssb.no/api/v0/en/table/06035) | Notebook 01 only (dropped idea) |

LEIE and CMS data are US government public data, free to use. They were downloaded 2026-09-24
(LEIE version last modified 2026-09-10). SSB data is published under CC BY 4.0, fetched 2026-09-23.

Reproducibility: pinned direct dependencies in `requirements.txt`, fixed seed (`SEED = 42`),
cached raw data with provenance files.

## Report

The report is LaTeX, edited on Overleaf. The notebooks save figures to `report/figures/`, tables to `report/tables/`
(`DataFrame.to_latex`), and key in-text numbers as `\newcommand` macros in `report/tables/numbers.tex`, so no
number in the PDF is typed by hand. To check that it compiles locally (optional, `brew install tectonic`):

```bash
tectonic -X compile report/main.tex --outdir /tmp/report-build
```
