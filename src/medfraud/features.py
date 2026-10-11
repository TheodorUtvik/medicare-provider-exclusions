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
