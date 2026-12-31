"""Write the grouped table behind the app's loss setting: net revenue by price for a range of loss sizes.

Same curve, branches, and ranges as scripts/run_results.py. Only the share of the
past-due amount counted as a loss changes, from half to double, as in the plan.

Usage: python scripts/run_app_tables.py
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricing_test import data, models  # noqa: E402

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
MULTIPLES = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]


def main() -> None:
    rev = data.revenue_sample(models.add_outcomes(data.load(RAW)))
    names = {m: f"net_{m}" for m in MULTIPLES}
    rev = rev.assign(**{n: rev["interest"] - m * rev["past_due"] for m, n in names.items()})
    curves = models.Curves(rev, list(names.values()))
    tables = []
    for m, n in names.items():
        level = pd.concat([curves.level(r, n) for r in data.RISK_ORDER]).rename(columns={"estimate": "net_revenue"})
        gain = curves.gains(n)[0][["risk_group", "rate", "gain", "lower", "upper"]]
        gain = gain.rename(columns={"lower": "gain_lower", "upper": "gain_upper"})
        t = level.merge(gain, on=["risk_group", "rate"], how="left")  # the normal price has no gain over itself
        t.insert(2, "loss_multiple", m)
        tables.append(t)
    out = pd.concat(tables, ignore_index=True)
    out.to_csv(OUT / "loss_scenarios.csv", index=False)
    top = out.loc[out.groupby(["risk_group", "loss_multiple"])["net_revenue"].idxmax()]
    print(top.pivot(index="risk_group", columns="loss_multiple", values="rate").to_string())


if __name__ == "__main__":
    main()
