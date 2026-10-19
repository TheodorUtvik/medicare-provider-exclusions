"""Features computed from one billing year's CMS row (and its peers in the same year) only.

Baseline set (notebook 03). Features v1 (week 42) will extend this file.
- Logs, because billing amounts span several orders of magnitude (notebook 01, section 2d).
- Peer percentiles: rank within (provider type, billing year), 0-1. Computed inside each year, so a test
  year's percentiles never use another year's data.
"""
import numpy as np
import pandas as pd

PEER_GROUP = ["billing_year", "Rndrng_Prvdr_Type"]

# Inputs needed from the panel.
BASE_INPUTS = ["Rndrng_NPI", "billing_year", "Rndrng_Prvdr_Type", "Rndrng_Prvdr_Ent_Cd", "Tot_Benes", "Tot_Srvcs",
               "Tot_Mdcr_Pymt_Amt", "Tot_HCPCS_Cds", "Tot_Sbmtd_Chrg", "Tot_Mdcr_Alowd_Amt",
               "Bene_Avg_Risk_Scre", "Bene_Avg_Age"]

# Continuous baseline features (logs and raw); each also gets a peer percentile.
# Total payment and total services are left out on purpose: log(payment per patient) = log(payment) - log(patients),
# so all three together are perfectly collinear and a linear model's coefficients become meaningless (notebook 03,
# first run). Patients and the two per-patient ratios carry the same information.
LOG_FEATURES = ["log_benes", "log_pay_per_bene", "log_srv_per_bene", "log_hcpcs_codes", "log_charge_to_allowed"]
RAW_FEATURES = ["risk_score", "avg_age"]
FLAG_FEATURES = ["is_org"]
BASE_FEATURES = LOG_FEATURES + RAW_FEATURES + FLAG_FEATURES
PCT_FEATURES = [f"pct_{c}" for c in LOG_FEATURES + RAW_FEATURES]


def base_features(panel):
    """The baseline feature table, same row order as `panel`."""
    f = pd.DataFrame(index=panel.index)
    benes = panel["Tot_Benes"].astype("float64")
    f["log_benes"] = np.log1p(benes)
    f["log_pay_per_bene"] = np.log1p(panel["Tot_Mdcr_Pymt_Amt"] / benes)
    f["log_srv_per_bene"] = np.log1p(panel["Tot_Srvcs"] / benes)
    f["log_hcpcs_codes"] = np.log1p(panel["Tot_HCPCS_Cds"].astype("float64"))
    f["log_charge_to_allowed"] = np.log(panel["Tot_Sbmtd_Chrg"].astype("float64") / panel["Tot_Mdcr_Alowd_Amt"])
    f["risk_score"] = panel["Bene_Avg_Risk_Scre"].astype("float64")
    f["avg_age"] = panel["Bene_Avg_Age"].astype("float64")
    f["is_org"] = (panel["Rndrng_Prvdr_Ent_Cd"] == "O").astype("float64")

    groups = [panel[c] for c in PEER_GROUP]
    for c in LOG_FEATURES + RAW_FEATURES:
        f[f"pct_{c}"] = f[c].groupby(groups, observed=True).rank(pct=True)
    return f.astype("float32")


# ---------------------------------------------------------------------------------------------------------------
# Features v1 (notebook 03b, proposed 2026-10-16). Adds, on top of the baseline set:
# - drug_share: share of the provider's Medicare payment that is for drugs (Part B drugs, e.g. infusions), and
#   log_med_pay_per_bene: the non-drug (medical) payment per patient. Drug-heavy specialties look extreme on raw
#   payment per patient whatever they do (notebook 03 §5e); the split separates "expensive drugs" from "bills a lot".
#   CMS suppresses the drug or medical part when it covers fewer than 11 patients (flag '*'); the other part is then
#   counter-suppressed ('#'). A '*' part is tiny, so it is set to 0 (drug '*' -> share 0, medical '*' -> share 1).
# - dual_share: share of patients also on Medicaid (low income). Missing when CMS suppresses the counts (~26%);
#   left as NaN for the model's imputer, which adds a missing flag.
# - d_*: year-over-year change against the provider's own previous billing year (t-1 only, so it only looks
#   backwards). NaN when the provider did not bill in t-1.
# Peer percentiles (within specialty and year) for drug_share, log_med_pay_per_bene and dual_share.
# Specialty itself is not a column here: the model one-hot encodes Rndrng_Prvdr_Type from the panel.

