"""Check that customers offered different prices look alike.

Rates were drawn at random within a risk group, wave by wave. So the checks
compare customers only within the same risk group and wave.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Column, label. All were known before the letters went out.
CHARACTERISTICS = [
    ("dormancy", "Months Since Last Loan"),
    ("trcount", "Number of Past Loans"),
    ("log_last_loan", "Last Loan Amount (Log)"),
    ("lastterm", "Last Loan Length (Months)"),
    ("log_income", "Monthly Income (Log)"),
    ("appscore", "Lender's Credit Score"),
    ("credit_score", "Outside Credit Score"),
    ("itczero", "No Outside Credit Score"),
    ("female_clean", "Female"),
    ("age_clean", "Age"),
    ("married", "Married"),
    ("dependants", "Number of Dependents"),
    ("edhi", "More Educated (Predicted)"),
    ("rural", "Rural"),
]


def _within(x: np.ndarray, codes: np.ndarray, k: int) -> np.ndarray:
    """Subtract the group average."""
    n = np.bincount(codes, minlength=k)
    if x.ndim == 1:
        return x - (np.bincount(codes, x, minlength=k) / np.maximum(n, 1))[codes]
    return np.column_stack([_within(x[:, j], codes, k) for j in range(x.shape[1])])


def balance_by_characteristic(
    df: pd.DataFrame, rate: str = "offer_rate", cell: str = "cell", cluster: str = "branchuse"
) -> pd.DataFrame:
    """Difference in each characteristic per 1 point increase in the rate.

    Differences are in standard deviations, so they share one scale. The range
    allows for customers in one branch being alike.
    """
    rows = []
    for col, label in CHARACTERISTICS:
        d = df[[col, rate, cell, cluster]].dropna()
        codes, cells = pd.factorize(d[cell])
        x = _within(d[rate].to_numpy(float), codes, len(cells))
        y = _within(d[col].to_numpy(float), codes, len(cells))
        sd = y.std()
        slope = (x @ y) / (x @ x)
        resid = y - slope * x
        g, names = pd.factorize(d[cluster])
        score = np.bincount(g, x * resid, minlength=len(names))
        n, m, k = len(d), len(names), len(cells) + 1
        adj = m / (m - 1) * (n - 1) / (n - k)
        se = np.sqrt(adj * (score @ score)) / (x @ x)
        rows.append((label, n, slope / sd, (slope - 1.96 * se) / sd, (slope + 1.96 * se) / sd, slope / se))
    return pd.DataFrame(rows, columns=["characteristic", "offers", "difference_sd", "lower", "upper", "t"])


def _design_matrix(df: pd.DataFrame) -> np.ndarray:
    """All characteristics together. Missing values get the average plus a flag."""
    cols = []
    for col, _ in CHARACTERISTICS:
        v = df[col].astype(float)
        miss = v.isna()
        if miss.all():  # Income was not recorded for the pilot wave.
            continue
        cols.append(v.fillna(v.mean()).to_numpy())
        if miss.any():
            cols.append(miss.astype(float).to_numpy())
    return np.column_stack(cols)


def characteristics_as_controls(df: pd.DataFrame, cell: str = "compare_group") -> pd.DataFrame:
    """The characteristics as extra controls, without columns that repeat each other or the groups."""
    x = _design_matrix(df)
    codes, cells = pd.factorize(df[cell])
    keep, basis = [], np.empty((len(df), 0))
    for j in range(x.shape[1]):
        v = _within(x[:, j], codes, len(cells))
        size = np.linalg.norm(v)
        if size > 1e-8:
            v = v - basis @ (basis.T @ v)
        if size > 1e-8 and np.linalg.norm(v) > 1e-6 * size:
            keep.append(j)
            basis = np.column_stack([basis, v / np.linalg.norm(v)])
    z = x[:, keep]
    return pd.DataFrame((z - z.mean(0)) / z.std(0), index=df.index).add_prefix("z")


def joint_test(
    df: pd.DataFrame, rate: str = "offer_rate", cell: str = "cell", draws: int = 2000, seed: int = 20261230
) -> dict:
    """Can all the characteristics together predict the rate?

    The p-value comes from redrawing the rates: shuffle them within risk group
    and wave many times, as the lender's own draw would have, and count how
    often chance alone predicts them as well as the real assignment.
    """
    codes, cells = pd.factorize(df[cell])
    k = len(cells)
    y = _within(df[rate].to_numpy(float), codes, k)
    x = _within(_design_matrix(df), codes, k)
    u, s, _ = np.linalg.svd(x, full_matrices=False)
    q = u[:, s > s[0] * 1e-9]
    total = y @ y
    r2 = ((q.T @ y) ** 2).sum() / total

    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(codes == c) for c in range(k)]
    hits = 0
    for _ in range(draws):
        p = np.empty_like(y)
        for idx in groups:
            p[idx] = y[rng.permutation(idx)]
        hits += ((q.T @ p) ** 2).sum() / total >= r2
    return {"offers": len(df), "share_explained": r2, "p_value": (hits + 1) / (draws + 1)}


def thirds_table(df: pd.DataFrame, rate: str = "offer_rate", cell: str = "cell") -> pd.DataFrame:
    """Average characteristic for the lowest, middle, and highest third of rates.

    Thirds are cut within each risk group and wave, then averaged with the same
    weights, so the risk mix is the same in every column.
    """
    rank = df.groupby(cell)[rate].rank(pct=True, method="average")
    third = pd.cut(rank, [0, 1 / 3, 2 / 3, 1], labels=["lowest", "middle", "highest"])
    weights = df[cell].value_counts(normalize=True)
    out = {}
    for col, label in CHARACTERISTICS:
        m = df.groupby([cell, third], observed=True)[col].mean().unstack()
        out[label] = m.mul(weights, axis=0).sum() / weights.sum()
    return pd.DataFrame(out).T.reset_index(names="characteristic")
