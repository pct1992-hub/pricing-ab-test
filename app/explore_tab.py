"""Tab 3: explore the published loan test. Uses grouped results only."""

from __future__ import annotations

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import ui

DATA = Path(__file__).resolve().parents[1] / "data" / "processed"
REPO = "https://github.com/pct1992-hub/pricing-ab-test"
GROUPS = ["Low", "Medium", "High"]
NORMAL = {"Low": 7.75, "Medium": 9.75, "High": 11.75}
LOSS_NAMES = {0.5: "Half", 0.75: "0.75x", 1.0: "As Recorded", 1.25: "1.25x", 1.5: "1.5x", 1.75: "1.75x", 2.0: "Double"}
DEFAULTS = {"loan_group": "High", "loan_rate": 9.75, "loan_loss": 1.0}


@st.cache_data
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    demand = pd.read_csv(DATA / "demand_curve.csv").rename(columns={"estimate": "applied", "lower": "applied_lower", "upper": "applied_upper"})
    revenue = pd.read_csv(DATA / "revenue.csv")[["risk_group", "rate", "revenue", "losses", "loan_size"]]
    curve = pd.read_csv(DATA / "loss_scenarios.csv").merge(revenue, on=["risk_group", "rate"]).merge(demand, on=["risk_group", "rate"])
    return curve, pd.read_csv(DATA / "decision_rule.csv").set_index("risk_group")


def _fit_rate() -> None:
    """Each risk group was tested only up to its normal rate."""
    st.session_state["loan_rate"] = min(st.session_state["loan_rate"], NORMAL[st.session_state["loan_group"]])


def rand(v: float, digits: int = 1) -> str:
    return f"{v:,.{digits}f} rand"


def _chart(d: pd.DataFrame, rate: float, top: float, normal: float) -> None:
    c = ui.colors()
    x = alt.X("rate:Q", title="Monthly Interest Rate (%)", scale=alt.Scale(domain=[3, normal + 0.25], nice=False), axis=alt.Axis(grid=False, tickMinStep=1, format=".0f"))
    y = alt.Y("net_revenue:Q", title="Net Revenue per Offer (Rand)", axis=alt.Axis(tickCount=6))
    base = alt.Chart(d).encode(x=x)
    band = base.mark_area(color=c["blue"], opacity=0.12).encode(y=alt.Y("lower:Q", title="Net Revenue per Offer (Rand)"), y2="upper:Q")
    line = base.mark_line(color=c["blue"], strokeWidth=2).encode(y=y)
    marks = pd.DataFrame([(top, "Highest Estimate", 760), (normal, "Normal Price", 330), (rate, "Your Choice", 100)], columns=["rate", "kind", "size"]).merge(d, on="rate")
    kinds = ["Your Choice", "Highest Estimate", "Normal Price"]
    key = alt.Legend(orient="top", title=None, symbolStrokeWidth=2)
    points = alt.Chart(marks).mark_point(strokeWidth=2, opacity=1).encode(
        x=x, y=y, order=alt.Order("size:Q", sort="descending"),
        shape=alt.Shape("kind:N", scale=alt.Scale(domain=kinds, range=["circle", "circle", "diamond"]), legend=key),
        fill=alt.Fill("kind:N", scale=alt.Scale(domain=kinds, range=[c["orange"], c["surface"], c["ink"]]), legend=key),
        stroke=alt.Stroke("kind:N", scale=alt.Scale(domain=kinds, range=[c["surface"], c["ink"], c["surface"]]), legend=key),
        size=alt.Size("size:Q", scale=None, legend=None))
    near = alt.selection_point(nearest=True, on="pointerover", fields=["rate"], empty=False)
    tips = [alt.Tooltip("rate:Q", title="Monthly Rate (%)", format=".2f"), alt.Tooltip("net_revenue:Q", title="Net Revenue per Offer (Rand)", format=".1f"),
            alt.Tooltip("lower:Q", title="Range From", format=".1f"), alt.Tooltip("upper:Q", title="Range To", format=".1f"),
            alt.Tooltip("applied:Q", title="Share Who Applied", format=".1%")]
    hover = base.mark_rule(strokeWidth=14, opacity=0).encode(tooltip=tips).add_params(near)
    cross = base.mark_rule(color=c["muted"], strokeWidth=1).transform_filter(near)
    st.altair_chart(ui.style(band + cross + line + points + hover, 340),
                    alt=f"Net revenue per offer by monthly rate, with a 95% range. The highest estimate is at {top}% and the normal price is {normal}%.")


def _about() -> None:
    st.markdown("#### About This Test")
    st.markdown(
        "In 2003, a consumer lender in South Africa mailed loan offers to 53,810 past customers. The interest rate on each letter was drawn at random "
        "within the customer's risk group, so differences between rates show the effect of price. The rate is a **monthly** rate on a four-month loan. "
        "About 7 rand equaled 1 US dollar.\n\n"
        "- **Net revenue isn't profit.** It's interest minus the average amount past due over 7 to 12 months. It leaves out funding, mailing, and staff costs, "
        "and past-due amounts stand in for the lender's actual losses.\n"
        "- **The results cover past customers of one lender,** reached by mail, at prices far above most loans today. The method carries over to other businesses. The numbers don't.\n"
        "- **Rates above normal are left out.** Only 632 letters had one, too few to say what a price increase would do.\n"
        "- **This shows what the lender earned,** not what was good for borrowers. Lower rates did help more people get credit.")
    st.caption(
        "Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender. This is an independent analysis of their published data. "
        "Paper: [Credit Elasticities in Less-Developed Economies](https://doi.org/10.1257/aer.98.3.1040), American Economic Review, 2008. "
        "Data: [Harvard Dataverse](https://doi.org/10.7910/DVN/VCWHAH), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
        "The data was grouped and analyzed, and this app holds no customer records. "
        f"Full results and methods: [GitHub]({REPO}/blob/main/docs/results_by_price.md).")


