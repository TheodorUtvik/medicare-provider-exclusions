"""Checks that the downloaded CMS Part B files are the right data, complete, and faithfully converted.

Run from the repo root:
    PYTHONPATH=src .venv/bin/python -m medfraud.verify 2013 2023

For each billing year it checks:
- source: the URL in the .meta.json is the CSV that the CMS catalog (data.json) lists for that year's
  "Medicare Physician & Other Practitioners - by Provider" dataset;
- integrity: file size and SHA-256 on disk match the .meta.json;
- completeness: rows in the Parquet copy = data rows in the CSV = row count reported by the CMS data API;
- keys: one row per NPI, every NPI is 10 digits;
- right year: the excluded NPIs found in this file equal the ones the CMS API returned for that year's
  dataset (cached in data/raw/cms_partb_leie_npi_lookup.json, built independently in notebook 01).
It also prints which columns are not present in every year.
"""
import json
import sys

import pandas as pd
import pyarrow.parquet as pq
import requests

from medfraud.data import CMS_API_IDS, CMS_PARTB_CSV, PROCESSED_DIR, RAW_DIR, sha256_of

CATALOG_URL = "https://data.cms.gov/data.json"
DATASET_TITLE = "Medicare Physician & Other Practitioners - by Provider :"


def catalog_csv_urls():
    """{billing year: CSV download URL} as listed in the live CMS catalog."""
    catalog = requests.get(CATALOG_URL, timeout=120).json()
    urls = {}
    for ds in catalog["dataset"]:
        if not ds.get("title", "").startswith(DATASET_TITLE):
            continue
        for dist in ds.get("distribution", []):
            if dist.get("format") == "CSV":
                year = int(dist["temporal"][0]["startDate"][:4]) if isinstance(dist.get("temporal"), list) \
                    else int(ds["temporal"][0]["startDate"][:4])
                urls[year] = dist["downloadURL"]
    return urls


def api_row_count(dataset_id):
    r = requests.get(f"https://data.cms.gov/data-api/v1/dataset/{dataset_id}/data/stats", timeout=60)
    r.raise_for_status()
    return r.json()["total_rows"]


def csv_data_rows(path):
    """Data rows in a CSV (records, not lines: quoted fields may contain line breaks)."""
    return sum(len(chunk) for chunk in pd.read_csv(path, usecols=[0], dtype=str, chunksize=500_000))


def leie_npis():
    leie = pd.read_csv(RAW_DIR / "leie_UPDATED.csv", dtype=str, keep_default_na=False, usecols=["NPI"])
    ok = leie["NPI"].str.fullmatch(r"\d{10}") & (leie["NPI"] != "0000000000")
    return set(leie.loc[ok, "NPI"])


def verify(years):
    catalog = catalog_csv_urls()
    lookup = json.loads((RAW_DIR / "cms_partb_leie_npi_lookup.json").read_text(encoding="utf-8"))
    excluded = leie_npis()
    rows, columns = [], {}
    for year in years:
        name = f"cms_partb_by_provider_{year}.csv"
        csv_path, parquet_path = RAW_DIR / name, PROCESSED_DIR / f"cms_partb_by_provider_{year}.parquet"
        meta = json.loads((RAW_DIR / (name + ".meta.json")).read_text(encoding="utf-8"))
        pmeta = json.loads(parquet_path.with_suffix(".parquet.meta.json").read_text(encoding="utf-8"))
        npi = pq.read_table(parquet_path, columns=["Rndrng_NPI"]).column(0).to_pandas()
        columns[year] = pmeta["columns"]
        found_in_file = excluded & set(npi)
        found_by_api = set(lookup["found"][str(year)])
        rows.append({
            "year": year,
            "url_is_catalog_csv": meta["url"] == catalog.get(year) == CMS_PARTB_CSV[year],
            "size_ok": csv_path.stat().st_size == meta["bytes"],
            "sha256_ok": sha256_of(csv_path) == meta["sha256"] == pmeta["source_sha256"],
            "last_modified": meta["last_modified"],
            "rows_parquet": len(npi),
            "rows_csv": csv_data_rows(csv_path),
            "rows_cms_api": api_row_count(CMS_API_IDS[year]),
            "npi_unique": npi.is_unique,
            "npi_10_digits": npi.str.fullmatch(r"\d{10}").all(),
            "excluded_npis_file": len(found_in_file),
            "excluded_npis_api": len(found_by_api),
            "year_matches_api": found_in_file == found_by_api,
        })
    report = pd.DataFrame(rows).set_index("year")
    report["rows_match"] = (report["rows_parquet"] == report["rows_csv"]) & (report["rows_csv"] == report["rows_cms_api"])

    all_cols = sorted(set().union(*columns.values()))
    presence = pd.DataFrame({y: [c in cols for c in all_cols] for y, cols in columns.items()}, index=all_cols)
    partial = presence[~presence.all(axis=1)]
    return report, partial


if __name__ == "__main__":
    first, last = (int(a) for a in sys.argv[1:3])
    report, partial = verify(range(first, last + 1))
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_rows", 200)
    print(report.to_string())
    checks = ["url_is_catalog_csv", "size_ok", "sha256_ok", "rows_match", "npi_unique", "npi_10_digits", "year_matches_api"]
    print("\nAll checks pass:" if report[checks].all().all() else "\nFAILED checks:",
          {c: list(report.index[~report[c]]) for c in checks if not report[c].all()} or "none")
    print(f"\nColumns not present in every year: {len(partial)} (1 = present)")
    print(partial.astype(int).to_string())
