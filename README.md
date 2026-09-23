# Kommune Debt Watch

MST0052 Predictive Modelling with Machine Learning (BI, Fall 2026), semester project.

Forecast next year's share of households with debt more than 3× income, per Norwegian
kommune, from this year's public data. Classical ML only (scikit-learn).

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
| `01_explore.ipynb` | Exploration of SSB 08781 (target) and 06035 (house prices). No models. |
| `data/raw/` | Cached SSB API responses (raw JSON) and the exact query used for each. Delete a file, or call with `refresh=True`, to re-fetch. |

## Data sources

| Source | Table | Used for |
|---|---|---|
| Statistics Norway (SSB) | [08781](https://data.ssb.no/api/v0/en/table/08781) | Target: share of households with debt > 3× income, kommune, 2004–2024 |
| Statistics Norway (SSB) | [06035](https://data.ssb.no/api/v0/en/table/06035) | Price per m² and number of sales, by dwelling type, kommune, 2002–2024 |

SSB data is published under CC BY 4.0. Cached responses were fetched 2026-09-23.
Reproducibility: pinned direct dependencies in `requirements.txt`, fixed seed (`SEED = 42`),
cached raw data.
