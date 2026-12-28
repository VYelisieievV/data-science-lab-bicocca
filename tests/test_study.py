"""Validate the public interactive study without a browser or external datasets."""

import csv
import runpy
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = runpy.run_path(str(ROOT / "demo/build.py"))


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.in_row = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        if tag == "tr":
            self.tables[-1].append([])
            self.in_row = True

    def handle_data(self, data):
        if self.in_row and data.strip():
            self.tables[-1][-1].append(data.strip())

    def handle_endtag(self, tag):
        if tag == "tr":
            self.in_row = False


def source(path):
    with (ROOT / "docs/tables" / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def number(value):
    return float(value.replace("−", "-").replace(",", ""))


def test_html_tables_match_published_estimates(tmp_path):
    STUDY["build"](tmp_path)
    parser = Tables()
    parser.feed((tmp_path / "index.html").read_text(encoding="utf-8"))
    a, b, d, available, common = (t[1:] for t in parser.tables)
    for actual, name in [(a, "table2_between_vs_within"), (b, "table1_twfe_grid")]:
        ref = source(f"association/{name}.csv")
        assert len(actual) == 4
        for row, raw in zip(actual, ref, strict=True):
            assert number(row[1]) == float(raw["Populism coef"])
            assert row[2].replace("−", "-") == raw["95% CI"]
            assert number(row[3]) == float(raw["p"])

    tests = {
        (r["outcome"], r["direction"]): r
        for r in source("decomposition/table4_direction_joint_tests.csv")
        if r["sample_mode"] == "outcome_specific" and r["model"] == "granger"
    }
    assert len(d) == len(tests) == 10
    for name, direction, p, q, n in d:
        r = tests[name, direction.lower().replace(" → ", "_to_")]
        assert number(p) == round(float(r["joint_p_value"]), 4)
        assert number(n) == int(r["n_obs"])
        assert q == (f"{float(r['fdr_q_value']):.4f}" if r["fdr_q_value"] else "—")

    estimates = source("decomposition/table2_twfe_m3.csv")
    for mode, table in [("outcome_specific", available), ("common", common)]:
        assert len(table) == 5
        for name, beta, ci, p, q, n in table:
            r = next(r for r in estimates if r["sample_mode"] == mode and r["outcome"] == name)
            assert number(beta) == round(float(r["standardized_coefficient"]), 4)
            assert number(n) == int(r["n_obs"])
            assert number(p) == round(float(r["p_value"]), 4)
            assert q == (f"{float(r['fdr_q_value']):.4f}" if r["fdr_q_value"] else "—")
            for value, key in zip(ci[1:-1].split(", "), ["low", "high"], strict=True):
                assert number(value) == round(float(r[f"standardized_ci_{key}"]), 3)


def test_release_is_repeatable_and_contains_only_public_assets(tmp_path):
    def files():
        return {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    STUDY["build"](tmp_path)
    first = files()
    assert len(first) == 12
    assert {p.suffix for p in first} == {
        "",
        ".txt",
        ".css",
        ".woff2",
        ".js",
        ".svg",
        ".html",
        ".png",
    }
    STUDY["build"](tmp_path)
    assert files() == first
    (tmp_path / "unrelated.csv").write_text("extra")
    with pytest.raises(ValueError, match="Unexpected file"):
        STUDY["build"](tmp_path)


def test_study_social_preview(tmp_path):
    class Preview(HTMLParser):
        def __init__(self):
            super().__init__()
            self.fields = {}

        def handle_starttag(self, tag, attrs):
            data = dict(attrs)
            if tag == "link" and data.get("rel") == "canonical":
                self.fields["canonical"] = data["href"]
            if tag == "meta" and "content" in data:
                key = data.get("property") or data.get("name")
                if key and key.startswith(("og:", "twitter:")):
                    assert key not in self.fields
                    self.fields[key] = data["content"]

    STUDY["build"](tmp_path)
    parser = Preview()
    parser.feed((tmp_path / "index.html").read_text(encoding="utf-8"))
    tags = parser.fields
    url = tags["canonical"]
    assert tags["og:url"] == url and url.startswith("https://")
    assert f"]({url})" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert tags["og:type"] == "website"
    assert tags["twitter:card"] == "summary_large_image"
    assert all(tags[key].strip() for key in ("og:title", "og:description", "og:image:alt"))
    assert tags["og:image"] == (
        "https://raw.githubusercontent.com/VYelisieievV/data-science-lab-bicocca/"
        "main/demo/social-preview.png"
    )
    assert tags["og:image:type"] == "image/png"
    image = (tmp_path / "social-preview.png").read_bytes()
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert int.from_bytes(image[16:20], "big") == int(tags["og:image:width"]) == 1200
    assert int.from_bytes(image[20:24], "big") == int(tags["og:image:height"]) == 630


def test_portfolio_links_and_figure(tmp_path):
    STUDY["build"](tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    report = "output/pdf/Populism_and_Corruption.pdf"
    assert (ROOT / report).is_file()
    assert page.count(f'/blob/main/{report}"') == 2
    assert f"]({report})" in (ROOT / "README.md").read_text(encoding="utf-8")
    plot = runpy.run_path(str(ROOT / "scripts/plot_institutions.py"))
    assert plot["FIGURE"].read_text(encoding="utf-8") == plot["render"]()
