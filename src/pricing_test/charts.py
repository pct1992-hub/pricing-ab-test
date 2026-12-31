"""Static charts. Colors come from a colorblind-checked set."""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED, GRID, BLUE = "#191919", "#666666", "#e4e4e4", "#257de0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
                     "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "xtick.major.size": 0,
                     "ytick.major.size": 0, "lines.solid_capstyle": "round"})


def _save(fig, path):
    fig.savefig(path, dpi=160, facecolor="white", metadata={"Author": "Peter Thompson", "Software": None})
    plt.close(fig)


def _heading(fig, title, note):
    fig.text(0.02, 0.965, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.895, note, fontsize=10, color=MUTED, va="top")


def common_mistake(table, path):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.8), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.74, bottom=0.13, wspace=0.08)
    for ax, (method, d) in zip(axes, table.groupby("method", sort=False)):
        x = [float(r.split(" ")[0]) + 0.5 for r in d["rate"]]
        y, lo, hi = (d[c] * 100 for c in ("application_rate", "lower", "upper"))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, y, color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5)
        for i, side in ((0, 8), (-1, 0)):
            ax.annotate(f"{y.iloc[i]:.1f}%", (x[i], y.iloc[i]), xytext=(side, 14), textcoords="offset points",
                        ha="center", fontweight="bold")
        ax.set_title(method, loc="left", fontsize=11, fontweight="bold", pad=8)
        ax.set_xticks(range(3, 13)); ax.set_xlim(2.9, 12.3); ax.set_ylim(0, 15); ax.set_yticks([0, 5, 10, 15])
        ax.set_xlabel("Monthly Interest Rate (%)")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    axes[0].set_ylabel("Share Who Applied")
    _heading(fig, "Mixing Risk Groups Makes Price Look More Powerful Than It Is",
             "Share who applied, by price. Shading is the 95% range. 53,178 offers at or below the normal rate.")
    _save(fig, path)


def gain_by_price(gains, bars, path):
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.9))
    fig.subplots_adjust(left=0.065, right=0.985, top=0.74, bottom=0.13, wspace=0.2)
    for ax, (risk, d) in zip(axes, gains.groupby("risk_group", sort=False)):
        normal = d["rate"].max() + 0.25
        x = [*d["rate"], normal]
        y, lo, hi = ([*d[c], 0.0] for c in ("gain", "lower", "upper"))
        ax.axhline(0, color=MUTED, lw=1)
        ax.axhline(bars[risk], color=MUTED, lw=1.5, ls=(0, (6, 4)))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, y, color=BLUE, lw=2)
        ax.plot([normal], [0], "o", color=BLUE, ms=8, mec="white", mew=1.5)
        ax.annotate(f"Bar for a change: +{bars[risk]:.1f}", (3.25, bars[risk]), xytext=(0, 4), textcoords="offset points", fontsize=9, color=MUTED)
        ax.set_title(f"{risk} Risk: Normal Price {normal}%", loc="left", fontsize=11, fontweight="bold", pad=8)
        ax.set_xlabel("Monthly Interest Rate (%)")
        ax.set_xlim(3, normal + 0.25)
    axes[0].set_ylabel("Gain per Offer (Rand)")
    _heading(fig, "No Lower Price Clearly Beat the Normal Price",
             "Net revenue per offer, compared with the normal price (dot). Shading is the 95% range, adjusted for checking every price. Scales differ.")
    _save(fig, path)


# Versions for the written reports: sized for a page, with the title in the caption.

def _page(n, height, **kw):
    fig, axes = plt.subplots(1, n, figsize=(8, height), layout="constrained", **kw)
    fig.get_layout_engine().set(w_pad=0.08, wspace=0.03)
    return fig, axes


def common_mistake_page(table):
    fig, axes = _page(2, 3.4, sharey=True)
    for ax, (method, d) in zip(axes, table.groupby("method", sort=False)):
        x = [float(r.split(" ")[0]) + 0.5 for r in d["rate"]]
        y, lo, hi = (d[c] * 100 for c in ("application_rate", "lower", "upper"))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, y, color=BLUE, lw=2, marker="o", ms=6.5, mec="white", mew=1.5)
        for i in (0, -1):
            ax.annotate(f"{y.iloc[i]:.1f}%", (x[i], hi.iloc[i]), xytext=(0, 4), textcoords="offset points", ha="center", fontweight="bold")
        ax.set_title(method, loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xticks(range(3, 13)); ax.set_xlim(2.9, 12.3); ax.set_ylim(0, 15); ax.set_yticks([0, 5, 10, 15])
        ax.set_xlabel("Monthly Interest Rate (%)")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    axes[0].set_ylabel("Share Who Applied")
    return fig


def demand_page(table):
    fig, axes = _page(3, 3.2, sharey=True)
    for ax, (risk, d) in zip(axes, table.groupby("risk_group", sort=False)):
        x, (y, lo, hi) = d["rate"].to_numpy(), (d[c].to_numpy() * 100 for c in ("estimate", "lower", "upper"))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, y, color=BLUE, lw=2)
        ax.plot(x[-1:], y[-1:], "o", color=BLUE, ms=7, mec="white", mew=1.5)
        for i, side in ((0, "left"), (-1, "right")):
            ax.annotate(f"{y[i]:.1f}%", (x[i], hi[i]), xytext=(0, 4), textcoords="offset points", ha=side, fontweight="bold")
        ax.set_title(f"{risk} Risk", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xlim(3, 12); ax.set_xticks([4, 6, 8, 10, 12]); ax.set_ylim(0, 30); ax.set_yticks([0, 10, 20, 30])
        ax.set_xlabel("Monthly Interest Rate (%)")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    axes[0].set_ylabel("Share Who Applied")
    return fig


def gain_page(gains, bars, height):
    fig, axes = _page(3, height)
    for ax, (risk, d) in zip(axes, gains.groupby("risk_group", sort=False)):
        normal = d["rate"].max() + 0.25
        x = [*d["rate"], normal]
        y, lo, hi = ([*d[c], 0.0] for c in ("gain", "lower", "upper"))
        ax.axhline(0, color=MUTED, lw=1)
        ax.axhline(bars[risk], color=MUTED, lw=1.5, ls=(0, (4, 3)))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, y, color=BLUE, lw=2)
        ax.plot([normal], [0], "o", color=BLUE, ms=7, mec="white", mew=1.5)
        ax.set_title(f"{risk} Risk\nNormal Rate {normal}%", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xlabel("Monthly Interest Rate (%)")
        ax.set_xlim(3, normal + 0.25); ax.set_xticks(range(4, int(normal + 0.25) + 1, 2))
        ax.locator_params(axis="y", nbins=6)
    axes[0].set_ylabel("Gain per Offer (Rand)")
    return fig
