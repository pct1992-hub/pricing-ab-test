"""Open the app without a browser and use it. Needs: pip install -r requirements.txt -r app/requirements.txt"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

testing = pytest.importorskip("streamlit.testing.v1")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


@pytest.fixture
def app():
    at = testing.AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    return at


def tiles(at) -> dict:
    return {m.label: m.value for m in at.metric}


def set_group(at, key, value):
    at.segmented_control(key=key).set_value(value)
    return at.run()


def text(at) -> str:
    return " ".join(e.value for kind in (at.markdown, at.success, at.info, at.warning, at.error) for e in kind)


def test_opens_with_the_example(app):
    assert [t.label for t in app.tabs] == ["Plan a Test", "Read a Test", "Explore the Loan Test"]
    assert tiles(app)["Customers for Each Price"] == "8,158"
    assert "Keep the Current Price" in text(app)


def test_every_number_of_prices_works(app):
    for k in (2, 3, 4, 5):
        app.segmented_control(key="read_count").set_value(k)
        set_group(app, "plan_count", k)
        assert not app.exception and not app.error


def test_untouched_prices_follow_the_current_price_and_edited_ones_stay(app):
    set_group(app, "plan_count", 3)
    app.number_input(key="plan_price_1").set_value(70.0).run()
    app.number_input(key="plan_current").set_value(100.0).run()
    assert app.number_input(key="plan_price_0").value == 90.0
    assert app.number_input(key="plan_price_1").value == 70.0


def test_reset_restores_the_example(app):
    app.number_input(key="plan_current").set_value(80.0)
    app.number_input(key="plan_share").set_value(12.0).run()
    app.button(key="plan_reset").click().run()
    assert app.number_input(key="plan_current").value == 50.0
    assert app.number_input(key="plan_price_0").value == 45.0
    assert tiles(app)["Customers for Each Price"] == "8,158"


def test_impossible_inputs_get_a_message_not_a_crash(app):
    app.number_input(key="plan_cost").set_value(48.0)
    app.number_input(key="read_buyers_1").set_value(20000).run()
    assert not app.exception and len(app.error) == 2
    app.number_input(key="plan_cost").set_value(20.0)
    app.number_input(key="plan_price_0").set_value(50.0)
    app.number_input(key="read_buyers_1").set_value(575)
    app.number_input(key="read_buyers_0").set_value(0).run()
    assert not app.exception and len(app.error) == 2


def test_warnings_for_uneven_and_small_tests(app):
    app.number_input(key="read_customers_1").set_value(8000).run()
    assert "too uneven" in text(app)
    app.number_input(key="read_customers_0").set_value(100)
    app.number_input(key="read_customers_1").set_value(100)
    app.number_input(key="read_buyers_0").set_value(5)
    app.number_input(key="read_buyers_1").set_value(6).run()
    assert "too small" in text(app) and "Keep Testing" in text(app)


def test_stopping_early_is_warned_against_on_both_tabs(app):
    assert sum("Don't stop a test early" in i.value for i in app.info) == 2


def test_loan_tab_shows_the_saved_results(app):
    curve = pd.read_csv(DATA / "revenue.csv").set_index(["risk_group", "rate"])
    for group, rate in (("Low", 3.25), ("Medium", 7.75), ("High", 11.75)):
        set_group(app, "loan_group", group)
        app.slider(key="loan_rate").set_value(rate).run()
        assert not app.exception
        assert tiles(app)["Net Revenue per Offer"] == f"{curve.loc[(group, rate), 'net_revenue']:,.1f} rand"
        assert "Keep the Normal Price for Now" in text(app)


def test_rate_stays_inside_the_tested_range_when_the_group_changes(app):
    app.slider(key="loan_rate").set_value(11.5).run()
    set_group(app, "loan_group", "Low")
    assert not app.exception and app.slider(key="loan_rate").value == 7.75


def test_best_price_moves_with_the_loss_size(app):
    app.select_slider(key="loan_loss").set_value(2.0).run()
    assert "moves from 11.75% to **9.75%**" in text(app)


def test_loss_table_agrees_with_the_main_results():
    losses = pd.read_csv(DATA / "loss_scenarios.csv")
    main = pd.read_csv(DATA / "revenue.csv")
    base = losses[losses["loss_multiple"] == 1].merge(main, on=["risk_group", "rate"], suffixes=("", "_main"))
    assert len(base) == len(main)
    for c in ("net_revenue", "lower", "upper"):
        assert np.allclose(base[c], base[f"{c}_main"])
    both = losses.merge(main, on=["risk_group", "rate"], suffixes=("", "_main"))
    assert np.allclose(both["net_revenue"], both["revenue"] - both["loss_multiple"] * both["losses"])


def test_app_files_hold_grouped_data_only():
    for f in DATA.glob("*.csv"):
        d = pd.read_csv(f)
        assert len(d) < 1000 and not {"branchuse", "customer_id", "offer4"} & set(d.columns), f.name
