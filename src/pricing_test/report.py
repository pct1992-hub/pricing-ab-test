"""Numbers, tables, and charts for the written reports. Reads grouped results only."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from . import charts

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
APP = "https://pct1992-pricing-ab-test.streamlit.app"
REPO = "https://github.com/pct1992-hub/pricing-ab-test"
GROUPS = ["Low", "Medium", "High"]


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


def signed(value: float, digits: int = 1) -> str:
    return f"{value:+,.{digits}f}"


def span(low: float, high: float, digits: int = 1, show_sign: bool = False) -> str:
    """A range in words, such as 1.38 to 3.03."""
    sign = "+" if show_sign else ""
    return f"{low:{sign},.{digits}f} to {high:{sign},.{digits}f}"


def cut_range(low: float, high: float, digits: int) -> str:
    """The range for a 1 point cut, from the range for a 1 point increase."""
    return span(-high, -low, digits, show_sign=True)


def rounded(n: float) -> int:
    """Two significant digits below 100,000 and three above, as in the results document."""
    keep = 2 if n < 100_000 else 3
    return int(float(f"{n:.{keep}g}"))


def risk_facts() -> pd.DataFrame:
    """Risk group totals, from the table in the data checks document."""
    text = (ROOT / "docs" / "data_and_design_checks.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (Low|Medium|High) \| ([\d,]+) \| ([\d.]+%) \| ([\d.]+%) \| ([\d.]+%) \|$", text, re.M)
    return pd.DataFrame(rows, columns=["group", "offers", "normal", "average", "applied"]).set_index("group")


def numbers() -> SimpleNamespace:
    """Every result quoted in the reports, ready to print. Effects are per 1 point cut unless named otherwise."""
    s = json.loads((DATA / "summary.json").read_text())
    rule = read("decision_rule").set_index("risk_group")
    points = lambda key: s[key]["effect"] * 100  # noqa: E731
    settle = {g: s[f"offers_per_price_to_settle_{g.upper()}"] for g in GROUPS}
    medium = rule.loc["Medium"]
    return SimpleNamespace(
        s=s, rule=rule,
        lost=f"{s['net_base']['effect']:.2f}", lost_range=span(s["net_base"]["lower"], s["net_base"]["upper"], 2),
        lost_half=f"{s['net_half']['effect']:.2f}", lost_double=f"{s['net_double']['effect']:.2f}",
        lost_funding=[f"{s[f'net_after_{c}%_funding']['effect']:.2f}" for c in (1, 3)],
        average=f"{s['average_net_revenue']:.1f}", lost_share=f"{s['net_base']['effect'] / s['average_net_revenue']:.0%}",
        lost_per_10k=f"{round(s['net_base']['effect'] * 10_000, -3):,.0f}",
        applied=f"{-points('applied'):.2f}", applied_range=span(-s["applied"]["upper"] * 100, -s["applied"]["lower"] * 100, 2),
        applied_mixed=f"{-points('applied_mixed'):.2f}",
        settle={g: f"{rounded(v):,}" for g, v in settle.items()},
        # Offers needed fall with the square of the gain to detect.
        settle_medium_as_seen=f"{rounded(settle['Medium'] * (medium['bar'] / medium['gain']) ** 2):,}",
    )


# Tables, as Markdown.

def markdown(rows: list[list], header: list[str], widths: list[int], caption: str = "", label: str = "", text: bool = False) -> str:
    """First column left, the rest right, or all left for text. Widths set the column shares in both HTML and PDF."""
    rule = "|".join(":" + "-" * w if i == 0 or text else "-" * w + ":" for i, w in enumerate(widths))
    lines = ["| " + " | ".join(header) + " |", f"|{rule}|"] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(lines) + (f"\n\n: {caption} {{#{label}}}\n" if caption else "\n")


def groups_table(caption: str, label: str) -> str:
    f = risk_facts()
    return markdown([[f"{g} risk", *f.loc[g, ["offers", "normal", "average", "applied"]]] for g in GROUPS],
                    ["Risk Group", "Offers", "Normal Monthly Rate", "Average Rate Offered", "Share Who Applied"], [18, 14, 22, 24, 22], caption, label)


def one_point_cut_table(caption: str, label: str) -> str:
    s = numbers().s
    rows = [("Share who applied (8.4% average)", "applied", 100, 2, " points"), ("Share who borrowed (7.2% average)", "borrowed", 100, 2, " points"),
            ("Amount borrowed per offer", "loansize", 1, 1, " rand"), ("Interest per offer", "interest", 1, 2, " rand"),
            ("Past due per offer", "past_due", 1, 2, " rand"), ("**Net revenue per offer**", "net_base", 1, 2, " rand")]
    out = []
    for name, key, scale, digits, unit in rows:
        e = s[key]
        cells = [signed(-e["effect"] * scale, digits) + unit, cut_range(e["lower"] * scale, e["upper"] * scale, digits)]
        out.append([name] + ([f"**{c}**" for c in cells] if name.startswith("**") else cells))
    return markdown(out, ["For Each 1 Point Cut", "Change", "95% Range"], [44, 26, 30], caption, label)


def decision_table(caption: str = "", label: str = "") -> str:
    r = numbers().rule
    cols = [r.loc[g] for g in GROUPS]
    rows = [["Normal monthly rate"] + [f"{c.normal_rate:.2f}%" for c in cols],
            ["Net revenue per offer at the normal rate"] + [f"{c.net_at_normal:.1f} rand" for c in cols],
            ["Gain needed to change the price"] + [f"{c.bar:.1f} rand" for c in cols],
            ["Lower rate that earned the most"] + [f"{c.best_lower_price:.2f}%" for c in cols],
            ["Its gain over the normal rate"] + [f"{signed(c.gain)} rand" for c in cols],
            ["95% range"] + [span(c.lower, c.upper, 1, show_sign=True) for c in cols],
            ["**Verdict**"] + [f"**{c.verdict}**" for c in cols]]
    return markdown(rows, ["Result", "Low Risk", "Medium Risk", "High Risk"], [43, 19, 19, 19], caption, label)


def short_decision_table() -> str:
    r = numbers().rule
    return markdown([[f"{g} risk", f"{c.normal_rate:.2f}%", f"{c.best_lower_price:.2f}%", f"{signed(c.gain)} rand",
                      span(c.lower, c.upper, 1, show_sign=True), c.verdict] for g in GROUPS for c in [r.loc[g]]],
                    ["Risk Group", "Normal Rate", "Best Lower Rate", "Gain per Letter", "95% Range", "Verdict"], [16, 14, 17, 18, 20, 15])


def groups_compared_table(caption: str, label: str) -> str:
    d = read("segments")
    short = {"Away 0 to 12 Months": "Up to 12 months", "Away More Than 12 Months": "Longer", "One or Two": "One or two"}
    rows = []
    for g, part in d.groupby("group", sort=False):
        effects = ", ".join(f"{short.get(v, v).lower() if i else short.get(v, v)} {e * 100:.1f}" for i, (v, e) in enumerate(zip(part["value"], part["effect"])))
        p = part["p_adjusted"].iloc[0]
        rows.append([g.replace("High Risk Only", "high risk only").replace("Risk Group", "Risk group").replace("Past Loans", "Past loans"),
                     effects, f"{p:.3f}" if p < 0.1 else f"{p:.2f}"])
    return markdown(rows, ["Comparison", "Change in Applications per 1 Point Increase (Points)", "Adjusted P-Value"], [28, 52, 20], caption, label, text=True)


def published_table(caption: str, label: str) -> str:
    d = read("published_comparison").set_index("measure")
    names = [("Share who applied, at or below normal", 100, 2, " points"), ("Share who applied, above normal", 100, 2, " points"),
             ("Amount borrowed per offer", 1, 1, " rand"), ("Interest revenue per offer", 1, 1, " rand"), ("Average past due, per borrower", 1, 1, " rand")]
    return markdown([[n] + [signed(d.loc[n, c] * k, digits) + unit for c in ("published", "this_analysis")] for n, k, digits, unit in names],
                    ["For Each 1 Point Increase", "Published", "Reproduced Here"], [46, 27, 27], caption, label)


def above_normal_table(caption: str, label: str) -> str:
    names = ["1.0 point", "0.6 points (close to what the pilot showed)", "0.3 points (twice the drop seen below normal)"]
    need = [f"About {rounded(o['offers_above_needed']):,}" for o in numbers().s["offers_above_needed"]]
    return markdown([list(r) for r in zip(names, need)], ["Extra Drop in Applications per 1 Point Above Normal", "Offers Above Normal Needed"], [62, 38], caption, label)


def checks_table(caption: str, label: str) -> str:
    n, d = numbers(), read("robustness").set_index("check")
    lost = lambda k: f"{signed(-d.loc[k, 'net_revenue'], 2)} rand per 1 point cut"  # noqa: E731
    rows = [["Main result", lost("Main result")], ["Leave out the pilot mailing", lost("Without the pilot wave")],
            ["Use the original authors' simpler controls", lost("Authors' simpler controls")],
            ["Add 14 customer characteristics", lost("Customer characteristics added")],
            ["Account for letters with one example loan length", lost("Control for one example loan length")],
            ["Losses half as large, or twice as large", f"-{n.lost_half} or -{n.lost_double} rand per 1 point cut"],
            ["Add a funding cost of 1% or 3% a month", f"-{n.lost_funding[0]} or -{n.lost_funding[1]} rand per 1 point cut"],
            ["The rate shouldn't affect rejections", f"No link found (p = {n.s['rejected']['p']:.2f})"],
            ["The rate shouldn't affect borrowing after the deadline", f"No link found (p = {n.s['after_deadline']['p']:.2f})"]]
    return markdown(rows, ["Check", "Result"], [54, 46], caption, label, text=True)


# Charts, sized for a page. The caption carries the title.

def mistake_chart():
    return charts.common_mistake_page(read("naive_vs_adjusted"))


def demand_chart():
    return charts.demand_page(read("demand_curve"))


def gain_chart(height: float = 3.3):
    return charts.gain_page(read("gain_over_normal_price"), numbers().rule["bar"].to_dict(), height)
