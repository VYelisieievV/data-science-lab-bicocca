"""Build the static study from the published summary tables, with no network calls."""

from __future__ import annotations

import csv
import math
import shutil
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TABLES = ROOT / "docs/tables"
REPO = "https://github.com/VYelisieievV/data-science-lab-bicocca"
BASE = REPO + "/blob/ece1f730d7495dde200fedc4aa1ff6d6a033bc0e"
FILES = (
    "mark.svg",
    "dome.svg",
    "social-preview.png",
    "study.css",
    "study.js",
    "_headers",
    "fonts/dm-sans.woff2",
    "fonts/source-serif-4.woff2",
    "fonts/italic.woff2",
    "fonts/dm-sans-OFL.txt",
    "fonts/source-serif-4-OFL.txt",
)


def rows(path):
    with (TABLES / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def num(value, digits=4):
    return f"{float(value):.{digits}f}".replace("-", "−")


def table(title, header, records):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in header)
    body = ""
    for name, *values in records:
        cells = "".join(f"<td>{escape(v)}</td>" for v in values)
        body += f'<tr><th scope="row">{escape(name)}</th>{cells}</tr>'
    return f"""<details class="values"><summary>View data table</summary>
    <div tabindex="0" role="region" aria-label="{title} data">
    <table><caption>{title}</caption><thead><tr>{head}</tr></thead>
    <tbody>{body}</tbody></table></div></details>"""


def plot(key, title, labels, vals, bounds, default, note):
    marks, cards, data = [], [], []
    minimum, maximum = bounds

    def pct(v):
        return f"{100 * (v - minimum) / (maximum - minimum):.5f}%"

    for name, (beta, low, high, p, q, count) in zip(labels, vals, strict=True):
        name = escape(name)
        if not (minimum <= low <= beta <= high <= maximum and 0 <= float(p) <= 1):
            raise ValueError(f"Check estimate and axis for {name}")
        interval = f"[{num(low, 3)}, {num(high, 3)}]"
        stats = f"p = {num(p)}" + (f" · q = {num(q)}" if q else "")
        sample = f"{int(count):,}" if count else ""
        pos = f"--lo:{pct(low)};--hi:{pct(high)};--point:{pct(beta)}"
        marks.append(f"""<div class="row" style="{pos}">
        <span>{name}</span><span class="track" aria-hidden="true"><i></i><b></b></span>
        <span>{num(beta)}</span></div>""")
        cards.append(f"""<div class="readout"><h4>{name}</h4>
        <p class="number">{num(beta)}</p><p>95% CI {interval}</p>
        <p>{stats}</p>{f"<p>{sample} country-years</p>" if sample else ""}</div>""")
        data.append(
            [name, num(beta), interval, num(p)] + ([num(q) if q else "—", sample] if count else [])
        )
    heads = ["Comparison", "Estimate", "95% CI", "p"] + (["q", "N"] if vals[0][5] else [])
    ticks = "".join(
        f'<span style="left:{pct(t / 10)}">{num(t / 10, 1) if t else "0"}</span>'
        for t in range(round(minimum * 10), round(maximum * 10) + 1, 2)
    )
    return f"""<div class="panel" id="{key}">
    <div class="chartbox">
    <div class="chart"><h3>{title}</h3>
    <p class="legend"><i></i>Estimate and 95% confidence interval</p>
    <p class="hint enhance">Select a row to inspect the estimate.</p>
    <div class="plot" data-initial="{default}" style="--zero:{pct(0)}">
    {"".join(marks)}<div class="axis" aria-hidden="true">{ticks}</div></div></div>
    <div class="insight"><div class="enhance" aria-live="polite" aria-atomic="true">
    {"".join(cards)}</div>
    <p>{note}</p></div></div>{table(title, heads, data)}</div>"""


def association():
    def estimates(path):
        result = []
        for r in rows("association/" + path):
            low, high = map(float, r["95% CI"].strip("[]").split(","))
            result.append((float(r["Populism coef"]), low, high, r["p"], "", ""))
        return result

    return plot(
        "comparisons",
        "Comparing countries and years",
        ["Pooled", "Between countries", "Within countries", "Within + year effects"],
        estimates("table2_between_vs_within.csv"),
        (-0.2, 0.6),
        1,
        "The between-country comparison uses national averages. The within-country comparison "
        "follows the same country over time.",
    ) + plot(
        "controls",
        "Adding controls to the same-year model",
        ["Country + year", "+ GDP per capita", "+ Democracy", "+ Past corruption"],
        estimates("table1_twfe_grid.csv"),
        (-0.2, 0.2),
        2,
        "Each row adds a control to the previous model. Accounting for "
        "last year’s corruption brings the estimate close to zero.",
    )


