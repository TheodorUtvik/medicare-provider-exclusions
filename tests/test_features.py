"""Checks that features only use the provider's own year (and, for changes, the year before)."""
import numpy as np
import pandas as pd
import pytest

from medfraud.features import base_features, drug_share, year_over_year


def toy_panel():
    return pd.DataFrame({
        "Rndrng_NPI": ["A", "B", "A", "B", "C"],
        "billing_year": [2015, 2015, 2016, 2016, 2016],
        "Rndrng_Prvdr_Type": ["X", "X", "X", "X", "X"],
        "Rndrng_Prvdr_Ent_Cd": ["I", "I", "I", "O", "I"],
        "Tot_Benes": [100, 100, 100, 100, 100],
        "Tot_Srvcs": [100, 300, 500, 200, 100],
        "Tot_Mdcr_Pymt_Amt": [1000.0, 2000.0, 9000.0, 3000.0, 1000.0],
        "Tot_HCPCS_Cds": [5, 5, 5, 5, 5],
        "Tot_Sbmtd_Chrg": [2000.0, 2000.0, 2000.0, 2000.0, 2000.0],
        "Tot_Mdcr_Alowd_Amt": [1000.0, 1000.0, 1000.0, 1000.0, 1000.0],
        "Bene_Avg_Risk_Scre": [1.0, 1.0, 1.0, 1.0, 1.0],
        "Bene_Avg_Age": [70.0, 70.0, 70.0, 70.0, 70.0],
    })


def test_peer_percentiles_stay_within_their_year():
    p = toy_panel()
    before = base_features(p).loc[p["billing_year"] == 2015, "pct_log_pay_per_bene"].to_numpy()
    p.loc[p["billing_year"] == 2016, "Tot_Mdcr_Pymt_Amt"] *= 1000   # change only the other year
    after = base_features(p).loc[p["billing_year"] == 2015, "pct_log_pay_per_bene"].to_numpy()
    assert np.array_equal(before, after)


def test_year_over_year_uses_only_the_previous_year():
    p = toy_panel()
    v = pd.DataFrame({"x": [1.0, 2.0, 5.0, 3.0, 9.0]}, index=p.index)
    d = year_over_year(p, v)["d_x"]
    assert np.isnan(d.iloc[0]) and np.isnan(d.iloc[1])   # 2015: no 2014 rows
    assert d.iloc[2] == 4.0 and d.iloc[3] == 1.0          # A: 5-1, B: 3-2
    assert np.isnan(d.iloc[4])                            # C did not bill in 2015


def test_year_over_year_ignores_a_gap_year():
    p = toy_panel().iloc[[0, 2]].copy()
    p["billing_year"] = [2014, 2016]                      # A skipped 2015
    d = year_over_year(p, pd.DataFrame({"x": [1.0, 5.0]}, index=p.index))["d_x"]
    assert d.isna().all()


def test_drug_share_resolves_suppression():
    p = pd.DataFrame({
        "Tot_Mdcr_Pymt_Amt": [100.0, 100.0, 100.0, 0.0],
        "Drug_Mdcr_Pymt_Amt": [25.0, np.nan, np.nan, 0.0],
        "Drug_Sprsn_Ind": [None, "*", "#", None],
        "Med_Sprsn_Ind": [None, "#", "*", None],
    })
    assert list(drug_share(p)) == pytest.approx([0.25, 0.0, 1.0, 0.0])
