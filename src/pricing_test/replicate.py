"""Reproduce the published figures with the authors' own method."""

from __future__ import annotations

import pandas as pd
import statsmodels.api as sm

CONTROLS = ["low", "med", "waved2", "waved3"]
# Working paper version, per 1 point increase in the monthly rate, with standard errors.
PUBLISHED = {
    "Share who applied, at or below normal": (-0.00289, 0.00047),
    "Share who applied, above normal": (-0.01723, 0.00160),
    "Amount borrowed per offer": (-4.368, 1.093),
    "Interest revenue per offer": (2.553, 0.438),
    "Average past due, per borrower": (12.161, 3.523),
}


def _fit(df, outcome, model):
    use = [c for c in CONTROLS if df[c].nunique() > 1]
    x = sm.add_constant(df[["offer4"] + use].astype(float))
    kw = {"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(df["branchuse"])[0]}}
    y = df[outcome].astype(float)
    if model == "probit":
        fit = sm.Probit(y, x).fit(disp=0, **kw)
        frame = fit.get_margeff(at="mean").summary_frame().loc["offer4"]
        return frame["dy/dx"], frame["Std. Err."], int(fit.nobs)
    fit = sm.OLS(y, x).fit(**kw)
    return fit.params["offer4"], fit.bse["offer4"], int(fit.nobs)


def published_comparison(df: pd.DataFrame) -> pd.DataFrame:
    low = df[~df["above_normal"]]
    rev = low[low["no_surprise"]]
    runs = [(low, "applied", "probit"), (df[df["above_normal"]], "applied", "probit"),
            (rev, "loansize", "ols"), (rev, "grossinterest", "ols"), (rev[rev["tookup"] == 1], "pstdue_average", "ols")]
    rows = []
    for (label, (est, se)), run in zip(PUBLISHED.items(), runs):
        b, s, n = _fit(*run)
        rows.append({"measure": label, "published": est, "published_se": se, "this_analysis": b, "se": s, "offers": n})
    return pd.DataFrame(rows)