def breakdown():
    output = ""
    for key, title, note in [
        (
            "outcome_specific",
            "All available country-years",
            "Each institution uses its available observations. Only the judicial estimate "
            "remains significant after adjustment for four comparisons.",
        ),
        (
            "common",
            "Same country-years for every measure",
            "Every row now uses 3,745 observations. The judicial association weakens "
            "but still passes the 5% false discovery rate threshold.",
        ),
    ]:
        selected = [r for r in rows("decomposition/table2_twfe_m3.csv") if r["sample_mode"] == key]
        if len(selected) != 5:
            raise ValueError("Incomplete breakdown")
        values = [
            (
                float(r["standardized_coefficient"]),
                float(r["standardized_ci_low"]),
                float(r["standardized_ci_high"]),
                r["p_value"],
                r["fdr_q_value"],
                r["n_obs"],
            )
            for r in selected
        ]
        output += plot(
            "available" if key != "common" else key,
            title,
            [r["outcome"] for r in selected],
            values,
            (-0.4, 0.2),
            4,
            note + " The estimates use standard deviations for comparability.",
        )
    return output


def direction():
    tests = [
        r
        for r in rows("decomposition/table4_direction_joint_tests.csv")
        if r["model"] == "granger" and r["sample_mode"] == "outcome_specific"
    ]
    lookup = {(r["outcome_key"], r["direction"]): r for r in tests}
    if len(lookup) != 10 or len(tests) != 10:
        raise ValueError("Incomplete direction tests")
    options, panels, records = [], [], []
    for key in ["composite", "executive", "public_sector", "legislative", "judicial"]:
        name = escape(lookup[key, "populism_to_corruption"]["outcome"])
        label = "Overall corruption" if key == "composite" else name + " corruption"
        options.append(f'<option value="{key}">{label}</option>')
        arrows = []
        for direction, title in [
            ("populism_to_corruption", "Populism → Corruption"),
            ("corruption_to_populism", "Corruption → Populism"),
        ]:
            r = lookup[key, direction]
            p, q = r["joint_p_value"], r["fdr_q_value"]
            if not math.isfinite(float(p)) or r["joint_df"] != "2":
                raise ValueError("Expected a two-lag joint test")
            n = f"{int(r['n_obs']):,}"
            stat = f"p = {num(p)}" + (f" · q = {num(q)}" if q else "")
            records.append([name, title, num(p), num(q) if q else "—", n])
            flag = "Predictive signal" if r["reject_fdr_05"] == "True" else "No clear signal"
            arrows.append(
                f"<div><h4>{title}</h4><strong>{flag}</strong><p>{stat} · N = {n}</p></div>"
            )
        explanation = {
            "composite": "Neither direction clears the 5% threshold for the overall index.",
            "legislative": "Earlier populism adds information about legislative "
            "corruption. This signal disappears in first-difference and election-only checks.",
        }.get(key, f"Neither direction clears the adjusted 5% threshold for {label.lower()}.")
        panels.append(f"""<div class="panel" id="{key}"><h3>{label}</h3>
        <div class="arrows">{"".join(arrows)}</div><p>{explanation}</p></div>""")
    return {
        "options": "".join(options),
        "direction": "".join(panels),
        "direction_table": table(
            "Two-year predictive tests", ["Measure", "Direction", "p", "q", "N"], records
        ),
    }


def build(dest):
    page = (HERE / "index.html").read_text(encoding="utf-8")
    fields = {
        "repo": REPO,
        "base": BASE,
        "tree": BASE.replace("/blob/", "/tree/"),
        "pdf": REPO + "/blob/main/output/pdf/Populism_and_Corruption.pdf",
        "association": association(),
        "breakdown": breakdown(),
        **direction(),
    }
    for key in sorted(fields, key=len, reverse=True):
        page = page.replace("@" + key, fields[key])
    if "@" in page:
        raise ValueError("Unresolved template field")
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for f in FILES:
        (dest / f).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(HERE / f, dest / f)
    files = [p for p in dest.rglob("*") if p.is_file()]
    if {p.relative_to(dest).as_posix() for p in files} != {*FILES, "index.html"}:
        raise ValueError("Unexpected file in static output. Inspect before deploying.")
    if len(files) > 20000 or max(p.stat().st_size for p in files) > 25 * 1024**2:
        raise ValueError("Exceeds the Workers Free asset limits")
    print(f"{len(files)} files including _headers, {sum(p.stat().st_size for p in files)} bytes")


if __name__ == "__main__":
    build(ROOT / "build/study")
