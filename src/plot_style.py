"""Shared matplotlib style for poster / slide figures."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import config  # noqa: E402

NAVY = "#0B3C5D"
TEAL = "#1D7874"
SKY = "#328CC1"
ORANGE = "#F26419"
GOLD = "#F6AE2D"
RED = "#C0392B"
GREY = "#5D6D7E"
CITY_COLORS = {
    "Delhi": "#C0392B", "Patna": "#E67E22", "Lucknow": "#D35400", "Kolkata": "#8E44AD",
    "Ahmedabad": "#B7950B", "Pune": "#16A085", "Mumbai": "#2E86C1", "Hyderabad": "#27AE60",
    "Chennai": "#1ABC9C", "Bengaluru": "#0B3C5D",
}
CAT_ORDER = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
CAT_COLORS = config.AQI_COLORS


def setup():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight",
        "font.family": "DejaVu Sans", "font.size": 11,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.labelsize": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False,
    })


def save(fig, name):
    path = config.FIG_DIR / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    print("  figure ->", path.name)
    return path