V1_INPUTS = BASE_INPUTS + ["Drug_Mdcr_Pymt_Amt", "Drug_Sprsn_Ind", "Med_Sprsn_Ind", "Bene_Dual_Cnt", "Bene_Ndual_Cnt"]
NEW_FEATURES = ["drug_share", "log_med_pay_per_bene", "dual_share"]
YOY_BASE = ["log_benes", "log_pay_per_bene", "log_srv_per_bene"]
YOY_FEATURES = [f"d_{c}" for c in YOY_BASE]
V1_FEATURES = BASE_FEATURES + PCT_FEATURES + NEW_FEATURES + [f"pct_{c}" for c in NEW_FEATURES] + YOY_FEATURES


def drug_share(panel):
    """Share of Medicare payment that is for drugs, 0-1, with CMS suppression resolved (see the note above)."""
    total = panel["Tot_Mdcr_Pymt_Amt"].astype("float64")
    share = (panel["Drug_Mdcr_Pymt_Amt"].astype("float64") / total.where(total > 0)).clip(0, 1)
    share = share.mask(panel["Drug_Sprsn_Ind"].astype("object") == "*", 0.0)
    share = share.mask(panel["Med_Sprsn_Ind"].astype("object") == "*", 1.0)
    return share.fillna(0.0)


def year_over_year(panel, values):
    """values[c] minus the same provider's value in billing year t-1 (NaN if they did not bill in t-1)."""
    key = pd.DataFrame({"npi": panel["Rndrng_NPI"].to_numpy(), "year": panel["billing_year"].to_numpy().astype(int)})
    cur = pd.concat([key, values.reset_index(drop=True)], axis=1)
    prev = cur.copy()
    prev["year"] += 1                                     # last year's row, keyed to this year
    merged = cur[["npi", "year"]].merge(prev, on=["npi", "year"], how="left")
    out = pd.DataFrame({f"d_{c}": values[c].to_numpy() - merged[c].to_numpy() for c in values.columns},
                       index=panel.index)
    return out


def v1_features(panel):
    """Features v1, same row order as `panel` (which must hold V1_INPUTS)."""
    f = base_features(panel).astype("float64")
    benes = panel["Tot_Benes"].astype("float64")
    f["drug_share"] = drug_share(panel)
    f["log_med_pay_per_bene"] = np.log1p(panel["Tot_Mdcr_Pymt_Amt"] * (1 - f["drug_share"]) / benes)
    dual, ndual = panel["Bene_Dual_Cnt"].astype("float64"), panel["Bene_Ndual_Cnt"].astype("float64")
    f["dual_share"] = dual / (dual + ndual)
    groups = [panel[c] for c in PEER_GROUP]
    for c in NEW_FEATURES:
        f[f"pct_{c}"] = f[c].groupby(groups, observed=True).rank(pct=True)
    f = pd.concat([f, year_over_year(panel, f[YOY_BASE])], axis=1)
    return f[V1_FEATURES].astype("float32")

# The feature set used by the models from notebook 04 on (decided 2026-10-19, decisions.md): features v1 without
# the dual-eligible share, which concentrated the list on providers with low-income patients at no gain (notebook
# 03b §6c). Specialty one-hot is added by the model pipeline where used.
MODEL_FEATURES = [c for c in V1_FEATURES if "dual" not in c]
