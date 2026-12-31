"""Read a finished price test: profit per customer, the chance each price is best, and a verdict.

The verdict uses the same three-way rule as analysis_plan.md: change, keep, or
keep testing. The first group is always the current price.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

UNEVEN_P = 0.001  # Below this, chance alone is a poor explanation for uneven groups.
FEWEST_BUYERS = 10


def wilson(buyers, customers, confidence: float = 0.95):
    """Range for a share that stays sensible when few people buy."""
    x, n = np.asarray(buyers, float), np.asarray(customers, float)
    z = stats.norm.isf((1 - confidence) / 2)
    p = x / n
    mid = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z / (1 + z**2 / n) * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return np.clip(mid - half, 0, 1), np.clip(mid + half, 0, 1)


def gain_range(x1, n1, m1, x0, n0, m0, confidence: float = 0.95) -> tuple[float, float, float]:
    """Difference in profit per customer, with a range built from the two Wilson ranges.

    With equal profit per sale this is Newcombe's method for two shares.
    """
    (l1, u1), (l0, u0) = wilson(x1, n1, confidence), wilson(x0, n0, confidence)
    p1, p0 = x1 / n1, x0 / n0
    d = m1 * p1 - m0 * p0
    low = d - math.hypot(m1 * (p1 - l1), m0 * (u0 - p0))
    high = d + math.hypot(m1 * (u1 - p1), m0 * (p0 - l0))
    return d, low, high


def chance_best(buyers, customers, profit_per_sale, points: int = 20000) -> np.ndarray:
    """Chance that each price earns the most per customer, given these results.

    Starts from no opinion about the share who buy (a flat prior), then averages
    over what the results leave possible.
    """
    x, n, m = (np.asarray(v, float) for v in (buyers, customers, profit_per_sale))
    a, b = x + 1, n - x + 1
    u = (np.arange(points) + 0.5) / points
    out = np.empty(len(m))
    for i in range(len(m)):
        profit = stats.beta.ppf(u, a[i], b[i]) * m[i]
        others = [stats.beta.cdf(profit / m[j], a[j], b[j]) for j in range(len(m)) if j != i]
        out[i] = np.prod(others, axis=0).mean()
    return out / out.sum()


def uneven_p(customers) -> float:
    """Chance of groups at least this uneven if customers were split equally at random."""
    return float(stats.chisquare(customers).pvalue)


def read_test(prices, customers, buyers, cost: float, min_gain: float = 0.10, confidence: float = 0.95,
              power: float = 0.80) -> dict:
    """Read the results. `min_gain` is the smallest gain worth acting on, as a share of current profit."""
    price, n, x = (np.asarray(v, float) for v in (prices, customers, buyers))
    if (price <= cost).any():
        raise ValueError("Every price must be above the unit cost.")
    if len(set(price)) < len(price):
        raise ValueError("Every price must be different.")
    if (n < 1).any() or (x > n).any() or (x < 0).any():
        raise ValueError("Each group needs at least one customer, and no more buyers than customers.")
    if x[0] == 0:
        raise ValueError("The current price needs at least one buyer to compare with.")
    m, k = price - cost, len(price) - 1
    each = 1 - (1 - confidence) / k  # split across the comparisons with the current price
    low, high = wilson(x, n, confidence)
    t = pd.DataFrame({"price": price, "customers": n.astype(int), "buyers": x.astype(int), "share": x / n,
                      "profit": m * x / n, "lower": m * low, "upper": m * high, "chance_best": chance_best(x, n, m)})
    gains = [(np.nan, np.nan, np.nan)] + [gain_range(x[i], n[i], m[i], x[0], n[0], m[0], each) for i in range(1, k + 1)]
    t[["gain", "gain_lower", "gain_upper"]] = gains
    now = t["profit"].iloc[0]
    bar = min_gain * now

    rest = t.iloc[1:]
    winners = rest[(rest["gain"] >= bar) & (rest["gain_lower"] > 0)]
    if len(winners):
        verdict, pick = "Change the Price", int(winners["profit"].idxmax())
    elif (rest["gain_upper"] < bar).all():
        verdict, pick = "Keep the Price", 0
    else:
        verdict, pick = "Keep Testing", int(rest["gain_upper"].idxmax())

    # Smallest gain this test would reliably show, and the customers needed to show the one that matters.
    z = stats.norm.isf((1 - each) / 2) + stats.norm.ppf(power)
    spread = m**2 * (x / n) * (1 - x / n)
    detectable = float(max(z * math.sqrt(spread[i] / n[i] + spread[0] / n[0]) for i in range(1, k + 1)))
    needed = math.ceil(max(z**2 * (spread[i] + spread[0]) / bar**2 for i in range(1, k + 1))) if bar > 0 else None
    return {"table": t, "verdict": verdict, "pick": pick, "bar": bar, "detectable": detectable, "needed": needed,
            "uneven_p": uneven_p(n), "few_buyers": bool((x < FEWEST_BUYERS).any()), "size_ratio": float(n.min() / n.max())}
