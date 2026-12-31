"""Tab 2: read the results of a finished price test."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

import ui
from pricing_test import reader

EXAMPLE = [(50.0, 10_000, 500), (45.0, 10_000, 575), (55.0, 10_000, 450), (40.0, 10_000, 640), (60.0, 10_000, 390)]
DEFAULTS = {"read_cost": 20.0, "read_count": 2, "read_min_gain": 10.0, "read_confidence": 95, "read_equal": True,
            **{f"read_price_{i}": p for i, (p, _, _) in enumerate(EXAMPLE)},
            **{f"read_customers_{i}": n for i, (_, n, _) in enumerate(EXAMPLE)},
            **{f"read_buyers_{i}": x for i, (_, _, x) in enumerate(EXAMPLE)}}


def _inputs() -> dict:
    st.subheader("Your Results")
    st.caption("The numbers filled in are a made-up example. Replace them with your own.")
    count = st.segmented_control("Number of Prices Tested", [2, 3, 4, 5], key="read_count", required=True,
                                 help="How many prices customers were offered, counting the current one.")
    prices, customers, buyers = [], [], []
    for i in range(count):
        with st.container(border=True):
            st.markdown("**Current Price**" if i == 0 else f"**Tested Price {i}**")
            a, b, c = st.columns(3)
            prices.append(a.number_input("Price (\\$)", 0.01, 1e7, step=1.0, format="%.2f", key=f"read_price_{i}",
                                         help="The price this group was offered."))
            customers.append(b.number_input("Customers", 1, 1_000_000_000, step=100, key=f"read_customers_{i}",
                                            help="Everyone who was offered this price, including people who didn't buy."))
            buyers.append(c.number_input("Buyers", 0, 1_000_000_000, step=10, key=f"read_buyers_{i}",
                                         help="How many of those customers bought."))
    a, b = st.columns(2)
    cost = a.number_input("Unit Cost (\\$)", 0.0, 1e7, step=1.0, format="%.2f", key="read_cost",
                          help="What one more sale costs you, such as the product, shipping, and payment fees.")
    min_gain = b.number_input("Smallest Gain to Act On (%)", 0.5, 100.0, step=1.0, format="%.1f", key="read_min_gain",
                              help="How much more profit per customer a new price must earn before a change is worth the trouble.")
    confidence = a.selectbox("Confidence (%)", [90, 95, 99], key="read_confidence",
                             help="How sure to be before calling a difference real.")
    equal = st.checkbox("The groups were meant to be the same size", key="read_equal",
                        help="Leave this on if customers were split equally, so the app can check whether the split went wrong.")
    ui.reset_button(DEFAULTS, "read_reset")
    return {"prices": prices, "customers": customers, "buyers": buyers, "cost": cost, "min_gain": min_gain / 100,
            "confidence": confidence / 100, "equal": equal}


def _problem(x: dict) -> str | None:
    if min(x["prices"]) <= x["cost"]:
        return "Every price must be above the unit cost. A sale at or below cost can't earn a profit."
    if len(set(x["prices"])) < len(x["prices"]):
        return "Two of the prices are the same. Make each one different, or add their customers and buyers together."
    if any(b > n for b, n in zip(x["buyers"], x["customers"])):
        return "One group has more buyers than customers. Check the numbers."
    if x["buyers"][0] == 0:
        return "The current price needs at least one buyer, so there's a profit to compare with."
    return None


def _verdict(x: dict, r: dict) -> None:
    t, pick, sure = r["table"], r["table"].iloc[r["pick"]], f"{x['confidence']:.0%}"
    span = f"{ui.signed_money(pick['gain_lower'])} to {ui.signed_money(pick['gain_upper'])}" if r["pick"] else ""
    least = f"{x['min_gain'] * 100:g}%"
    if r["verdict"] == "Change the Price":
        st.success(f"**Change the Price to {ui.money(pick['price'])}.** It earned {ui.money(pick['gain'])} more per customer than the current "
                   f"price ({sure} range: {span}). That passes your {least} bar, and the whole range is above zero.", icon=":material/check_circle:")
    elif r["verdict"] == "Keep the Price":
        st.info(f"**Keep the Current Price of {ui.money(t['price'].iloc[0])}.** The results rule out a gain of {least} or more at every "
                "other price you tested.", icon=":material/check_circle:")
    else:
        st.warning(f"**Keep Testing.** The results don't settle it. At {ui.money(pick['price'])}, the change in profit per customer could be anywhere "
                   f"from {ui.signed_money(pick['gain_lower'])} to {ui.signed_money(pick['gain_upper'])} ({sure} range). Until you know more, stay with the current price.",
                   icon=":material/hourglass_top:")


def _warnings(x: dict, r: dict) -> None:
    if x["equal"] and r["uneven_p"] < reader.UNEVEN_P:
        st.error("**The groups are too uneven.** An equal split would almost never come out like this by chance, so some customers may have been "
                 "missed or put in the wrong group. Find out why before you trust these results.", icon=":material/error:")
    elif not x["equal"] and r["size_ratio"] < 0.2:
        st.warning("**One group is less than a fifth the size of another.** The smallest group limits how much the test can tell you.",
                   icon=":material/warning:")
    if r["few_buyers"]:
        st.warning(f"**The test is too small.** At least one group has fewer than {reader.FEWEST_BUYERS} buyers, so a few sales either way could change the answer.",
                   icon=":material/warning:")
    elif r["detectable"] > r["bar"] and r["verdict"] != "Keep the Price":
        shows = f"It would reliably show only gains of about {r['detectable'] / r['table']['profit'].iloc[0]:.0%} or more in profit per customer."
        if r["verdict"] == "Keep Testing":
            after = (f"Finding a gain of {x['min_gain'] * 100:g}% would take a new test with about {r['needed']:,} customers for each price, "
                     "read once at the end.")
        else:
            after = "When a small test finds a clear winner, the gain is usually smaller than it looks."
        st.warning(f"**The test is small for the question.** {shows} {after}", icon=":material/warning:")


def _chart(t: pd.DataFrame, sure: str) -> None:
    c = ui.colors()
    d = t.assign(name=[f"${p:,.2f}" + (" (Current)" if i == 0 else "") for i, p in enumerate(t["price"])],
                 chance=t["chance_best"] * 100).sort_values("price")
    order = d["name"].tolist()
    y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13, labelColor=c["ink"], ticks=False, domain=False, grid=False, labelPadding=10))
    tips = [alt.Tooltip("name:N", title="Price"), alt.Tooltip("profit:Q", title="Profit per Customer", format="$,.2f"),
            alt.Tooltip("lower:Q", title="Range From", format="$,.2f"), alt.Tooltip("upper:Q", title="Range To", format="$,.2f"),
            alt.Tooltip("chance:Q", title="Chance It's Best (%)", format=".0f")]
    base = alt.Chart(d).encode(y=y, tooltip=tips)
    x = alt.X("lower:Q", title="Profit per Customer ($)", scale=alt.Scale(zero=False, padding=20), axis=alt.Axis(format="$,.2f", tickCount=5))
    rule = base.mark_rule(color=c["blue"], strokeWidth=3, opacity=0.45, strokeCap="round").encode(x=x, x2="upper:Q")
    dot = base.mark_point(filled=True, size=130, color=c["blue"], stroke=c["surface"], strokeWidth=2, opacity=1).encode(x="profit:Q")
    text = base.mark_text(dy=-16, color=c["ink"], fontWeight="bold", fontSize=12).encode(x="profit:Q", text=alt.Text("profit:Q", format="$,.2f"))
    st.markdown("#### Profit per Customer at Each Price")
    st.altair_chart(ui.style(rule + dot + text, 62 * len(d) + 50),
                    alt="Dots with ranges. " + "; ".join(f"{r.name}: ${r.profit:,.2f}, range ${r.lower:,.2f} to ${r.upper:,.2f}" for r in d[["name", "profit", "lower", "upper"]].itertuples(index=False)))
    st.caption(f"Dots are the results. Lines are {sure} ranges for each price on its own. To compare two prices, use the gain column in the table, not the overlap of the lines.")


def render() -> None:
    ui.start(DEFAULTS)
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        x = _inputs()
    with right:
        st.subheader("What the Results Say")
        problem = _problem(x)
        if problem:
            st.error(problem)
            return
        r = reader.read_test(**{k: v for k, v in x.items() if k != "equal"})
        t, sure = r["table"], f"{x['confidence']:.0%}"
        _verdict(x, r)
        _warnings(x, r)
        best = t.loc[t["chance_best"].idxmax()]
        tiles = st.container(horizontal=True)
        tiles.metric("Profit per Customer Now", ui.money(t["profit"].iloc[0]), border=True)
        tiles.metric("Highest in This Test", ui.money(t["profit"].max()), border=True, help=f"Earned at {ui.money(t.loc[t['profit'].idxmax(), 'price'])}.")
        tiles.metric(f"Chance {ui.money(best['price'])} Is Best", f"{min(best['chance_best'], 0.999):.0%}" if best["chance_best"] < 0.995 else "Over 99%", border=True)
        _chart(t, sure)
        chance = [("Under 1%" if v < 0.005 else "Over 99%" if v > 0.995 else f"{v:.0%}") for v in t["chance_best"]]
        shown = pd.DataFrame({
            "Price": [ui.money(p) + (" (Current)" if i == 0 else "") for i, p in enumerate(t["price"])],
            "Share Who Bought": [ui.pct(v, 2) for v in t["share"]],
            f"Profit per Customer ({sure} Range)": [f"{ui.money(p)} ({ui.money(lo)} to {ui.money(hi)})" for p, lo, hi in zip(t["profit"], t["lower"], t["upper"])],
            f"Gain over Current Price ({sure} Range)": ["" if i == 0 else f"{ui.signed_money(g)} ({ui.signed_money(lo)} to {ui.signed_money(hi)})"
                                                       for i, (g, lo, hi) in enumerate(zip(t["gain"], t["gain_lower"], t["gain_upper"]))],
            "Chance It's Best": chance})
        st.table(shown, hide_index=True)
        st.info(ui.STOP_EARLY + " Read the results once, when the test reaches its planned size.", icon=":material/timer:")
        out = t.rename(columns={"price": "Price", "customers": "Customers", "buyers": "Buyers", "share": "Share Who Bought", "profit": "Profit per Customer",
                                "lower": "Profit Range From", "upper": "Profit Range To", "chance_best": "Chance It's Best", "gain": "Gain over Current Price",
                                "gain_lower": "Gain Range From", "gain_upper": "Gain Range To"}).round(4)
        out = out.assign(**{"Unit Cost": x["cost"], "Smallest Gain Worth Acting On (%)": round(x["min_gain"] * 100, 2), "Confidence (%)": round(x["confidence"] * 100), "Verdict": r["verdict"]})
        st.download_button("Download Results (CSV)", out.to_csv(index=False).encode("utf-8-sig"), "price_test_results.csv", "text/csv",
                           icon=":material/download:", on_click="ignore", key="read_download")
        with st.expander("How the Verdict Is Decided"):
            st.markdown(
                "| Verdict | When |\n| --- | --- |\n"
                f"| Change the Price | A tested price earned at least {x['min_gain'] * 100:g}% more per customer, and the whole range for that gain is above zero. |\n"
                "| Keep the Price | The ranges rule out a gain that large at every tested price. |\n"
                "| Keep Testing | Anything else. |\n\n"
                "- **Profit per customer** is the share who bought times the profit per sale. It counts people who didn't buy, because losing buyers is part of what a price does.\n"
                "- **Ranges** use the Wilson method for each price and the matching Newcombe method for gains. With several prices, the gain ranges are widened to allow for the extra comparisons.\n"
                "- **Chance it's best** weighs every buying rate the results leave possible, starting with no opinion. It can look high even when the gain is too small to matter, so the verdict doesn't use it.\n"
                "- Each buyer counts as one sale, and customers must have been assigned to prices at random. If they weren't, a difference may come from the customers and not the price.")
