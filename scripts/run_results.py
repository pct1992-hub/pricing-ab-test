"""Run the approved analysis plan. Writes grouped results to data/processed/ and charts to figures/.

Usage: python scripts/run_results.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricing_test import balance, charts, checks, data, models, precision, replicate  # noqa: E402

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
OUT, FIG = ROOT / "data" / "processed", ROOT / "figures"


def tidy(d: dict) -> dict:
    return {k: (int(v) if k == "offers" else float(v)) for k, v in d.items() if k != "fit"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(exist_ok=True)
    df = models.add_outcomes(data.load(RAW))
    low, rev = df[~df["above_normal"]], data.revenue_sample(df)
    s: dict = {}

    pub = replicate.published_comparison(df)
    pub.to_csv(OUT / "published_comparison.csv", index=False)
    print(pub.round(5).to_string(index=False))

    nva = checks.naive_vs_adjusted(low)
    nva.to_csv(OUT / "naive_vs_adjusted.csv", index=False)
    s["applied_mixed"] = tidy(models.demand_effect(low, controls=None))
    s["applied"] = tidy(models.demand_effect(low))
    s["borrowed"] = tidy(models.demand_effect(low, "tookup"))
    for name in ("net_base", "net_half", "net_double", "interest", "past_due", "loansize"):
        s[name] = tidy(models.linear_effect(rev, name))
    for risk in data.RISK_ORDER:
        s[f"applied_{risk}"] = tidy(models.demand_effect(low[low["risk"] == risk]))
        s[f"net_{risk}"] = tidy(models.linear_effect(rev[rev["risk"] == risk], "net_base"))
    s["average_net_revenue"] = float(rev["net_base"].mean())

    # Net revenue curves and the decision rule.
    names = ["net_base", "net_half", "net_double", "interest", "past_due", "loansize"]
    curves = models.Curves(rev, names)
    gains, _ = curves.gains("net_base")
    rule = models.verdicts(curves)
    rule.to_csv(OUT / "decision_rule.csv", index=False)
    gains.drop(columns="se").to_csv(OUT / "gain_over_normal_price.csv", index=False)
    print("\n", rule.round(2).T.to_string())
    straight = models.verdicts(models.Curves(rev, names[:3], curved=False))
    no_pilot = models.verdicts(models.Curves(rev[rev["wave"] > 1], names[:3]))
    print("\nStraight-line version:", straight["verdict"].tolist(), "Without the pilot:", no_pilot["verdict"].tolist())

    level = {n: pd.concat([curves.level(r, n) for r in data.RISK_ORDER]) for n in ("net_base", "interest", "past_due", "loansize")}
    out = level["net_base"].rename(columns={"estimate": "net_revenue"})
    out.insert(2, "revenue", level["interest"]["estimate"])
    out.insert(3, "losses", level["past_due"]["estimate"])
    out.insert(4, "loan_size", level["loansize"]["estimate"])
    out.to_csv(OUT / "revenue.csv", index=False)

    apply = models.Curves(low, ["applied"])
    dc = pd.concat([apply.level(r, "applied") for r in data.RISK_ORDER], ignore_index=True)
    # Count offers within 0.25 points, so no row rests on a handful of customers.
    dc["offers_within_0.25"] = [int(((low["risk"] == r.upper()) & ((low["offer_rate"] - x).abs() <= 0.25)).sum())
                                for r, x in zip(dc["risk_group"], dc["rate"])]
    dc.to_csv(OUT / "demand_curve.csv", index=False)
    print("Fewest offers behind one row of demand_curve.csv:", dc["offers_within_0.25"].min())

    # Customer groups.
    tests = checks.group_differences(low)
    parts = [("Risk Group", r.title(), low[low["risk"] == r]) for r in data.RISK_ORDER]
    high, loans = low[low["risk"] == "HIGH"], low[low["trcount"].notna()]
    parts += [("Recency (High Risk Only)", "Away 0 to 12 Months", high[high["dormancy"] <= 12]),
              ("Recency (High Risk Only)", "Away More Than 12 Months", high[high["dormancy"] > 12]),
              ("Past Loans", "One or Two", loans[loans["trcount"] <= 2]), ("Past Loans", "Three or More", loans[loans["trcount"] >= 3])]
    seg = pd.DataFrame([{"group": g, "value": v, **{k: x for k, x in tidy(models.linear_effect(d, "applied")).items() if k != "p"}}
                        for g, v, d in parts]).merge(tests, on="group")
    seg.to_csv(OUT / "segments.csv", index=False)
    print("\n", seg.round(4).to_string(index=False))

    s["bend"] = checks.bend_at_normal(df)
    again = checks.above_normal_recheck(df)
    again.to_csv(OUT / "above_normal_recheck.csv", index=False)
    print("\n", again.round(4).to_string(index=False))

    # Planned checks.
    one = df["onetermshown"].fillna(0).astype(float).to_frame("one_length_shown")
    simple = pd.concat([models.dummies(df["risk"]).iloc[:, 1:], models.dummies(df["wave"].astype(str)).iloc[:, 1:]], axis=1)
    rev1, low1 = rev.assign(all=1), low.assign(all=1)
    rows = [("Main result", rev, low, "compare_group", None, None),
            ("Without the pilot wave", rev[rev["wave"] > 1], low[low["wave"] > 1], "compare_group", None, None),
            ("Authors' simpler controls", rev1, low1, "all", simple, simple),
            ("Customer characteristics added", rev, low, "compare_group",
             balance.characteristics_as_controls(rev), balance.characteristics_as_controls(low)),
            ("Control for one example loan length", rev, low, "compare_group", one, one)]
    rob = []
    for label, a, b, control, xa, xb in rows:
        n, q = models.linear_effect(a, "net_base", control, xa), models.demand_effect(b, "applied", control, xb)
        rob.append({"check": label, "net_revenue": n["effect"], "net_lower": n["lower"], "net_upper": n["upper"],
                    "applied": q["effect"], "applied_lower": q["lower"], "applied_upper": q["upper"]})
    rob = pd.DataFrame(rob)
    rob.to_csv(OUT / "robustness.csv", index=False)
    print("\n", rob.round(4).to_string(index=False))
    s["rejected"] = tidy(models.linear_effect(low[low["applied"] == 1], "rejected"))
    s["after_deadline"] = tidy(models.linear_effect(low, "tookup_afterdead_enforced"))
    balance_due = rev["loansize"] * (rev["term"].astype(float) + 1) / 2
    for cost in (0.01, 0.03):
        s[f"net_after_{cost:.0%}_funding"] = tidy(models.linear_effect(rev.assign(n=rev["net_base"] - cost * balance_due), "n"))

    for risk in data.RISK_ORDER:
        part = rev[rev["risk"] == risk]
        sd = (part["net_base"] - part.groupby("compare_group")["net_base"].transform("mean")).std()
        bar = rule.set_index("risk_group").loc[risk.title(), "bar"]
        s[f"offers_per_price_to_settle_{risk}"] = round(2 * ((1.959964 + 0.841621) * sd / bar) ** 2)

    s["detectable_per_point"] = {"all": precision.detectable_change(rev, 1.0)["detectable_change"], **{
        r: precision.detectable_change(rev[rev["risk"] == r], 1.0)["share_of_average"] for r in data.RISK_ORDER}}
    s["offers_above_needed"] = [precision.offers_above_needed(df, b) for b in (0.010, 0.006, 0.003)]

    (OUT / "summary.json").write_text(json.dumps(s, indent=1, default=lambda v: np.asarray(v).tolist()))
    print("\n", json.dumps(s, indent=1, default=lambda v: np.asarray(v).tolist()))
    charts.common_mistake(nva, FIG / "common_mistake.png")
    charts.gain_by_price(gains, rule.set_index("risk_group")["bar"].to_dict(), FIG / "gain_by_price.png")


if __name__ == "__main__":
    main()
