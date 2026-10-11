"""The modelling panel: one row per provider (NPI) and billing year, with the label.

Every design choice here was decided by Theodor on 2026-10-11 and is logged in the wiki's decisions.md:
- label: excluded for a FRAUD_TYPES reason within WINDOW_YEARS after the billing year (all reasons only as a
  robustness label);
- providers excluded before or during the billing year are dropped;
- labels come from NPI matches only (no name matching);
- provider names, street addresses, city, ZIP code and credentials are dropped;
- provider types renamed by CMS in 2016 are mapped to one name (PROVIDER_TYPE_RENAMES; a data fix, not a
  decision);
- validation: rolling origin, expanding training window from 2013, gap = window, dev test years 2018-2020,
  lockbox 2021-2022.

Build from the repo root (about a minute):
    PYTHONPATH=src .venv/bin/python -m medfraud.panel
"""
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from medfraud.data import PROCESSED_DIR, RAW_DIR

# Label definition.
FRAUD_TYPES = {"1128a1", "1128a3", "1128b1", "1128b6", "1128b7", "1128b16", "1128Aa"}
WINDOW_YEARS = 3

# Validation design.
GAP_YEARS = 3                 # train on billing years <= T - GAP_YEARS to test year T
FIRST_YEAR = 2013             # expanding window: training always starts here
DEV_TEST_YEARS = (2018, 2019, 2020)
LOCKBOX_YEARS = (2021, 2022)  # opened once, in week 45
PANEL_YEARS = range(FIRST_YEAR, max(LOCKBOX_YEARS) + 1)

# Personal data, never loaded into the panel: names, street address, city, ZIP code, and credentials
# (free text printed with the name; provider type carries the same information).
PERSONAL_COLUMNS = [
    "Rndrng_Prvdr_Last_Org_Name", "Rndrng_Prvdr_First_Name", "Rndrng_Prvdr_MI", "Rndrng_Prvdr_Crdntls",
    "Rndrng_Prvdr_St1", "Rndrng_Prvdr_St2", "Rndrng_Prvdr_City", "Rndrng_Prvdr_Zip5",
]
# Duplicates of kept columns.
REDUNDANT_COLUMNS = ["Rndrng_Prvdr_State_FIPS", "Rndrng_Prvdr_RUCA_Desc"]
CATEGORY_COLUMNS = [
    "Rndrng_Prvdr_Ent_Cd", "Rndrng_Prvdr_State_Abrvtn", "Rndrng_Prvdr_Cntry", "Rndrng_Prvdr_Type",
    "Rndrng_Prvdr_Mdcr_Prtcptg_Ind", "Drug_Sprsn_Ind", "Med_Sprsn_Ind",
]
# CMS renamed provider types in 2016 (one in 2017). Old name -> the name used from 2016 on, so the same
# specialty has one name in every year. Matched by name and by the yearly counts continuing across the
# switch (notebook 02, section 1c). Genuinely new specialties (e.g. Hospitalist, 2017) are not mapped.
PROVIDER_TYPE_RENAMES = {
    "Allergy/Immunology": "Allergy/ Immunology",
    "Ambulance Service Supplier": "Ambulance Service Provider",
    "Anesthesiologist Assistants": "Anesthesiology Assistant",
    "Audiologist (billing independently)": "Audiologist",
    "CRNA": "Certified Registered Nurse Anesthetist (CRNA)",
    "Cardiac Electrophysiology": "Clinical Cardiac Electrophysiology",
    "Clinical Cardiatric Electrophysiology": "Clinical Cardiac Electrophysiology",
    "Cardiovascular Disease (Cardiology)": "Cardiology",
    "Clinical Psychologist": "Psychologist, Clinical",
    "Psychologist (billing independently)": "Psychologist, Clinical",
    "Colorectal Surgery (formerly proctology)": "Colorectal Surgery (Proctology)",
    "Gynecological/Oncology": "Gynecological Oncology",
    "Hematology/Oncology": "Hematology-Oncology",
    "Independent Diagnostic Testing Facility": "Independent Diagnostic Testing Facility (IDTF)",
    "Mammographic Screening Center": "Mammography Center",
    "Mass Immunization Roster Biller": "Mass Immunizer Roster Biller",
    "Multispecialty Clinic/Group Practice": "Clinic or Group Practice",
    "Obstetrics/Gynecology": "Obstetrics & Gynecology",
    "Occupational therapist": "Occupational Therapist in Private Practice",
    "Oral Surgery (Dentists only)": "Oral Surgery (Dentist only)",
    "Oral Surgery (dentists only)": "Oral Surgery (Dentist only)",
    "Physical Therapist": "Physical Therapist in Private Practice",
    "Portable X-ray": "Portable X-Ray Supplier",
    "Public Health Welfare Agency": "Public Health or Welfare Agency",
    "Radiation Therapy": "Radiation Therapy Center",
    "Registered Dietician/Nutrition Professional": "Registered Dietitian or Nutrition Professional",
    "Unknown Physician Specialty Code": "Undefined Physician type",
    "Unknown Supplier/Provider": "Unknown Supplier/Provider Specialty",
}
# Columns that hold the answer. Never use them as features.
LABEL_COLUMNS = ["y_fraud", "y_any", "fraud_excl_year", "any_excl_year"]

PANEL_PATH = PROCESSED_DIR / "panel_2013_2022.parquet"


