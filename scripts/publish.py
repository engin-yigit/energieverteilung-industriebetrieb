"""Figures and PDF pages from structured results."""

from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from report_layout import Report

root = Path(__file__).resolve().parents[1]
res = root / "results"
figs = res / "figures"
figs.mkdir(parents=True, exist_ok=True)


def table(name):
    return pd.read_csv(res / "tables" / f"{name}.csv")


def num(v, n=2):
    return f"{v:,.{n}f}".translate(str.maketrans(".,", ",."))


def plot(name, fig):
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            if isinstance(axis.get_major_formatter(), matplotlib.ticker.ScalarFormatter):
                axis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x:g}".replace(".", ",")))
    fig.tight_layout()
    fig.savefig(figs / f"{name}.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def chart():
    fig, ax = plt.subplots(figsize=(9, 3.55))
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.grid(axis="y", color="#D7E1E9")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    return fig, ax


def write(stem, subject, pages):
    dest = res / "reports"
    dest.mkdir(exist_ok=True, parents=True)
    for kind, content in [("Kurzfassung", pages[:1]), ("Bericht", pages)]:
        report = Report(dest / f"{stem}_{kind}_DE.pdf", subject, kind, len(content))
        for title, items in content:
            report.page(title)
            for code, *args in items:
                if code == "image":
                    report.image(figs / (args[0] + ".png"), *args[1:])
                else:
                    getattr(report, code)(*args)
        report.save()
