"""Tab 1: plan a price test."""

from __future__ import annotations

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import ui
from pricing_test import planner

RATIOS = [0.90, 1.10, 0.80, 1.20]  # starting points for the prices to test, compared with the current price
DEFAULTS = {"plan_current": 50.0, "plan_cost": 20.0, "plan_count": 2, "plan_share": 5.0, "plan_change": 20.0,
            "plan_weekly": 5000, "plan_in_test": 100, "plan_confidence": 95, "plan_power": 80,
            **{f"plan_price_{i}": round(50 * r, 2) for i, r in enumerate(RATIOS)},
            **{f"plan_edited_{i}": False for i in range(len(RATIOS))}}


def _follow_current() -> None:
    """Keep untouched test prices at their starting distance from the current price."""
    for i, r in enumerate(RATIOS):
        if not st.session_state[f"plan_edited_{i}"]:
            st.session_state[f"plan_price_{i}"] = round(st.session_state["plan_current"] * r, 2)


def _mark_edited(i: int) -> None:
    st.session_state[f"plan_edited_{i}"] = True


def _inputs() -> dict:
    st.subheader("Your Inputs")
    st.caption("The numbers filled in are an example. Replace them with your own.")
    a, b = st.columns(2)
    current = a.number_input("Current Price (\\$)", 0.01, 1e7, step=1.0, format="%.2f", key="plan_current",
                             on_change=_follow_current, help="What a customer pays for one sale today, in any currency.")
    cost = b.number_input("Unit Cost (\\$)", 0.0, 1e7, step=1.0, format="%.2f", key="plan_cost",
                          help="What one more sale costs you, such as the product, shipping, and payment fees.")
    count = st.segmented_control("Number of Prices", [2, 3, 4, 5], key="plan_count", required=True,
                                 help="How many prices to compare, counting the current one.")
    prices = []
    cols = st.columns(2)
    for i in range(count - 1):
        prices.append(cols[i % 2].number_input(
            f"Price to Test {i + 1} (\\$)", 0.01, 1e7, step=1.0, format="%.2f", key=f"plan_price_{i}", on_change=_mark_edited,
            args=(i,), help="A new price that some customers will be offered instead of the current one."))
    a, b = st.columns(2)
    share = a.number_input("Customers Who Buy Now (%)", 0.01, 99.0, step=0.5, format="%.2f", key="plan_share",
                           help="Out of every 100 customers who see the current price, how many buy.")
    change = b.number_input("Smallest Change to Find (%)", 1.0, 95.0, step=1.0, format="%.1f", key="plan_change",
                            help="The smallest rise or fall in the number of buyers you'd want the test to pick up, so 20% means going from 5 buyers in 100 to 6.")
    a, b = st.columns(2)
    weekly = a.number_input("Customers Available per Week", 10, 100_000_000, step=500, key="plan_weekly",
                            help="How many customers could be shown a price in a normal week, whether or not they buy.")
    in_test = b.number_input("Share in the Test (%)", 1, 100, step=5, key="plan_in_test",
                             help="The part of those customers who take part, split equally across the prices, while the rest keep the current price.")
    a, b = st.columns(2)
    confidence = a.selectbox("Confidence (%)", [90, 95, 99], key="plan_confidence",
                             help="How sure to be before calling a difference real, so 95% means a false alarm 1 time in 20 when nothing changed.")
    power = b.selectbox("Power (%)", [70, 80, 90, 95], key="plan_power",
                        help="How often the test would pick up the smallest change worth finding, if it's really there.")
    ui.reset_button(DEFAULTS, "plan_reset")
    return {"current": current, "cost": cost, "prices": prices, "share": share / 100, "change": change / 100, "weekly": weekly,
            "in_test": in_test / 100, "confidence": confidence / 100, "power": power / 100}


