"""The project's plot style, shared by all notebooks (same as notebook 01)."""
import matplotlib.pyplot as plt

# Chart colors: fixed order, so the same series always gets the same color.
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
GREY = "#8a8985"


def apply():
    plt.rcParams.update({
        "figure.figsize": (10, 4.5),
        "figure.dpi": 110,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#b5b4ae",
        "axes.grid": True,
        "grid.color": "#e6e5e0",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "lines.linewidth": 2,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
    })
