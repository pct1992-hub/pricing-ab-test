"""Check the app's test planner against statsmodels and by simulation."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pricing_test import planner, reader  # noqa: E402

proportion = pytest.importorskip("statsmodels.stats.proportion")


@pytest.mark.parametrize("base,new", [(0.05, 0.06), (0.05, 0.04), (0.30, 0.33), (0.002, 0.003), (0.80, 0.70)])
@pytest.mark.parametrize("confidence,power", [(0.95, 0.80), (0.90, 0.90), (0.99, 0.70)])
@pytest.mark.parametrize("comparisons", [1, 4])
def test_customers_needed_matches_statsmodels(base, new, confidence, power, comparisons):
    n = planner.customers_needed(base, new, confidence, power, comparisons)
    alpha = (1 - confidence) / comparisons

    def check(size):
        return proportion.power_proportions_2indep(new - base, base, size, alpha=alpha, return_results=False)

    assert check(n) >= power - 1e-6
    assert check(n - 1) < power + 1e-6


def test_simulated_tests_reach_the_promised_power():
    rng = np.random.default_rng(1)
    n, runs = planner.customers_needed(0.05, 0.06), 20000
    a, b = rng.binomial(n, 0.05, runs) / n, rng.binomial(n, 0.06, runs) / n
    mid = (a + b) / 2
    found = np.abs(b - a) / np.sqrt(2 * mid * (1 - mid) / n) > 1.959964
    assert found.mean() == pytest.approx(0.80, abs=0.012)


def test_break_even_leaves_profit_unchanged():
    change = planner.break_even_change(50, 45, 20)
    assert change == pytest.approx(0.20)
    assert 25 * 100 * (1 + change) == pytest.approx(30 * 100)
    assert planner.break_even_change(50, 60, 20) == pytest.approx(-0.25)


@pytest.mark.parametrize("new,comparisons", [(45, 1), (55, 1), (45, 3)])
def test_clear_gain_is_found_as_often_as_promised(new, comparisons):
    """At the stated change in sales, the results tab should call the gain real 80% of the time."""
    n, base = 10000, 0.05
    change = planner.clear_gain_change(base, 50, new, 20, n, comparisons=comparisons)
    assert change > planner.break_even_change(50, new, 20)
    rng, runs = np.random.default_rng(2), 3000
    x0, x1 = rng.binomial(n, base, runs), rng.binomial(n, base * (1 + change), runs)
    low = [reader.gain_range(b, n, new - 20, a, n, 30, 1 - 0.05 / comparisons)[1] for a, b in zip(x0, x1)]
    assert (np.array(low) > 0).mean() == pytest.approx(0.80, abs=0.03)


def test_clear_gain_says_when_it_cannot_be_reached():
    assert np.isnan(planner.clear_gain_change(0.5, 50, 21, 20, 100000))
    assert np.isnan(planner.clear_gain_change(0.6, 50, 45, 20, 5))


def test_default_plan():
    plan = planner.plan_test(50, 20, [45], 0.05, 0.20, 5000)
    assert plan["needed"] == 8158 and plan["total"] == 16316
    assert plan["weeks"] == 4  # 16,316 customers at 5,000 a week is 3.3 weeks, rounded up
    assert plan["each"] == 10000
    assert plan["at_risk"] == pytest.approx(10000 * 0.05 * (30 - 25))


def test_plan_reacts_the_right_way():
    base = planner.plan_test(50, 20, [45], 0.05, 0.20, 5000)
    assert planner.plan_test(50, 20, [45, 55], 0.05, 0.20, 5000)["needed"] > base["needed"]
    assert planner.plan_test(50, 20, [45], 0.05, 0.10, 5000)["needed"] > 3.5 * base["needed"]
    assert planner.plan_test(50, 20, [45], 0.05, 0.20, 5000, in_test=0.5)["weeks"] == 7
    # A rise needs more customers than an equal fall, so a cut sets the size when both are tested.
    assert planner.customers_needed(0.05, 0.06) > planner.customers_needed(0.05, 0.04)
    assert planner.plan_test(50, 20, [55], 0.05, 0.20, 5000)["needed"] == planner.customers_needed(0.05, 0.04)


def test_higher_price_risks_all_of_its_sales():
    assert planner.profit_at_risk(0.05, 50, 55, 20, 1000) == pytest.approx(50 * 30)


@pytest.mark.parametrize("args", [(50, 20, [20], 0.05, 0.2, 5000), (50, 20, [50], 0.05, 0.2, 5000), (50, 20, [45], 0.9, 0.2, 5000)])
def test_impossible_plans_are_refused(args):
    with pytest.raises(ValueError):
        planner.plan_test(*args)
