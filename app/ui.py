"""Shared pieces: number formats, colors, reset buttons, and chart styling."""

from __future__ import annotations

import altair as alt
import streamlit as st

LIGHT = {"blue": "#257de0", "orange": "#f47230", "ink": "#191919", "muted": "#666666", "grid": "#e7e7e7", "surface": "#ffffff"}
DARK = {"blue": "#338ced", "orange": "#e76624", "ink": "#efefef", "muted": "#9c9c9c", "grid": "#303030", "surface": "#191919"}

STOP_EARLY = ("**Don't stop a test early because the results look good.** Early results swing widely by chance, so stopping "
              "at a good moment often picks a price that isn't really better.")


def colors() -> dict:
    return DARK if st.context.theme.type == "dark" else LIGHT


def money(v: float, digits: int = 2) -> str:
    """Dollar amount. The backslash stops Streamlit from reading $ as math."""
    return f"{'-' if round(v, digits) < 0 else ''}\\${abs(v):,.{digits}f}"


def signed_money(v: float, digits: int = 2) -> str:
    return money(v, digits) if round(v, digits) < 0 else "+" + money(v, digits)


def pct(v: float, digits: int = 1) -> str:
    return f"{v * 100:.{digits}f}%"


def signed_pct(v: float, digits: int = 1) -> str:
    return "0%" if round(v * 100, digits) == 0 else f"{v * 100:+.{digits}f}%"


def plain_pct(v: float) -> str:
    """A percentage without a trailing zero: 20% or 40.5%."""
    return f"{abs(v) * 100:.1f}".removesuffix(".0") + "%"


def start(defaults: dict) -> None:
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def reset(defaults: dict) -> None:
    st.session_state.update(defaults)


def reset_button(defaults: dict, key: str) -> None:
    st.button("Reset Inputs", key=key, icon=":material/restart_alt:", on_click=reset, args=(defaults,))


def style(chart: alt.LayerChart, height: int = 320) -> alt.LayerChart:
    c = colors()
    return (chart.properties(height=height)
            .configure_view(strokeWidth=0)
            .configure_axis(gridColor=c["grid"], domainColor=c["grid"], tickColor=c["grid"], labelColor=c["muted"],
                            titleColor=c["muted"], labelFontSize=12, titleFontSize=12, titleFontWeight="normal")
            .configure_legend(labelColor=c["ink"], labelFontSize=12, symbolSize=120))