def render() -> None:
    ui.start(DEFAULTS)
    curve, rule = load()
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        st.subheader("Choose a Price")
        st.caption("These are real results from a published experiment, not an example.")
        group = st.segmented_control("Risk Group", GROUPS, key="loan_group", required=True, on_change=_fit_rate,
                                     help="How risky the lender judged the customer to be, which set the normal rate: 7.75% for low, 9.75% for medium, and 11.75% for high.")
        normal = NORMAL[group]
        rate = st.slider("Monthly Interest Rate (%)", 3.25, normal, step=0.25, format="%.2f", key="loan_rate",
                         help="The price on the letter. The slider covers only rates this group was offered, up to its normal rate.")
        loss = st.select_slider("Size of Losses", list(LOSS_NAMES), key="loan_loss", format_func=LOSS_NAMES.get,
                                help="How much of the past-due amount to count as lost, from half to double what was recorded.")
        ui.reset_button(DEFAULTS, "loan_reset")
    d = curve[(curve["risk_group"] == group) & (curve["loss_multiple"] == loss)].reset_index(drop=True)
    base = curve[(curve["risk_group"] == group) & (curve["loss_multiple"] == 1.0)]
    here = d[d["rate"] == rate].iloc[0]
    top, top_base = d.loc[d["net_revenue"].idxmax()], base.loc[base["net_revenue"].idxmax()]
    with right:
        st.subheader(f"{group} Risk at {rate:.2f}% a Month")
        if rate == normal:
            st.markdown("**This is the group's normal price.** Pick a lower rate to compare.")
        else:
            up = here["gain"] > 0
            clear = here["gain_lower"] > 0 or here["gain_upper"] < 0
            st.markdown(f"**This price earned {rand(abs(here['gain']))} {'more' if up else 'less'} per offer than the normal price of {normal:.2f}%.** "
                        f"The 95% range runs from {here['gain_lower']:+,.1f} to {here['gain_upper']:+,.1f} rand, "
                        + ("so the difference is clear." if clear else "which includes zero, so the difference isn't clear."))
        tiles = st.container(horizontal=True)
        tiles.metric("Share Who Applied", ui.pct(here["applied"]), border=True, help=f"95% range: {ui.pct(here['applied_lower'])} to {ui.pct(here['applied_upper'])}.")
        tiles.metric("Interest per Offer", rand(here["revenue"]), border=True, help="Total interest due, averaged over every letter sent, including people who didn't borrow.")
        tiles = st.container(horizontal=True)  # a second row, so the four tiles sit two by two
        tiles.metric("Losses per Offer", rand(here["losses"] * loss), border=True, help="The average amount past due per letter sent, times the loss size you chose.")
        tiles.metric("Net Revenue per Offer", rand(here["net_revenue"]), border=True, help=f"Interest minus losses. 95% range: {here['lower']:,.1f} to {here['upper']:,.1f} rand.")

        st.markdown("#### Net Revenue per Offer by Price")
        _chart(d, rate, top["rate"], normal)
        st.caption("The line is the estimate, and the shading is its 95% range. Customers are compared only within the same risk group and mailing.")

        if top["rate"] == top_base["rate"]:
            moved = f"The highest estimate is at **{top['rate']:.2f}%**" + (", the same as with losses as recorded." if loss != 1.0 else ".")
        else:
            moved = f"With this loss size, the highest estimate moves from {top_base['rate']:.2f}% to **{top['rate']:.2f}%**."
        if top["rate"] != normal:
            moved += (f" Its gain over the normal price is {top['gain']:,.1f} rand per offer, but the 95% range runs from {top['gain_lower']:+,.1f} to "
                      f"{top['gain_upper']:+,.1f}, so it isn't a clear win.")
        else:
            moved += " That's the normal price, so no tested cut had a higher estimate."
        st.markdown(moved)
        st.info(f"**Recommendation for This Group: Keep the Normal Price for Now.** The verdict is \"{rule.loc[group, 'verdict'].lower()}.\" No lower price clearly beat the normal one, "
                "but the test was too small within this group to rule out a worthwhile gain. The rule was set before the results were calculated, and changing the loss size here doesn't change it.",
                icon=":material/gavel:")
        table = pd.DataFrame({"Risk Group": d["risk_group"], "Monthly Rate (%)": d["rate"], "Share Who Applied (%)": (d["applied"] * 100).round(2),
                              "Loan Size per Offer (Rand)": d["loan_size"].round(1), "Interest per Offer (Rand)": d["revenue"].round(2),
                              "Losses per Offer (Rand)": (d["losses"] * loss).round(2), "Net Revenue per Offer (Rand)": d["net_revenue"].round(2),
                              "Range From": d["lower"].round(2), "Range To": d["upper"].round(2), "Gain over Normal Price (Rand)": d["gain"].round(2),
                              "Gain Range From": d["gain_lower"].round(2), "Gain Range To": d["gain_upper"].round(2)})
        with st.expander("Every Price in This Group"):
            st.dataframe(table, hide_index=True)
        st.download_button("Download This Table (CSV)", table.assign(**{"Loss Size": LOSS_NAMES[loss]}).to_csv(index=False).encode("utf-8-sig"),
                           f"loan_test_{group.lower()}_risk.csv", "text/csv", icon=":material/download:", on_click="ignore", key="loan_download")
        _about()
