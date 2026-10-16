"""Checks of the validation design constants and the provider-type mapping."""
import pyarrow.parquet as pq
import pytest

from medfraud import panel as P


def test_folds_follow_the_gap_rule():
    for f in P.rolling_folds(include_lockbox=True):
        assert f["train_years"][0] == P.FIRST_YEAR
        assert f["train_years"][-1] == f["test_year"] - P.GAP_YEARS
        # the last training year's look-ahead ends no later than the test year
        assert f["train_years"][-1] + P.WINDOW_YEARS <= f["test_year"]
    assert [f["test_year"] for f in P.rolling_folds()] == list(P.DEV_TEST_YEARS)


def test_gap_is_at_least_the_window():
    assert P.GAP_YEARS >= P.WINDOW_YEARS


def test_renamed_types_map_to_names_cms_uses_from_2016():
    path = P.PROCESSED_DIR / "cms_partb_by_provider_2016.parquet"
    if not path.exists():
        pytest.skip("CMS 2016 file not downloaded")
    names_2016 = set(pq.read_table(path, columns=["Rndrng_Prvdr_Type"]).column(0).to_pylist())
    names_2017 = set(pq.read_table(P.PROCESSED_DIR / "cms_partb_by_provider_2017.parquet",
                                   columns=["Rndrng_Prvdr_Type"]).column(0).to_pylist())
    for old, new in P.PROVIDER_TYPE_RENAMES.items():
        assert new in names_2016 | names_2017, f"{old!r} maps to {new!r}, which CMS doesn't use"
