"""Planned causal forest: can it find customers who respond more to price?

Learns from two-thirds of customers and is judged on the other third.
Needs econml. Usage: python scripts/run_forest.py
"""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from econml.grf import CausalForest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricing_test import balance, data, models  # noqa: E402

warnings.filterwarnings("ignore")
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
SEED = 20261231


def main() -> None:
    df = data.load(RAW)
    low = df[~df["above_normal"]].copy()
    groups = low["compare_group"]
    x = np.column_stack([balance._design_matrix(low), models.dummies(groups)])
    rate = (low["offer_rate"] - low.groupby(groups)["offer_rate"].transform("mean")).to_numpy()
    applied = low["applied"].astype(float)
    y = (applied - applied.groupby(groups).transform("mean")).to_numpy()
    held = np.random.default_rng(SEED).random(len(low)) < 1 / 3
    forest = CausalForest(n_estimators=1000, min_samples_leaf=200, max_depth=8, random_state=SEED, n_jobs=-1)
    forest.fit(x[~held], rate[~held], y[~held])

    test = low[held].copy()
    guess = forest.predict(x[held]).ravel()
    test["sensitive"] = (guess <= np.median(guess)).astype(float)
    d = models.dummies(test["compare_group"])
    design = pd.concat([test[["offer_rate"]], (test["offer_rate"] * test["sensitive"]).rename("extra"), d,
                        d.mul(test["sensitive"], axis=0).add_prefix("s_")], axis=1)
    fit = sm.OLS(test["applied"].astype(float), design.loc[:, design.any()]).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(test["branchuse"])[0]})
    lower, upper = fit.conf_int().loc["extra"]
    result = {"held_out_offers": len(test), "extra_effect_in_sensitive_half": fit.params["extra"],
              "lower": lower, "upper": upper, "useful": bool(upper < 0)}
    (ROOT / "data" / "processed" / "forest.json").write_text(json.dumps(result, indent=1))
    print(result)


if __name__ == "__main__":
    main()