def load_exclusions():
    """Per NPI: the year of the first exclusion for any reason, and of the first FRAUD_TYPES exclusion."""
    leie = pd.read_csv(RAW_DIR / "leie_UPDATED.csv", dtype=str, keep_default_na=False,
                       usecols=["NPI", "EXCLTYPE", "EXCLDATE"])
    leie = leie[leie["NPI"].str.fullmatch(r"\d{10}") & (leie["NPI"] != "0000000000")].copy()
    leie["year"] = pd.to_datetime(leie["EXCLDATE"], format="%Y%m%d").dt.year
    leie["fraud_year"] = leie["year"].where(leie["EXCLTYPE"].isin(FRAUD_TYPES))
    excl = leie.groupby("NPI").agg(any_excl_year=("year", "min"), fraud_excl_year=("fraud_year", "min"))
    last_date = pd.to_datetime(leie["EXCLDATE"], format="%Y%m%d").max()
    return excl.astype("Int16"), last_date


def build_panel(years=PANEL_YEARS):
    """Stack the CMS files for `years`, drop personal columns and already-excluded providers, add labels.

    Returns the panel and a per-year table of what was dropped.
    """
    excl, last_date = load_exclusions()
    last_full_year = last_date.year - (0 if (last_date.month, last_date.day) == (12, 31) else 1)
    if max(years) + WINDOW_YEARS > last_full_year:
        raise ValueError(f"Billing year {max(years)} has no complete {WINDOW_YEARS}-year window: "
                         f"the exclusion list ends {last_date:%Y-%m-%d}.")

    parts, dropped = [], []
    for t in years:
        path = PROCESSED_DIR / f"cms_partb_by_provider_{t}.parquet"
        keep = [c for c in pq.read_schema(path).names if c not in PERSONAL_COLUMNS + REDUNDANT_COLUMNS]
        df = pd.read_parquet(path, columns=keep)
        df["Rndrng_Prvdr_Type"] = df["Rndrng_Prvdr_Type"].replace(PROVIDER_TYPE_RENAMES)
        df = df.join(excl, on="Rndrng_NPI")

        already = (df["any_excl_year"] <= t).fillna(False).astype(bool)
        dropped.append({"billing_year": t, "rows_in_file": len(df), "already_excluded": int(already.sum())})
        df = df[~already].copy()

        df.insert(1, "billing_year", np.int16(t))
        df["y_fraud"] = df["fraud_excl_year"].between(t + 1, t + WINDOW_YEARS).fillna(False).astype("int8")
        df["y_any"] = df["any_excl_year"].between(t + 1, t + WINDOW_YEARS).fillna(False).astype("int8")
        num = df.select_dtypes("float64").columns
        df[num] = df[num].astype("float32")
        parts.append(df)

    panel = pd.concat(parts, ignore_index=True)
    for c in CATEGORY_COLUMNS:
        panel[c] = panel[c].astype("category")
    return panel, pd.DataFrame(dropped).set_index("billing_year")


def rolling_folds(include_lockbox=False):
    """The validation folds: for each test year T, train on billing years FIRST_YEAR .. T - GAP_YEARS."""
    test_years = DEV_TEST_YEARS + (LOCKBOX_YEARS if include_lockbox else ())
    return [{"test_year": T, "train_years": list(range(FIRST_YEAR, T - GAP_YEARS + 1)),
             "kind": "lockbox" if T in LOCKBOX_YEARS else "dev"} for T in test_years]


def save_panel(panel, dropped):
    """Write the panel to Parquet, with a .meta.json recording the inputs, the decisions and the counts."""
    pq.write_table(pa.Table.from_pandas(panel, preserve_index=False), PANEL_PATH, compression="zstd")
    leie_meta = json.loads((RAW_DIR / "leie_UPDATED.csv.meta.json").read_text(encoding="utf-8"))
    cms_sha = {t: json.loads((PROCESSED_DIR / f"cms_partb_by_provider_{t}.parquet.meta.json")
                             .read_text(encoding="utf-8"))["source_sha256"] for t in dropped.index}
    by_year = panel.groupby("billing_year")[["y_fraud", "y_any"]].agg(["size", "sum"])
    meta = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": len(panel), "columns": list(panel.columns),
        "decisions": {"FRAUD_TYPES": sorted(FRAUD_TYPES), "WINDOW_YEARS": WINDOW_YEARS, "GAP_YEARS": GAP_YEARS,
                      "DEV_TEST_YEARS": DEV_TEST_YEARS, "LOCKBOX_YEARS": LOCKBOX_YEARS,
                      "dropped_columns": PERSONAL_COLUMNS + REDUNDANT_COLUMNS},
        "inputs": {"leie_sha256": leie_meta["sha256"], "leie_downloaded_utc": leie_meta["downloaded_utc"],
                   "cms_csv_sha256": {str(t): s for t, s in cms_sha.items()}},
        "per_year": {str(t): {"rows": int(r[("y_fraud", "size")]), "y_fraud": int(r[("y_fraud", "sum")]),
                              "y_any": int(r[("y_any", "sum")]),
                              "already_excluded_dropped": int(dropped.loc[t, "already_excluded"])}
                     for t, r in by_year.iterrows()},
        "pandas": pd.__version__, "pyarrow": pa.__version__,
    }
    PANEL_PATH.with_suffix(".parquet.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return PANEL_PATH


def load_panel(columns=None, include_lockbox=False):
    """Read the saved panel. Lockbox years are left out unless include_lockbox=True (only in notebook 05)."""
    filters = None if include_lockbox else [("billing_year", "not in", list(LOCKBOX_YEARS))]
    return pd.read_parquet(PANEL_PATH, columns=columns, filters=filters)


def feature_columns(df):
    """Every column except the key, the billing year and the label columns."""
    return [c for c in df.columns if c not in ["Rndrng_NPI", "billing_year"] + LABEL_COLUMNS]


if __name__ == "__main__":
    panel, dropped = build_panel()
    print(f"Wrote {save_panel(panel, dropped)}: {len(panel):,} rows, {panel['y_fraud'].sum():,} positives")
