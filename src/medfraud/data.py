"""Download the raw data once, record where it came from, and convert it to Parquet.

Every raw file in data/raw/ gets a <name>.meta.json next to it (URL, download time, size, SHA-256,
Last-Modified), committed to git. Parquet copies in data/processed/ are rebuilt from the raw files and
record which raw file (by SHA-256) they came from.

Run from the repo root to fetch and convert CMS Part B for a range of billing years:
    PYTHONPATH=src .venv/bin/python -m medfraud.data 2013 2022
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# "Medicare Physician & Other Practitioners - by Provider", one file per billing year.
# CSV download URLs and API dataset IDs from the CMS catalog https://data.cms.gov/data.json (read 2026-09-30).
CMS_PARTB_CSV = {
    2013: "https://data.cms.gov/sites/default/files/2025-11/4fe919a0-94d4-4681-b076-4106f3766eef/MUP_PHY_R25_P05_V20_D13_Prov.csv",
    2014: "https://data.cms.gov/sites/default/files/2025-11/da4b3b2b-1ee2-4e25-b2fe-012b880afd37/MUP_PHY_R25_P05_V20_D14_Prov.csv",
    2015: "https://data.cms.gov/sites/default/files/2025-11/efb7e2f9-b903-4f54-b57f-742f436c316f/MUP_PHY_R25_P05_V20_D15_Prov.csv",
    2016: "https://data.cms.gov/sites/default/files/2025-11/e4cd28e1-2d05-4f33-b232-f32b5bebc153/MUP_PHY_R25_P05_V20_D16_Prov.csv",
    2017: "https://data.cms.gov/sites/default/files/2025-11/b7e195ce-710d-4584-8293-787ffc38b017/MUP_PHY_R25_P07_V20_D17_Prov.csv",
    2018: "https://data.cms.gov/sites/default/files/2025-11/57ea60f2-ef4b-46f2-8778-c7a50fab1737/MUP_PHY_R25_P07_V20_D18_Prov.csv",
    2019: "https://data.cms.gov/sites/default/files/2025-11/ac110c46-3429-4f3c-9348-56f0a5312cb8/MUP_PHY_R25_P07_V20_D19_Prov.csv",
    2020: "https://data.cms.gov/sites/default/files/2025-11/056e8c6b-7e39-4945-b9a4-52d0a1cbbb9a/MUP_PHY_R25_P07_V20_D20_Prov.csv",
    2021: "https://data.cms.gov/sites/default/files/2025-11/fc6ea9aa-12f0-4c2f-9909-6c8e06c961cf/MUP_PHY_R25_P07_V20_D21_Prov.csv",
    2022: "https://data.cms.gov/sites/default/files/2025-11/adcd20c5-4534-43cd-8dfa-881ebe7bacfd/MUP_PHY_R25_P07_V20_D22_Prov.csv",
    2023: "https://data.cms.gov/sites/default/files/2025-04/22edfd1e-d17a-4478-ad6b-92cac2a5a3c4/MUP_PHY_R25_P05_V20_D23_Prov.csv",
}
CMS_API_IDS = {
    2013: "483a68df-26a9-42a5-a24c-7458e5374f61",
    2014: "100d9e00-03cd-4105-9f58-27f9bf9ab773",
    2015: "fb870c06-27f2-4e15-b556-1731d794bb5b",
    2016: "2691839a-99fb-45a1-9bd9-86905ba975cc",
    2017: "44ea2789-993f-4d55-ac44-ed7f160b58fa",
    2018: "900850df-c9a9-47ce-a9e0-d0ceae5a811f",
    2019: "6a53afe5-1cbc-4b33-9dc8-926ee532dc66",
    2020: "29d799aa-c660-44fe-a51a-72c4b3e661ac",
    2021: "44e0a489-666c-4ea4-a1a2-360b6cdc19db",
    2022: "21555c17-ec1b-4e74-b2c6-925c6cbb3147",
    2023: "8ba584c6-a43a-4b0b-a35a-eb9a59e3a571",
}
# Identifiers and codes that must stay text (leading zeros).
CMS_TEXT_COLUMNS = {"Rndrng_NPI": str, "Rndrng_Prvdr_Zip5": str, "Rndrng_Prvdr_State_FIPS": str}


def sha256_of(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def download_cached(url, name, refresh=False):
    """Download `url` to data/raw/<name> once, and record its provenance in data/raw/<name>.meta.json."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    meta_path = RAW_DIR / (name + ".meta.json")
    if path.exists() and meta_path.exists() and not refresh:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if path.stat().st_size != meta["bytes"]:
            raise ValueError(f"{path} does not match {meta_path} (size differs). Use refresh=True.")
        print(f"Using cached {path}: downloaded {meta['downloaded_utc']}, source last modified {meta['last_modified']}")
        return path

    print(f"Downloading {url}\n  -> {path}", flush=True)
    tmp = path.with_suffix(path.suffix + ".part")
    sha, n = hashlib.sha256(), 0
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        expected = r.headers.get("Content-Length")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
                sha.update(chunk)
                n += len(chunk)
        last_modified = r.headers.get("Last-Modified")
    if expected is not None and int(expected) != n:
        tmp.unlink()
        raise IOError(f"Incomplete download of {url}: got {n:,} of {int(expected):,} bytes")
    tmp.rename(path)
    meta = {"url": url, "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "bytes": n, "sha256": sha.hexdigest(), "last_modified": last_modified}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return path


def cms_partb_csv(year, refresh=False):
    """The raw CMS Part B by-provider CSV for one billing year."""
    return download_cached(CMS_PARTB_CSV[year], f"cms_partb_by_provider_{year}.csv", refresh=refresh)


def cms_partb_parquet(year, refresh=False):
    """All columns of one year's CMS file as Parquet, rebuilt only if the raw file changed.

    Column choice is a modelling decision and happens later; this is a faithful, faster copy of the CSV.
    """
    csv_path = cms_partb_csv(year)
    raw_sha = json.loads((RAW_DIR / (csv_path.name + ".meta.json")).read_text(encoding="utf-8"))["sha256"]
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / f"cms_partb_by_provider_{year}.parquet"
    meta_path = out.with_suffix(".parquet.meta.json")
    if out.exists() and meta_path.exists() and not refresh:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta["source_sha256"] == raw_sha:
            return out

    print(f"Converting {csv_path} -> {out}", flush=True)
    df = pd.read_csv(csv_path, dtype=CMS_TEXT_COLUMNS, low_memory=False)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, out, compression="zstd")
    meta = {"source": str(csv_path), "source_sha256": raw_sha, "rows": len(df), "columns": list(df.columns),
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "pandas": pd.__version__, "pyarrow": pa.__version__}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    first, last = (int(a) for a in sys.argv[1:3])
    for y in range(first, last + 1):
        cms_partb_parquet(y)
    print("Done.")
