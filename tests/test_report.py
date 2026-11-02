"""Checks that generated LaTeX tables compile: escaped underscores, sensible float formatting."""
import pandas as pd

from medfraud import report


def test_save_table_escapes_underscores_and_formats_floats(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "REPORT_DIR", tmp_path)
    df = pd.DataFrame({"PR_AUC": [17.1], "note": ["class_weight none"]}, index=["max_features 0.5"])
    text = report.save_table(df, "t").read_text()
    assert r"max\_features 0.5" in text and r"class\_weight none" in text and r"PR\_AUC" in text
    assert "17.1 " in text and "17.100000" not in text
    assert r"\\_" not in text                       # nothing double-escaped


def test_already_escaped_underscores_are_left_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "REPORT_DIR", tmp_path)
    text = report.save_table(pd.DataFrame({"a": [1.0]}, index=[r"x\_y"]), "t").read_text()
    assert r"x\_y" in text and r"x\\_y" not in text


def test_tables_shrink_to_page_width(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "REPORT_DIR", tmp_path)
    text = report.save_table(pd.DataFrame({"a": [1.0]}), "t").read_text()
    assert "\\begin{adjustbox}{max width=\\linewidth}" in text and text.count("adjustbox") == 2