def _download(x: dict, plan: dict) -> bytes:
    rows = [("Input", "Current Price", x["current"]), ("Input", "Unit Cost", x["cost"]),
            *[("Input", f"Price to Test {i + 1}", p) for i, p in enumerate(x["prices"])],
            ("Input", "Customers Who Buy Now (%)", x["share"] * 100),
            ("Input", "Smallest Change to Find (%)", x["change"] * 100),
            ("Input", "Customers Available per Week", x["weekly"]), ("Input", "Share in the Test (%)", x["in_test"] * 100),
            ("Input", "Confidence (%)", x["confidence"] * 100), ("Input", "Power (%)", x["power"] * 100),
            ("Result", "Customers Needed for Each Price", plan["needed"]), ("Result", "Customers Needed in Total", plan["total"]),
            ("Result", "Full Weeks", plan["weeks"]), ("Result", "Customers for Each Price in Those Weeks", plan["each"]),
            ("Result", "Most Profit at Risk", plan["at_risk"])]
    for r in plan["table"].iloc[1:].itertuples():
        rows += [(f"Result at {r.price:.2f}", "Profit per Sale", r.profit_per_sale),
                 (f"Result at {r.price:.2f}", "Change in Sales to Break Even (%)", r.break_even * 100),
                 (f"Result at {r.price:.2f}", "Change in Sales to Show a Clear Gain (%)", r.clear_gain * 100),
                 (f"Result at {r.price:.2f}", "Most Profit at Risk", r.at_risk)]
    d = pd.DataFrame(rows, columns=["Section", "Item", "Value"])
    d["Value"] = d["Value"].astype(float).round(4)
    return d.to_csv(index=False).encode("utf-8-sig")


def _chart(x: dict, plan: dict) -> None:
    c = ui.colors()
    low, high = max(0.01, x["change"] / 2.5), min(0.95, x["change"] * 2.5)
    d = planner.weeks_by_change(x["share"], np.unique(np.append(np.geomspace(low, high, 50), x["change"])), x["weekly"], x["in_test"],
                                any(p < x["current"] for p in x["prices"]), any(p > x["current"] for p in x["prices"]),
                                len(x["prices"]), x["confidence"], x["power"])
    d["change"] *= 100
    here = d[np.isclose(d["change"], x["change"] * 100)]
    base = alt.Chart(d).encode(
        x=alt.X("change:Q", title="Smallest Change to Find (%)", scale=alt.Scale(nice=False), axis=alt.Axis(grid=False, tickCount=8)),
        y=alt.Y("weeks:Q", title="Weeks Needed", scale=alt.Scale(zero=True), axis=alt.Axis(tickCount=5)))
    tips = [alt.Tooltip("change:Q", title="Change in Sales (%)", format=".1f"), alt.Tooltip("weeks:Q", title="Weeks", format=",.1f"),
            alt.Tooltip("customers:Q", title="Customers per Price", format=",")]
    line = base.mark_line(color=c["blue"], strokeWidth=2)
    dot = base.mark_point(filled=True, size=90, color=c["blue"], stroke=c["surface"], strokeWidth=2, opacity=1)
    near = alt.selection_point(nearest=True, on="pointerover", fields=["change"], empty=False)
    hover = base.mark_point(size=400, opacity=0).encode(tooltip=tips).add_params(near)
    text = base.mark_text(align="left", dx=10, dy=-10, color=c["ink"], fontWeight="bold").encode(text=alt.value("Your Plan"))
    st.markdown("#### What Precision Costs in Time")
    st.altair_chart(ui.style(line + dot.transform_filter(near) + dot.properties(data=here) + text.properties(data=here) + hover, 260),
                    alt=f"Line chart. Weeks needed fall as the smallest change worth finding grows. Your plan needs {here['weeks'].iloc[0]:.1f} weeks.")
    st.caption("Finding a change half as large takes about four times as many customers.")


