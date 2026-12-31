"""How small a change could this test detect?

Uses only the overall spread of net revenue, never its level by price, so it can
run before the analysis plan is approved.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

Z_95, Z_80 = 1.959964, 0.841621


def detectable_change(df: pd.DataFrame, points: float = 3.0, group: str = "compare_group") -> dict:
    """Smallest straight-line change found 80% of the time, at 95% confidence.

    Expects the revenue sample. `points` is the size of the rate cut.
    """
    net = df["grossinterest"].astype(float) - df["pstdue_average"].astype(float).fillna(0)
    sd_net = (net - net.groupby(df[group]).transform("mean")).std()
    sd_rate = (df["offer_rate"] - df.groupby(group)["offer_rate"].transform("mean")).std()
    se = sd_net / (np.sqrt(len(df)) * sd_rate)
    change = (Z_95 + Z_80) * se * points
    return {"offers": len(df), "average_net_revenue": net.mean(), "detectable_change": change,
            "share_of_average": change / net.mean()}


def offers_above_needed(df: pd.DataFrame, bend: float, limit: int = 2_000_000) -> dict:
    """Offers above normal needed to find a given bend 80% of the time, at 95% confidence.

    `bend` is how much steeper the drop in applications is above the normal rate,
    per 1 point. Keeps the test's 53,178 offers at or below normal, and assumes
    more above-normal offers would have the same mix of customers and rates.
    """
    gap = df["rate_gap"].to_numpy(float)
    code, groups = pd.factorize(df["compare_group"])
    x = np.column_stack([np.minimum(gap, 0), np.maximum(gap, 0), np.eye(len(groups))[code]])
    y = df["applied"].astype(float)
    spread = float((y - y.groupby(df["compare_group"]).transform("mean")).var())
    up = gap > 0
    below, above = x[~up].T @ x[~up], x[up].T @ x[up]
    pick = np.zeros(x.shape[1])
    pick[:2] = [-1, 1]

    def detectable(n: float) -> float:
        cov = spread * np.linalg.inv(below + above * n / up.sum())
        return (Z_95 + Z_80) * float(np.sqrt(pick @ cov @ pick))

    low, high = 1.0, float(limit)
    if detectable(high) > bend:
        needed = None
    else:
        while high - low > 1:
            mid = (low + high) / 2
            low, high = (mid, high) if detectable(mid) > bend else (low, mid)
        needed = int(np.ceil(high))
    return {"offers_above_now": int(up.sum()), "detectable_bend_now": detectable(up.sum()), "bend": bend,
            "offers_above_needed": needed}
