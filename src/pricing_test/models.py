"""Models named in analysis_plan.md. Section names in comments match the plan."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import data

GRID_STEP = 0.25
LOWEST_RATE = 3.25
KNOTS = (0.10, 0.50, 0.90)
LOSS_CASES = {"Half": 0.5, "Base": 1.0, "Double": 2.0}


def add_outcomes(df: pd.DataFrame) -> pd.DataFrame:
    """Net revenue per offer. People who did not borrow count as zero."""
    df = df.copy()
    df["interest"] = df["grossinterest"].astype(float)
    df["past_due"] = df["pstdue_average"].astype(float).fillna(0.0)
    for name, share in LOSS_CASES.items():
        df[f"net_{name.lower()}"] = df["interest"] - share * df["past_due"]
    return df


def dummies(groups: pd.Series) -> pd.DataFrame:
    return pd.get_dummies(groups, dtype=float)


def _clusters(df: pd.DataFrame) -> dict:
    return {"groups": pd.factorize(df["branchuse"])[0]}


def linear_effect(df: pd.DataFrame, outcome: str, controls: str = "compare_group", extra=None) -> dict:
    """Change in the outcome per 1 point increase in the rate (least squares)."""
    x = pd.concat([df[["offer_rate"]], dummies(df[controls])], axis=1)
    if extra is not None:
        x = pd.concat([x, extra.loc[df.index]], axis=1)
    fit = sm.OLS(df[outcome].astype(float), x).fit(cov_type="cluster", cov_kwds=_clusters(df))
    low, high = fit.conf_int().loc["offer_rate"]
    return {"effect": fit.params["offer_rate"], "lower": low, "upper": high,
            "p": fit.pvalues["offer_rate"], "offers": int(fit.nobs)}


def demand_effect(df: pd.DataFrame, outcome: str = "applied", controls: str | None = "compare_group", extra=None) -> dict:
    """Average change in a yes or no outcome per 1 point increase (logistic regression)."""
    parts = [df[["offer_rate"]]]
    parts.append(dummies(df[controls]) if controls else pd.DataFrame({"const": 1.0}, index=df.index))
    if extra is not None:
        parts.append(extra.loc[df.index])
    x = pd.concat(parts, axis=1)
    fit = sm.GLM(df[outcome].astype(float), x, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds=_clusters(df))
    # Average marginal effect with a delta-method range.
    p = fit.fittedvalues.to_numpy()
    b = fit.params["offer_rate"]
    w = p * (1 - p)
    grad = ((w * (1 - 2 * p))[:, None] * x.to_numpy()).mean(axis=0) * b
    grad[list(x.columns).index("offer_rate")] += w.mean()
    se = float(np.sqrt(grad @ fit.cov_params().to_numpy() @ grad))
    ame = b * w.mean()
    return {"effect": ame, "lower": ame - 1.959964 * se, "upper": ame + 1.959964 * se,
            "p": fit.pvalues["offer_rate"], "offers": int(fit.nobs), "log_odds": b, "fit": fit}


def spline(rate, knots) -> np.ndarray:
    """Restricted cubic spline: a smooth curve that is straight past the end knots."""
    r = np.asarray(rate, float)
    k = np.asarray(knots, float)
    cube = lambda v: np.clip(v, 0, None) ** 3  # noqa: E731
    cols = [r]
    for j in range(len(k) - 2):
        cols.append((cube(r - k[j]) - cube(r - k[-2]) * (k[-1] - k[j]) / (k[-1] - k[-2])
                     + cube(r - k[-1]) * (k[-2] - k[j]) / (k[-1] - k[-2])) / (k[-1] - k[0]) ** 2)
    return np.column_stack(cols)


def price_grid(risk: str) -> np.ndarray:
    top = data.NORMAL_RATE[risk]
    return np.arange(LOWEST_RATE, top + 1e-9, GRID_STEP)


class Curves:
    """Outcome per offer by price, for each risk group, with ranges from resampling branches."""

    def __init__(self, df: pd.DataFrame, outcomes: list[str], draws: int = 2000,
                 seed: int = 20261231, curved: bool = True):
        self.outcomes, self.draws = outcomes, draws
        branches = df.groupby("branchuse")["wave"].agg(lambda w: w.mode().iloc[0])
        self.branches = branches.index
        rng = np.random.default_rng(seed)
        counts = np.zeros((draws, len(branches)))
        for wave in np.unique(branches):
            idx = np.flatnonzero(branches.to_numpy() == wave)
            picks = rng.choice(idx, size=(draws, len(idx)))
            for d in range(draws):
                counts[d] += np.bincount(picks[d], minlength=len(branches))
        self.counts = counts
        self.parts = {risk: self._fit(df[df["risk"] == risk], risk, curved) for risk in data.RISK_ORDER
                      if (df["risk"] == risk).any()}

    def _fit(self, d: pd.DataFrame, risk: str, curved: bool) -> dict:
        knots = np.quantile(d["offer_rate"], KNOTS)
        basis = (lambda r: spline(r, knots)) if curved else (lambda r: np.asarray(r, float)[:, None])
        dm = dummies(d["compare_group"])
        x = np.column_stack([basis(d["offer_rate"]), dm])
        y = d[self.outcomes].to_numpy(float)
        code = pd.Categorical(d["branchuse"], categories=self.branches).codes
        nb, k, m = len(self.branches), x.shape[1], y.shape[1]
        xx = np.zeros((nb, k, k)); xy = np.zeros((nb, k, m)); sx = np.zeros((nb, k)); n = np.zeros(nb)
        for b in np.unique(code):
            i = code == b
            xx[b], xy[b], sx[b], n[b] = x[i].T @ x[i], x[i].T @ y[i], x[i].sum(0), i.sum()
        grid = price_grid(risk)
        g = basis(grid)
        q = g.shape[1]

        def solve(w):
            beta = np.linalg.pinv(np.tensordot(w, xx, 1), hermitian=True) @ np.tensordot(w, xy, 1)
            base = (w @ sx)[q:] / (w @ n) @ beta[q:]  # average over the group's own mix
            return g @ beta[:q] + base

        point = solve(np.ones(nb))
        boot = np.stack([solve(w) for w in self.counts])
        return {"grid": grid, "point": point, "boot": boot}

    def level(self, risk: str, outcome: str) -> pd.DataFrame:
        p, j = self.parts[risk], self.outcomes.index(outcome)
        low, high = np.quantile(p["boot"][:, :, j], [0.025, 0.975], axis=0)
        return pd.DataFrame({"risk_group": risk.title(), "rate": p["grid"], "estimate": p["point"][:, j],
                             "lower": low, "upper": high})

    def gains(self, outcome: str) -> tuple[pd.DataFrame, float]:
        """Gain over the normal price, with ranges widened for searching every price and group."""
        j = self.outcomes.index(outcome)
        rows, tmax = [], np.zeros(self.draws)
        for risk, p in self.parts.items():
            est = p["point"][:-1, j] - p["point"][-1, j]
            draw = p["boot"][:, :-1, j] - p["boot"][:, -1:, j]
            se = draw.std(axis=0, ddof=1)
            tmax = np.maximum(tmax, np.abs((draw - est) / se).max(axis=1))
            rows.append(pd.DataFrame({"risk_group": risk.title(), "rate": p["grid"][:-1], "gain": est, "se": se,
                                      "net_at_normal": p["point"][-1, j]}))
        out = pd.concat(rows, ignore_index=True)
        crit = float(np.quantile(tmax, 0.95))
        out["lower"], out["upper"] = out["gain"] - crit * out["se"], out["gain"] + crit * out["se"]
        return out, crit


def verdicts(curves: Curves, min_share: float = 0.10, min_rand: float = 1.0) -> pd.DataFrame:
    """Apply the decision rule in the plan to each risk group."""
    base, _ = curves.gains("net_base")
    other = {c: curves.gains(f"net_{c}")[0] for c in ("half", "double")}
    rows = []
    for risk, g in base.groupby("risk_group", sort=False):
        normal = g["net_at_normal"].iloc[0]
        bar = max(min_share * normal, min_rand)
        i = g["gain"].idxmax()
        best = g.loc[i]
        steady = all(o.loc[i, "gain"] > 0 for o in other.values()) and best["gain"] > 0
        if best["gain"] >= bar and best["lower"] > 0 and steady:
            verdict = "Change the price"
        elif (g["upper"] < bar).all():
            verdict = "Keep the price"
        else:
            verdict = "Can't tell"
        normal_rate = data.NORMAL_RATE[risk.upper()]
        rows.append({"risk_group": risk, "normal_rate": normal_rate, "net_at_normal": normal, "bar": bar,
                     "top_price": best["rate"] if best["gain"] > 0 else normal_rate,
                     "best_lower_price": best["rate"], "gain": best["gain"], "lower": best["lower"], "upper": best["upper"],
                     "gain_half_losses": other["half"].loc[i, "gain"], "gain_double_losses": other["double"].loc[i, "gain"],
                     "verdict": verdict})
    return pd.DataFrame(rows)
