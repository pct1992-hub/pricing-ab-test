"""Price increases, customer groups, and the comparison with and without risk groups."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .models import _clusters, dummies

BANDS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]


def naive_vs_adjusted(df: pd.DataFrame) -> pd.DataFrame:
    """Application rate by price band: all customers mixed, then within comparison groups."""
    band = pd.cut(df["offer_rate"], BANDS, right=False)
    d = pd.get_dummies(band, dtype=float)
    y = df["applied"].astype(float)
    rows = []
    for method, controls in [("Mixed Together", None), ("Within Risk Group and Wave", dummies(df["compare_group"]))]:
        x = d.set_axis([str(c.left) for c in d.columns], axis=1)
        if controls is not None:
            controls = controls - controls.mean()  # so each band is read at the average customer mix
            x = pd.concat([x, controls.iloc[:, 1:]], axis=1)
        fit = sm.OLS(y, x).fit(cov_type="cluster", cov_kwds=_clusters(df))
        for c in d.columns:
            k = str(c.left)
            low, high = fit.conf_int().loc[k]
            rows.append({"rate": f"{c.left} to under {c.right}", "method": method, "application_rate": fit.params[k],
                         "lower": low, "upper": high, "offers": int(d[c].sum())})
    return pd.DataFrame(rows)


def bend_at_normal(df: pd.DataFrame, draws: int = 2000, seed: int = 20261231) -> dict:
    """Pilot only: is the drop per point steeper above the normal rate than below it?

    Redraws the rates within comparison groups to see how large a bend chance
    alone would show if the price had no effect.
    """
    w = df[df["wave"] == 1]
    code, groups = pd.factorize(w["compare_group"])
    y, rate, normal = w["applied"].to_numpy(float), w["offer_rate"].to_numpy(), w["normal_rate"].to_numpy()
    g = np.eye(len(groups))[code]

    def design(r):
        gap = r - normal
        return np.column_stack([np.minimum(gap, 0), np.maximum(gap, 0), g])

    fit = sm.OLS(y, design(rate)).fit(cov_type="HC1")
    pick = np.zeros(2 + len(groups))
    pick[:2] = [-1, 1]
    t = fit.t_test(pick)
    rng = np.random.default_rng(seed)
    places = [np.flatnonzero(code == k) for k in range(len(groups))]
    hits, seen = 0, abs(fit.params[1] - fit.params[0])
    for _ in range(draws):
        r = rate.copy()
        for i in places:
            r[i] = rate[rng.permutation(i)]
        b = np.linalg.lstsq(design(r), y, rcond=None)[0]
        hits += abs(b[1] - b[0]) >= seen
    ci = fit.conf_int()
    return {"below": fit.params[0], "below_range": tuple(ci[0]), "above": fit.params[1], "above_range": tuple(ci[1]),
            "bend": float(t.effect[0]), "bend_range": tuple(t.conf_int()[0]), "p": (hits + 1) / (draws + 1),
            "applicants_above": int(y[rate > normal].sum())}


def _difference(d: pd.DataFrame, terms: pd.DataFrame, extra: pd.DataFrame | None = None) -> float:
    x = pd.concat([d[["offer_rate"]], terms, dummies(d["compare_group"])] + ([extra] if extra is not None else []), axis=1)
    fit = sm.OLS(d["applied"].astype(float), x.astype(float)).fit(cov_type="cluster", cov_kwds=_clusters(d))
    pick = np.zeros((terms.shape[1], x.shape[1]))
    for i in range(terms.shape[1]):
        pick[i, 1 + i] = 1
    return float(fit.wald_test(pick, scalar=True).pvalue)


def group_differences(df: pd.DataFrame) -> pd.DataFrame:
    """The three comparisons chosen in the plan, with Holm-adjusted p-values."""
    by_risk = pd.DataFrame({r: df["offer_rate"] * (df["risk"] == r) for r in ("LOW", "MEDIUM")})
    p = {"Risk Group": _difference(df, by_risk)}

    high = df[df["risk"] == "HIGH"]
    away = (high["dormancy"] > 12).astype(float)
    p["Recency (High Risk Only)"] = _difference(
        high, (high["offer_rate"] * away).to_frame("x"), away.to_frame("away"))

    loans = df[df["trcount"].notna()]
    many = (loans["trcount"] >= 3).astype(float)
    extra = pd.concat([dummies(loans["risk"]).mul(many, axis=0).add_prefix("many_"),
                       by_risk.loc[loans.index].add_prefix("rate_")], axis=1)
    p["Past Loans"] = _difference(loans, (loans["offer_rate"] * many).to_frame("x"), extra)

    order = sorted(p, key=p.get)
    holm, worst = {}, 0.0
    for i, name in enumerate(order):
        worst = max(worst, min(1.0, p[name] * (len(p) - i)))
        holm[name] = worst
    return pd.DataFrame({"group": list(p), "p": list(p.values()), "p_adjusted": [holm[k] for k in p]})


def above_normal_recheck(df: pd.DataFrame) -> pd.DataFrame:
    """Second look at the published estimate for offers above normal.

    Added after the planned bend test, so it is exploratory. Same regression as
    the authors, then with a customer-level range, then with the recency split.
    """
    a = df[df["above_normal"]]
    y = a["applied"].astype(float)
    published = sm.add_constant(a[["offer4", "low", "med"]].astype(float))
    split = pd.concat([a[["offer4"]].astype(float), dummies(a["compare_group"])], axis=1)
    rows = []
    for label, x, kw in [("As published, grouped by branch", published, {"cov_type": "cluster", "cov_kwds": _clusters(a)}),
                         ("Same estimate, customer-level range", published, {"cov_type": "HC1"}),
                         ("Within recency groups, customer-level range", split, {"cov_type": "HC1"})]:
        m = sm.Probit(y, x).fit(disp=0, **kw).get_margeff(at="mean")
        low, high = m.conf_int()[0]
        rows.append({"version": label, "effect": m.margeff[0], "lower": low, "upper": high})
    return pd.DataFrame(rows)
