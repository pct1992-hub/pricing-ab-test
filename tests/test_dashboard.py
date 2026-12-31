"""Checks on the Power BI project: grouped data only, no broken fields, and text that matches the results."""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA, DASH = ROOT / "data" / "processed", ROOT / "dashboard"
TABLES = {p.stem: p.read_text(encoding="utf-8") for p in DASH.glob("*.SemanticModel/definition/tables/*.tmdl")}
VISUALS = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in DASH.glob("*.Report/definition/pages/*/visuals/*/visual.json")}
PAGES = [json.loads(p.read_text(encoding="utf-8")) for p in DASH.glob("*.Report/definition/pages/*/page.json")]
SUMMARY = json.loads((DATA / "summary.json").read_text())
SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "near", "of", "on", "or", "over", "per", "the", "to", "vs.", "within"}


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def words() -> str:
    return " ".join(d["value"] for v in VISUALS.values() for d in walk(v) if "textStyle" in d)


def literal(prop) -> str | None:
    try:
        return prop["expr"]["Literal"]["Value"].strip("'").replace("''", "'")
    except (KeyError, TypeError):
        return None


def test_reads_only_grouped_tables_from_the_public_repository():
    source = (next(DASH.glob("*.SemanticModel")) / "definition" / "expressions.tmdl").read_text()
    assert "https://raw.githubusercontent.com/pct1992-hub/pricing-ab-test/main/data/processed/" in source
    model = "\n".join(TABLES.values())
    assert model.count("Web.Contents(") == model.count("Web.Contents(DataUrl, [RelativePath = ")
    files = set(re.findall(r'RelativePath = "([^"]+)"', model))
    assert files and all((DATA / f).exists() for f in files)


def test_no_personal_paths_or_cached_data():
    for p in DASH.rglob("*"):
        if p.is_file() and ".pbi" not in p.parts:
            assert p.suffix not in {".abf", ".pbix"}
            if p.suffix == ".jpg":
                continue
            assert not re.search(r"[A-Z]:\\\\?Users", p.read_text(encoding="utf-8")), p


def test_every_field_on_a_page_exists_in_the_model():
    fields = {(t, n.strip("'")) for t, text in TABLES.items() for n in re.findall(r"^\t(?:measure|column) ('[^']+'|\S+)", text, re.M)}
    used = set()
    for d in (d for v in VISUALS.values() for d in walk(v)):
        for kind in ("Measure", "Column"):
            entity = d.get(kind, {}).get("Expression", {}).get("SourceRef", {}).get("Entity") if isinstance(d.get(kind), dict) else None
            if entity:
                used.add((entity, d[kind]["Property"]))
    assert used and used <= fields


def test_every_chart_and_table_has_alt_text():
    for name, v in VISUALS.items():
        if v["visual"]["visualType"] != "textbox":
            assert literal(v["visual"]["visualContainerObjects"]["general"][0]["properties"]["altText"]), name


def test_titles_use_title_case():
    titles = [p["displayName"] for p in PAGES] + [n.strip("'") for t in TABLES.values() for n in re.findall(r"^\t(?:measure|column) ('[^']+'|\S+)", t, re.M)]
    for v in VISUALS.values():
        titles += [d["displayName"] for d in walk(v) if "displayName" in d]
        for d in walk(v):
            titles += [literal(d[k]) for k in ("titleText",) if literal(d.get(k))]
        for t in v["visual"].get("visualContainerObjects", {}).get("title", []):
            titles += [literal(t["properties"]["text"])] if literal(t["properties"].get("text")) else []
        titles += [d["value"] for d in walk(v) if d.get("textStyle", {}).get("fontFamily") == "Segoe UI Semibold"]
    for title in titles:
        for i, w in enumerate(re.findall(r"[A-Za-z][A-Za-z'.]*", title)):
            assert w[0].isupper() or (i and w.lower() in SMALL), title


def test_numbers_typed_into_the_model_match_the_checks_document():
    doc = (ROOT / "docs" / "data_and_design_checks.md").read_text(encoding="utf-8")
    facts = re.findall(r'\{"(Low|Medium|High)", \d, ([\d.]+), ([\d.]+)\}', TABLES["Risk Group"])
    assert len(facts) == 3
    for group, rate, applied in facts:
        row = re.search(rf"^\| {group} \| [\d,]+ \| [\d.]+% \| ([\d.]+)% \| ([\d.]+)% \|$", doc, re.M)
        assert float(row[1]) == float(rate) and float(row[2]) == pytest.approx(float(applied) * 100)


def test_numbers_in_the_text_match_the_results():
    text = words()
    rule = pd.read_csv(DATA / "decision_rule.csv").set_index("risk_group")
    assert set(rule["verdict"]) == {"Can't tell"} and (rule["lower"] < 0).all() and (rule["upper"] > 0).all()
    assert f"Medium risk at {rule.loc['Medium', 'best_lower_price']}%" in text
    assert f"about {SUMMARY['net_base']['effect'] / SUMMARY['average_net_revenue']:.0%} of average net revenue" in text
    checks = pd.read_csv(DATA / "load_checks.csv").set_index("item")["data"]
    for item in ("Offers in the main sample", "Offers at or below the normal rate", "Offers used for loan size and revenue", "Offers above the normal rate"):
        assert f"{checks[item]:,.0f}" in text, item
    assert f"{SUMMARY['bend']['applicants_above']} of those customers applied" in text
    for group, normal in rule["normal_rate"].items():
        assert f"{normal}% for {group.lower()}" in text


def test_numbers_in_the_chart_notes_match_the_results():
    balance = pd.read_csv(DATA / "balance.csv")
    assert len(balance) == 14 and balance["difference_sd"].abs().max() < 0.003
    assert (balance["lower"] < 0).all() and (balance["upper"] > 0).all()
    bands = pd.read_csv(DATA / "naive_vs_adjusted.csv")
    for name, method in (("mixed_chart", "Mixed Together"), ("separated_chart", "Within Risk Group and Wave")):
        rate = bands.loc[bands["method"] == method, "application_rate"]
        alt = literal(VISUALS[name]["visual"]["visualContainerObjects"]["general"][0]["properties"]["altText"])
        assert f"from {rate.iloc[0]:.1%} to {rate.iloc[-1]:.1%}" in alt
    ratio = SUMMARY["applied_mixed"]["effect"] / SUMMARY["applied"]["effect"]
    assert 2.7 < ratio < 3
