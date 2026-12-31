"""Run every check that is allowed before the analysis plan is approved.

No outcome is split by price here. Writes grouped results to data/processed/.
Usage: python scripts/run_data_checks.py
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricing_test import balance, data, precision  # noqa: E402

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def load_checks(df: pd.DataFrame) -> pd.DataFrame:
    rows = [
        ("Offers in the main sample", 53810, len(df)),
        ("Applied before the deadline", 4540, int(df["applied"].sum())),
        ("Received a loan", 3887, int(df["tookup"].sum())),
        ("Average rate offered (% a month)", 8.03, round(df["offer_rate"].mean(), 2)),
        ("Offers at or below the normal rate", 53178, int((~df["above_normal"]).sum())),
        ("Offers above the normal rate", 632, int(df["above_normal"].sum())),
        ("Offers used for loan size and revenue", 31231, len(data.revenue_sample(df))),
    ]
    out = pd.DataFrame(rows, columns=["item", "brief", "data"])
    out["match"] = out["brief"] == out["data"]
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = data.load(RAW)
    checks = load_checks(df)
    print(checks.to_string(index=False))
    checks.to_csv(OUT / "load_checks.csv", index=False)

    design = data.design_only(df)
    main_sample = design[~design["above_normal"]]
    table = balance.balance_by_characteristic(main_sample, cell="compare_group")
    table.round(5).to_csv(OUT / "balance.csv", index=False)
    print("\n", table.round(4).to_string(index=False))
    print("\n", balance.thirds_table(main_sample, cell="compare_group").round(3).to_string(index=False))

    rows = []
    for risk in data.RISK_ORDER:
        for wave in (1, 2, 3):
            part = design[(design["risk"] == risk) & (design["wave"] == wave)]
            low = part[~part["above_normal"]]
            rows.append({
                "risk_group": risk.title(), "wave": wave, "offers": len(part),
                "p_all_rates": balance.joint_test(part)["p_value"],
                "p_at_or_below_normal": balance.joint_test(low)["p_value"],
                "p_all_rates_pilot_split": balance.joint_test(part, cell="compare_group")["p_value"],
            })
    cells = pd.DataFrame(rows).round(4)
    cells.to_csv(OUT / "balance_by_group_and_wave.csv", index=False)
    print("\n", cells.to_string(index=False))

    for name, part in [("All 53,810", design), ("At or below normal", main_sample),
                       ("Revenue sample", data.revenue_sample(design)), ("Pilot", design[design["wave"] == 1])]:
        for cell in ("cell", "compare_group"):
            print(name, cell, balance.joint_test(part, cell=cell))

    rev = data.revenue_sample(df)
    print("\nSmallest change found 80% of the time, for a 3 point cut")
    print("All", precision.detectable_change(rev))
    for risk in data.RISK_ORDER:
        print(risk, precision.detectable_change(rev[rev["risk"] == risk]))
    for risk in data.RISK_ORDER:
        part = rev[rev["risk"] == risk]
        grid = [x / 4 for x in range(13, int(data.NORMAL_RATE[risk] * 4) + 1)]
        counts = {g: int(((part["offer_rate"] - g).abs() <= 0.25).sum()) for g in grid}
        print(risk, "fewest offers within 0.25 points of a price on the grid:", min(counts.items(), key=lambda kv: kv[1]))


if __name__ == "__main__":
    main()
