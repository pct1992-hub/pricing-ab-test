"""Tests on made-up customers, so they run without the real data."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pricing_test import balance, data  # noqa: E402


def fake_raw(n=6000, seed=1, tie_rate_to_recency=False):
    rng = np.random.default_rng(seed)
    risk = rng.choice(["LOW", "MEDIUM", "HIGH"], n)
    normal = pd.Series(risk).map(data.NORMAL_RATE).to_numpy()
    dormancy = rng.integers(0, 25, n)
    pull = dormancy / 24 * 2 if tie_rate_to_recency else 0
    offer = np.round(normal - rng.uniform(0, 4, n) + pull, 2)
    score = rng.normal(600, 50, n)
    return pd.DataFrame({
        "offer4": offer.astype("float32"),
        "final4": np.where(rng.random(n) < 0.6, offer, offer - 0.5).astype("float32"),
        "risk": risk, "wave": rng.integers(1, 4, n), "branchuse": rng.integers(0, 40, n).astype(str),
        "dormancy": dormancy, "trcount": rng.integers(1, 10, n).astype(float),
        "lnlastamount": rng.normal(7, 1, n), "lastterm": rng.choice([4, 6, 12], n),
        "grossincome": rng.lognormal(1, 0.5, n), "appscore": rng.normal(30, 5, n),
        "itcscore": score, "itczero": np.zeros(n), "female": rng.integers(0, 2, n),
        "age": rng.normal(40, 10, n), "married": rng.integers(0, 2, n), "dependants": rng.integers(0, 5, n),
        "edhi": rng.integers(0, 2, n), "rural": rng.integers(0, 2, n), "applied": rng.integers(0, 2, n),
    })


def test_normal_rate_is_not_counted_as_above():
    raw = fake_raw(30)
    raw["risk"], raw["offer4"], raw["final4"] = "HIGH", np.float32(11.75), np.float32(11.75)
    df = data.add_design_columns(raw)
    assert not df["above_normal"].any()
    assert df["no_surprise"].all()


def test_design_table_has_no_outcomes():
    df = data.design_only(data.add_design_columns(fake_raw(100)))
    assert not set(data.OUTCOMES) & set(df.columns)


def test_balance_matches_statsmodels():
    smf = pytest.importorskip("statsmodels.formula.api")
    df = data.add_design_columns(fake_raw())
    ours = balance.balance_by_characteristic(df).set_index("characteristic").loc["Months Since Last Loan", "t"]
    fit = smf.ols("dormancy ~ offer_rate + C(cell)", df).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(df["branchuse"])[0]})
    assert ours == pytest.approx(fit.tvalues["offer_rate"], rel=1e-6)


def test_joint_test_passes_a_fair_draw_and_catches_an_unfair_one():
    fair = data.add_design_columns(fake_raw())
    unfair = data.add_design_columns(fake_raw(tie_rate_to_recency=True))
    assert balance.joint_test(fair, draws=200)["p_value"] > 0.05
    assert balance.joint_test(unfair, draws=200)["p_value"] < 0.01


def test_wrong_file_is_refused(tmp_path):
    (tmp_path / data.ZIP_NAME).write_bytes(b"not the data")
    with pytest.raises(ValueError):
        data.load_raw(tmp_path)
