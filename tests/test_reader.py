"""Check the app's results reader against statsmodels, scipy, and simulation."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pricing_test import reader  # noqa: E402

proportion = pytest.importorskip("statsmodels.stats.proportion")


@pytest.mark.parametrize("x,n", [(0, 50), (3, 40), (500, 10000), (40, 40)])
def test_range_for_one_price_matches_statsmodels(x, n):
    assert reader.wilson(x, n) == pytest.approx(proportion.proportion_confint(x, n, method="wilson"), abs=1e-9)


@pytest.mark.parametrize("x1,n1,x0,n0", [(575, 10000, 500, 10000), (12, 90, 5, 110), (3, 40, 9, 35)])
def test_gain_range_matches_statsmodels_when_profit_per_sale_is_equal(x1, n1, x0, n0):
    d, low, high = reader.gain_range(x1, n1, 1, x0, n0, 1)
    assert (low, high) == pytest.approx(proportion.confint_proportions_2indep(x1, n1, x0, n0, method="newcomb"), abs=1e-6)
    assert d == pytest.approx(x1 / n1 - x0 / n0)


@pytest.mark.parametrize("n1,p1,n0,p0", [(8000, 0.06, 8000, 0.05), (300, 0.05, 900, 0.04)])
def test_gain_range_holds_the_truth_95_percent_of_the_time(n1, p1, n0, p0):
    rng, runs = np.random.default_rng(4), 4000
    truth = 25 * p1 - 30 * p0
    hits = 0
    for a, b in zip(rng.binomial(n1, p1, runs), rng.binomial(n0, p0, runs)):
        _, low, high = reader.gain_range(a, n1, 25, b, n0, 30)
        hits += low <= truth <= high
    assert hits / runs == pytest.approx(0.95, abs=0.012)


def test_chance_best_matches_simulation():
    x, n, m = np.array([500, 575, 450]), np.array([10000, 9000, 11000]), np.array([30.0, 25.0, 35.0])
    draws = np.random.default_rng(5).beta(x + 1, n - x + 1, size=(400000, 3)) * m
    simulated = np.bincount(draws.argmax(axis=1), minlength=3) / 400000
    assert reader.chance_best(x, n, m) == pytest.approx(simulated, abs=0.004)


def test_chance_best_is_even_for_equal_results():
    assert reader.chance_best([50, 50], [1000, 1000], [30, 30]) == pytest.approx([0.5, 0.5], abs=1e-3)


def test_verdicts():
    change = reader.read_test([50, 45], [10000, 10000], [500, 800], 20)
    assert change["verdict"] == "Change the Price" and change["pick"] == 1
    # Sales rose 15%, which is less than the 20% needed to pay for the lower price.
    assert reader.read_test([50, 45], [10000, 10000], [500, 575], 20)["verdict"] == "Keep the Price"
    unsure = reader.read_test([50, 45], [1000, 1000], [50, 62], 20)
    assert unsure["verdict"] == "Keep Testing" and unsure["detectable"] > unsure["bar"]


def test_a_real_but_small_gain_does_not_change_the_price():
    r = reader.read_test([50, 45], [4_000_000, 4_000_000], [200_000, 250_000], 20, min_gain=0.10)
    assert 0 < r["table"]["gain_lower"].iloc[1] and r["table"]["gain"].iloc[1] < r["bar"]
    assert r["verdict"] == "Keep the Price"


def test_false_alarms_stay_rare_with_five_prices():
    """Four new prices that all earn exactly the same as the current one."""
    prices, cost, n = [50, 45, 40, 55, 60], 20, 5000
    true = [0.05 * 30 / (p - cost) for p in prices]
    rng, runs = np.random.default_rng(6), 600
    alarms = 0
    for _ in range(runs):
        x = [rng.binomial(n, p) for p in true]
        gains = [reader.gain_range(x[i], n, prices[i] - cost, x[0], n, 30, 1 - 0.05 / 4)[1] for i in range(1, 5)]
        alarms += max(gains) > 0
    assert alarms / runs < 0.05


def test_uneven_groups_are_caught_but_ordinary_chance_is_not():
    assert reader.uneven_p([10000, 9300]) < reader.UNEVEN_P
    assert reader.uneven_p([10000, 9900]) > reader.UNEVEN_P


@pytest.mark.parametrize("prices,customers,buyers", [([50, 20], [10, 10], [1, 1]), ([50, 50], [10, 10], [1, 1]),
                                                     ([50, 45], [10, 10], [1, 11]), ([50, 45], [10, 10], [0, 1])])
def test_impossible_results_are_refused(prices, customers, buyers):
    with pytest.raises(ValueError):
        reader.read_test(prices, customers, buyers, 20)
