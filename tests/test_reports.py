"""Checks on the README and the written reports: numbers, links, title case, authorship, and no customer data."""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pricing_test import report  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SOURCES = {"README": ROOT / "README.md", "report": REPORTS / "price_test_report.qmd", "one page": REPORTS / "recommendation.qmd"}
TEXT = {k: p.read_text(encoding="utf-8") for k, p in SOURCES.items()}
PDFS = [REPORTS / "price_test_report.pdf", REPORTS / "one_page_recommendation.pdf"]
HTML = REPORTS / "price_test_report.html"
SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "of", "on", "or", "per", "the", "to", "vs.", "with", "about", "above", "against", "after", "over", "within"}
SUMMARY = json.loads((report.DATA / "summary.json").read_text())


def pdf(path):
    return pytest.importorskip("pypdf").PdfReader(path)


def tables() -> str:
    makers = (report.groups_table, report.one_point_cut_table, report.decision_table, report.groups_compared_table,
              report.published_table, report.above_normal_table, report.checks_table)
    return "\n".join(m("**Caption**", "tbl-x") for m in makers) + report.short_decision_table()


def title_case(title: str) -> bool:
    words = re.findall(r"[A-Za-z][A-Za-z'’.-]*", re.sub(r"`[^`]*`|\]\([^)]*\)", " ", title))
    return all(w[0].isupper() or (0 < i < len(words) - 1 and w.lower() in SMALL) for i, w in enumerate(words))


@pytest.mark.parametrize("name", SOURCES)
def test_live_app_link_wake_note_and_credit(name):
    text = TEXT[name]
    assert report.APP in text and "asleep" in text
    assert "Karlan" in text and "Zinman" in text and "Peter Thompson" in text


@pytest.mark.parametrize("name", SOURCES)
def test_style(name):
    text = TEXT[name]
    assert "\u2014" not in text and "\u2013" not in text
    assert not re.search(r"claude|anthropic|generated with|optimal price", text, re.I)
    assert not re.search(r"[A-Z]:\\|/root/|/home/", text)


def test_titles_use_title_case():
    titles = []
    for text in TEXT.values():
        body = re.sub(r"```.*?```", "", text, flags=re.S)
        titles += re.findall(r"^#{1,4} (.+)$", body, re.M) + re.findall(r'^(?:title|subtitle): "(.+)"$', text, re.M)
        titles += re.findall(r'fig-cap: "\*\*(.+?)\.?\*\*', text) + re.findall(r'_table\("\*\*(.+?)\*\*', text)
        lines = body.splitlines()
        titles += [c.strip() for a, b in zip(lines, lines[1:]) if re.match(r"^\|[ :|-]+\|$", b) for c in a.strip("|").split("|")]
    lines = tables().splitlines()
    titles += [c.strip() for a, b in zip(lines, lines[1:]) if re.match(r"^\|[:|-]+\|$", b) for c in a.strip("|").split("|")]
    assert len(titles) > 50
    assert [t for t in titles if not title_case(t)] == []


def test_verdicts_behind_the_wording():
    """The text says no change in any group. If a verdict ever moves, the text must be rewritten."""
    r = report.numbers().rule
    assert set(r["verdict"]) == {"Can't tell"} and (r["lower"] < 0).all() and (r["upper"] > 0).all()
    assert r.loc["Low", "top_price"] == 7.75 and r.loc["High", "top_price"] == 11.75
    assert r.loc["Medium", "best_lower_price"] == 7.75 and r.loc["Medium", "gain"] > r.loc["Medium", "bar"]
    g = report.read("gain_over_normal_price")
    clear = g[g["upper"] < 0].groupby("risk_group")["rate"].max().to_dict()
    assert clear == {"High": 5.25, "Medium": 3.75}


