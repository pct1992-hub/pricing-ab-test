"""Plan a price test: customers, weeks, break-even sales, and profit at risk.

The outcome behind the test size is the share of customers who buy. Each tested
price is compared with the current price, and the confidence level is split
across those comparisons (Bonferroni), so testing more prices needs more customers.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import optimize, stats


def z_values(confidence: float, power: float, comparisons: int) -> tuple[float, float]:
    alpha = (1 - confidence) / comparisons
    return float(stats.norm.isf(alpha / 2)), float(stats.norm.ppf(power))


def customers_needed(base: float, new: float, confidence: float = 0.95, power: float = 0.80, comparisons: int = 1) -> int:
    """Customers for each price to tell two buying shares apart (two-sided test, equal groups)."""
    if not (0 < base < 1 and 0 < new < 1) or base == new:
        raise ValueError("Shares must differ and lie between 0 and 1.")
    z_a, z_b = z_values(confidence, power, comparisons)
    mid = (base + new) / 2
    root = z_a * math.sqrt(2 * mid * (1 - mid)) + z_b * math.sqrt(base * (1 - base) + new * (1 - new))
    return math.ceil((root / (new - base)) ** 2)


def break_even_change(current: float, new: float, cost: float) -> float:
    """Change in sales that leaves profit the same, as a share of current sales."""
    return (current - cost) / (new - cost) - 1


def clear_gain_change(share: float, current: float, new: float, cost: float, customers: int,
                      confidence: float = 0.95, power: float = 0.80, comparisons: int = 1) -> float:
    """Change in sales at which the test would show that the new price earns more per customer.

    Always beyond the break-even change, because the gain has to stand out from
    chance. NaN if even selling to every customer would not be enough.
    """
    z = sum(z_values(confidence, power, comparisons))
    m0, m1 = current - cost, new - cost

    def shortfall(p: float) -> float:
        se = math.sqrt((m1**2 * p * (1 - p) + m0**2 * share * (1 - share)) / customers)
        return m1 * p - m0 * share - z * se

    low = share * m0 / m1
    if low >= 1 or shortfall(1.0) < 0:
        return math.nan
    return optimize.brentq(shortfall, low, 1.0) / share - 1


def profit_at_risk(share: float, current: float, new: float, cost: float, customers: int) -> float:
    """Most profit the test could cost at one price, compared with charging the current price.

    A lower price does its worst if sales don't rise at all. A higher price does
    its worst if nobody buys.
    """
    kept = (new - cost) if new < current else 0.0
    return customers * share * ((current - cost) - kept)


def plan_test(current: float, cost: float, prices: list[float], share: float, change: float, weekly: int,
              in_test: float = 1.0, confidence: float = 0.95, power: float = 0.80) -> dict:
    """The full plan. `prices` leaves out the current price; `change` is a share of current sales."""
    k, groups = len(prices), len(prices) + 1
    if min([current, *prices]) <= cost:
        raise ValueError("Every price must be above the unit cost.")
    if len({current, *prices}) < groups:
        raise ValueError("Every price must be different.")
    if share * (1 + change) >= 1:
        raise ValueError("That change would mean more buyers than customers.")
    # Sales are expected to rise at a lower price and fall at a higher one.
    needed = max(customers_needed(share, share * (1 + change if p < current else 1 - change), confidence, power, k)
                 for p in prices)
    per_week = weekly * in_test / groups
    weeks = math.ceil(needed / per_week)
    each = math.floor(weeks * per_week)
    rows = [{"price": current, "profit_per_sale": current - cost, "break_even": np.nan, "clear_gain": np.nan, "at_risk": 0.0}]
    rows += [{"price": p, "profit_per_sale": p - cost, "break_even": break_even_change(current, p, cost),
              "clear_gain": clear_gain_change(share, current, p, cost, each, confidence, power, k),
              "at_risk": profit_at_risk(share, current, p, cost, each)} for p in prices]
    table = pd.DataFrame(rows)
    table.insert(1, "price_change", table["price"] / current - 1)
    return {"needed": needed, "weeks": weeks, "each": each, "groups": groups, "total": needed * groups,
            "at_risk": float(table["at_risk"].sum()), "table": table}


def weeks_by_change(share: float, changes, weekly: int, in_test: float, prices_below: bool, prices_above: bool,
                    comparisons: int, confidence: float, power: float) -> pd.DataFrame:
    """Test length for a range of target changes, to show what precision costs."""
    rows = []
    for c in changes:
        ends = [share * (1 + c)] * prices_below + [share * (1 - c)] * prices_above
        if max(ends) >= 1 or min(ends) <= 0:
            continue
        n = max(customers_needed(share, e, confidence, power, comparisons) for e in ends)
        rows.append({"change": c, "customers": n, "weeks": n * (comparisons + 1) / (weekly * in_test)})
    return pd.DataFrame(rows)
