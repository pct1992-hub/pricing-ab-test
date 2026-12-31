"""Tests on made-up customers with a known answer."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pricing_test import checks, data, models, precision  # noqa: E402


@pytest.fixture(scope="module")
def customers():
    rng = np.random.default_rng(3)
    n = 40000
    risk = rng.choice(["LOW", "MEDIUM", "HIGH"], n, p=[0.3, 0.2, 0.5])
    normal = pd.Series(risk).map(data.NORMAL_RATE).to_numpy()
    rate = np.round(rng.uniform(3.25, normal), 2)
    base = pd.Series(risk).map({"LOW": 0.40, "MEDIUM": 0.30, "HIGH": 0.20}).to_numpy()
    applied = (rng.random(n) < base - 0.01 * rate).astype(float)
    wave = rng.integers(2, 4, n)
    return pd.DataFrame({"risk": risk, "offer_rate": rate, "normal_rate": normal, "wave": wave, "applied": applied,
                         "compare_group": pd.Series(risk) + "_" + pd.Series(wave).astype(str),
                         "branchuse": (wave * 100 + rng.integers(0, 30, n)).astype(str),
                         "net_base": 2.0 * rate + rng.normal(0, 5, n)})


def test_effects_recover_the_truth(customers):
    assert models.linear_effect(customers, "applied")["effect"] == pytest.approx(-0.01, abs=0.003)
    assert models.demand_effect(customers)["effect"] == pytest.approx(-0.01, abs=0.003)


def test_mixing_risk_groups_misleads(customers):
    mixed = models.demand_effect(customers, controls=None)["effect"]
    assert mixed < models.demand_effect(customers)["effect"] - 0.005


def test_curve_finds_a_known_gain_and_keeps_the_price(customers):
    d = customers.assign(net_half=customers["net_base"], net_double=customers["net_base"])
    c = models.Curves(d, ["net_base", "net_half", "net_double"], draws=200)
    gains, _ = c.gains("net_base")
    one_below = gains[(gains["risk_group"] == "High") & (gains["rate"] == 10.75)]["gain"].iloc[0]
    assert one_below == pytest.approx(-2.0, abs=0.3)
    assert set(models.verdicts(c)["verdict"]) == {"Keep the price"}


def test_rule_recommends_a_clear_winner(customers):
    d = customers.assign(net_base=30 - customers["net_base"])
    d = d.assign(net_half=d["net_base"], net_double=d["net_base"])
    v = models.verdicts(models.Curves(d, ["net_base", "net_half", "net_double"], draws=200))
    assert set(v["verdict"]) == {"Change the price"}
    assert (v["best_lower_price"] <= 3.75).all()


def test_spline_is_straight_past_the_last_knot():
    s = models.spline([10, 11, 12, 13], [4, 6, 9])[:, 1]
    assert np.diff(s, 2) == pytest.approx(0, abs=1e-9)


def test_adjusted_bands_undo_the_mix(customers):
    t = checks.naive_vs_adjusted(customers).set_index(["method", "rate"])["application_rate"]
    adjusted = t["Within Risk Group and Wave"]
    drop = adjusted.iloc[0] - adjusted.iloc[-1]
    assert drop == pytest.approx(0.08, abs=0.02)
    assert t["Mixed Together"].iloc[0] - t["Mixed Together"].iloc[-1] > drop


def test_more_offers_above_normal_are_needed_for_a_smaller_bend(customers):
    d = customers.assign(rate_gap=customers["offer_rate"] - customers["normal_rate"])
    d.loc[d.index[:500], "rate_gap"] = 1.0 + np.arange(500) % 3
    big, small = (precision.offers_above_needed(d, b)["offers_above_needed"] for b in (0.02, 0.01))
    assert small > 3.5 * big
    now = precision.offers_above_needed(d, 0.02)["detectable_bend_now"]
    assert precision.offers_above_needed(d, now * 1.0001)["offers_above_needed"] == pytest.approx(500, abs=2)
