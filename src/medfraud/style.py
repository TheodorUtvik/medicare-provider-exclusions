"""The project's plot style, shared by all notebooks (notebook 01 sets its own, older copy).

Sized for the report (report-style.sty): text width 16 cm = 6.3 in, body font Calibri 11 pt. Figures use Calibri
(or Carlito, its metric-compatible free twin, or another sans font if neither is installed) at 9 pt, so a figure
included with width=\\linewidth is printed at 1:1 and its text sits just below the body text.
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

# Chart colors: fixed order, so the same series always gets the same color.
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
GREY = "#8a8985"

TEXT_WIDTH_IN = 6.3      # 16 cm, the report's text width
FONT_SIZE = 9            # points
FONTS = ["Calibri", "Carlito", "Helvetica", "Arial", "DejaVu Sans"]   # first one installed wins


def _add_report_fonts():
    """Matplotlib builds its font list once and caches it, so a font installed later (Calibri, Carlito) stays
    unknown until that cache is rebuilt. Add such font files to the running session."""
    known = {f.fname for f in font_manager.fontManager.ttflist}
    for path in font_manager.findSystemFonts():
        if Path(path).stem.lower().startswith(("calibri", "carlito")) and path not in known:
            font_manager.fontManager.addfont(path)


def apply():
    _add_report_fonts()
    plt.rcParams.update({
        "figure.figsize": (TEXT_WIDTH_IN, 3.9),
        "figure.dpi": 110,
        "font.family": "sans-serif",
        "font.sans-serif": FONTS,
        "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE,
        "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE,
        "legend.fontsize": FONT_SIZE,
        "pdf.fonttype": 42,          # embed the font as TrueType (real text in the PDF, not Type 3 glyphs)
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#b5b4ae",
        "axes.grid": True,
        "grid.color": "#e6e5e0",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "lines.linewidth": 1.5,      # printed at 1:1 now, not shrunk from a 10-inch figure
        # Titles show in the notebooks only; save_figure removes them (APA: the title is the LaTeX caption)
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
    })
