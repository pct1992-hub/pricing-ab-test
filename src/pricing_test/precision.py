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
