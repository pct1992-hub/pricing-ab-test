"""Price Test Planner. Run with: streamlit run app/streamlit_app.py"""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "src", ROOT / "app"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import explore_tab  # noqa: E402
import plan_tab  # noqa: E402
import read_tab  # noqa: E402

st.set_page_config(page_title="Price Test Planner", page_icon=":material/sell:", layout="wide",
                   menu_items={"About": "**Price Test Planner** by Peter Thompson. Loan experiment and data: Dean Karlan and Jonathan Zinman."})

st.title("Price Test Planner")
st.markdown("Plan a price test, read the results of one you've run, and explore a real test in which a lender offered 53,810 customers random prices.")
st.caption(f"By Peter Thompson. Loan experiment and data: Dean Karlan and Jonathan Zinman. [Code and Full Analysis]({explore_tab.REPO})")

plan, read, explore = st.tabs(["Plan a Test", "Read a Test", "Explore the Loan Test"])
with plan:
    plan_tab.render()
with read:
    read_tab.render()
with explore:
    explore_tab.render()