def test_numbers_typed_into_the_text():
    s, t = SUMMARY, TEXT["report"]
    checks = pd.read_csv(report.DATA / "load_checks.csv").set_index("item")["data"]
    for item in ("Offers in the main sample", "Offers at or below the normal rate", "Offers used for loan size and revenue", "Offers above the normal rate"):
        assert f"{checks[item]:,.0f}" in t, item
    offers = checks["Offers in the main sample"]
    assert f"{checks['Applied before the deadline'] / offers:.1%}" == "8.4%" and f"{checks['Received a loan'] / offers:.1%}" == "7.2%"
    assert f"{1 - checks['Applied before the deadline'] / offers:.1%} didn't apply" in t
    bend = s["bend"]
    assert f"fell {-bend['above'] * 100:.1f} points for each 1 point above" in t
    assert f"down {-bend['above_range'][0] * 100:.1f} to up {bend['above_range'][1] * 100:.1f}" in t
    assert f"by chance {bend['p']:.0%} of the time" in t and f"only {bend['applicants_above']} of those 632" in t
    again = report.read("above_normal_recheck").set_index("version").loc["Same estimate, customer-level range"]
    assert f"{-again['effect'] * 100:.2f} points for each 1 point increase" in t
    assert f"from about {abs(again['upper']) * 100:.0f} to {-again['lower'] * 100:.1f} points" in t
    assert f"a change of {s['detectable_per_point']['all']:.1f} rand" in t and f"the result was {s['net_base']['effect']:.1f}" in t
    forest = json.loads((report.DATA / "forest.json").read_text())
    assert f"{forest['held_out_offers']:,} customers" in t and not forest["useful"]
    assert 2.7 < s["applied_mixed"]["effect"] / s["applied"]["effect"] < 3
    assert f"{report.risk_facts().loc['Medium', 'offers']} medium-risk customers" in t


def test_rough_trade_off():
    """A 1 point cut from the average rate: interest given up, and the lending needed to replace it."""
    rate = pd.read_csv(report.DATA / "load_checks.csv").set_index("item")["data"]["Average rate offered (% a month)"]
    assert 1 / rate == pytest.approx(1 / 8, abs=0.001) and f"{rate / (rate - 1) - 1:.0%}" == "14%"
    assert 0.03 < -SUMMARY["applied"]["effect"] / (4540 / 53810) < 0.04
    for name in ("report", "one page"):
        assert "about an eighth of the interest" in TEXT[name] and "grow by about 14%" in TEXT[name] and "less than 4%" in TEXT[name]


def test_readme_table_matches_the_results():
    made = report.one_point_cut_table("", "")
    rows = [r for r in TEXT["README"].splitlines() if re.match(r"^\| \**(Share who applied|Interest per|Past due per|Net revenue per)", r)]
    assert len(rows) == 4 and all(r in made for r in rows)
    n = report.numbers()
    assert f"lost {n.lost} rand" in TEXT["README"] and n.lost_range in TEXT["README"] and f"about {n.lost_share} of the average" in TEXT["README"]


def test_medium_risk_test_size_follows_from_the_stored_one():
    n = report.numbers()
    m = n.rule.loc["Medium"]
    assert SUMMARY["offers_per_price_to_settle_MEDIUM"] * (m["bar"] / m["gain"]) ** 2 == pytest.approx(7034, abs=5)
    assert n.settle_medium_as_seen == "7,000"


def test_links_to_files_in_the_readme_exist():
    links = [x for x in re.findall(r"\]\(([^)]+)\)", TEXT["README"]) if not x.startswith("http")]
    assert len(links) > 8 and all((ROOT / x).exists() for x in links)


def test_pdfs():
    for path in PDFS:
        doc = pdf(path)
        assert doc.metadata.author == "Peter Thompson"
        links = [a.get_object().get("/A", {}).get("/URI", "") for a in doc.pages[0].get("/Annots", [])]
        assert any(report.APP in x for x in links), "the live app link must be on the first page"
        assert not re.search(r"claude|anthropic", str(doc.metadata) + "".join(p.extract_text() for p in doc.pages), re.I)
    assert len(pdf(PDFS[1]).pages) == 1


def test_html_is_one_self_contained_file():
    html = HTML.read_text(encoding="utf-8")
    assert not re.search(r'<(?:script|img|iframe)[^>]+src="(?!data:)', html) and not re.search(r'<link[^>]+rel="stylesheet"[^>]+href="(?!data:)', html)
    assert '<meta name="author" content="Peter Thompson">' in html and report.APP in html
    # Quarto embeds the Bootstrap icon list, which names an icon for many companies. Those names aren't credits.
    text = re.sub(r"\.bi-[a-z0-9-]+::before \{[^}]*\}", "", html)
    assert not re.search(r"claude|anthropic|/root/|/home/user", text, re.I)
    n = report.numbers()
    assert f"earned {n.lost} rand less" in html and n.lost_range in html