def render() -> None:
    ui.start(DEFAULTS)
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        x = _inputs()
    with right:
        st.subheader("Your Plan")
        if min([x["current"], *x["prices"]]) <= x["cost"]:
            st.error("Every price must be above the unit cost. A sale at or below cost can't earn a profit, so no number of extra sales would pay for it.")
            return
        if len({x["current"], *x["prices"]}) <= len(x["prices"]):
            st.error("Two of the prices are the same. Make each one different.")
            return
        if x["share"] * (1 + x["change"]) >= 1:
            st.error("That change would mean more buyers than customers. Lower the share who buy now or the smallest change worth finding.")
            return
        plan = planner.plan_test(**x)
        t = plan["table"].iloc[1:]
        week = "week" if plan["weeks"] == 1 else "weeks"
        st.markdown(f"**Offer each price to at least {plan['needed']:,} customers, and run the test for {plan['weeks']:,} full {week}.**")
        tiles = st.container(horizontal=True)
        tiles.metric("Customers for Each Price", f"{plan['needed']:,}", border=True)
        tiles.metric("Customers in Total", f"{plan['total']:,}", border=True)
        tiles = st.container(horizontal=True)  # a second row, so the four tiles sit two by two
        tiles.metric("Full Weeks", f"{plan['weeks']:,}", border=True)
        tiles.metric("Most Profit at Risk", ui.money(plan["at_risk"], 0), border=True,
                 help="The most the test could cost you over the full weeks, compared with charging everyone the current price. "
                      "It assumes sales don't rise at all at a lower price, and stop completely at a higher one.")

        st.markdown("#### What Each Price Has to Do")
        shown = pd.DataFrame({
            "Price": [f"{ui.money(r.price)} ({ui.signed_pct(r.price_change, 0)})" for r in t.itertuples()],
            "Profit per Sale": [ui.money(v) for v in t["profit_per_sale"]],
            "Change in Sales to Break Even": [ui.signed_pct(v) for v in t["break_even"]],
            "Change in Sales to Show a Clear Gain": ["Not reachable" if np.isnan(v) else ui.signed_pct(v) for v in t["clear_gain"]],
            "Most Profit at Risk": [ui.money(v, 0) for v in t["at_risk"]]})
        st.table(shown, hide_index=True)
        first = t.iloc[0]
        limit = "rise" if first["break_even"] > 0 else "fall no more than"
        text = f"At {ui.money(first['price'])}, sales must {limit} {ui.plain_pct(first['break_even'])} just to earn the same profit as today."
        if not np.isnan(first["clear_gain"]):
            limit = "rise about" if first["clear_gain"] > 0 else "fall no more than about"
            text += (f" For this test to reliably show that it earns more, sales would have to {limit} {ui.plain_pct(first['clear_gain'])}. "
                     "A larger test brings those two numbers closer together.")
        st.markdown(text)

        missed = t[t["break_even"].abs() < x["change"] - 1e-9]
        if len(missed):
            names = " and ".join(ui.money(p) for p in missed["price"])
            st.warning(f"The smallest change you want to find is larger than the break-even change at {names}. Sales could cross the "
                       "break-even point without this test noticing. A smaller change worth finding would fix that, but takes more customers.",
                       icon=":material/warning:")
        if plan["weeks"] > 12:
            st.warning(f"{plan['weeks']:,} weeks is a long test. Seasons, competitors, and your own prices may change before it ends. "
                       "Test fewer prices, include more customers, or look for a larger change.", icon=":material/warning:")
        elif plan["weeks"] == 1:
            st.info("One week is enough customers, but two full weeks would show whether the first week was typical.", icon=":material/info:")
        st.info(ui.STOP_EARLY, icon=":material/timer:")
        _chart(x, plan)
        st.download_button("Download Plan (CSV)", _download(x, plan), "price_test_plan.csv", "text/csv", icon=":material/download:",
                           on_click="ignore", key="plan_download")
        with st.expander("How These Numbers Are Calculated"):
            st.markdown(
                "- **Customers needed** uses the standard formula for comparing two shares, with equal groups and a two-sided test. "
                "It matches the Python package statsmodels.\n"
                "- **More than two prices:** each new price is compared with the current one, and the chance of a false alarm is split across those "
                "comparisons. That's why each extra price needs more customers.\n"
                "- **Full weeks** are rounded up, so every day of the week counts equally.\n"
                "- **Break-even change** is the profit per sale today divided by the profit per sale at the new price, minus one.\n"
                "- **Clear gain** is the change in sales at which the test would show higher profit per customer, at your confidence and power.\n"
                "- Each buyer counts as one sale. If customers buy several units, or a lower price also changes what else they buy, the plan won't show it.")
