"""Checks that generated LaTeX tables compile (escaped underscores, sensible float formatting) and that figures
are saved at the report's text width, without in-plot titles."""
import matplotlib
import pandas as pd
from matplotlib.figure import Figure

from medfraud import report, style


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


def test_figures_saved_at_text_width_without_titles(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "REPORT_DIR", tmp_path)
    fig = Figure(figsize=(10, 4))
    ax = fig.subplots()
    ax.plot([0, 1], [0, 1])
    ax.set_title("in-plot title")
    fig.suptitle("figure title")
    seen = {}
    real_savefig = fig.savefig

    def spy(*args, **kwargs):              # what the figure looks like at the moment it is written
        seen["width"] = fig.get_size_inches()[0]
        seen["titles"] = [t.get_text() for t in report._titles(fig)]
        return real_savefig(*args, **kwargs)
    monkeypatch.setattr(fig, "savefig", spy)

    path = report.save_figure(fig, "f")
    assert path.suffix == ".pdf" and path.stat().st_size > 0
    assert seen == {"width": style.TEXT_WIDTH_IN, "titles": []}
    # the notebook gets its figure back: own size, titles visible
    assert tuple(fig.get_size_inches()) == (10, 4)
    assert sorted(t.get_text() for t in report._titles(fig)) == ["figure title", "in-plot title"]


def test_style_matches_the_report():
    with matplotlib.rc_context():
        style.apply()
        rc = matplotlib.rcParams
        assert rc["figure.figsize"][0] == style.TEXT_WIDTH_IN == 6.3
        assert all(9 <= rc[k] <= 10 for k in ["font.size", "axes.labelsize", "xtick.labelsize", "legend.fontsize"])
        assert rc["font.sans-serif"][:2] == ["Calibri", "Carlito"] and rc["pdf.fonttype"] == 42
