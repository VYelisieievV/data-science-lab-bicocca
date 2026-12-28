"""Generate the README figure from the four institutional estimates in report Table 4."""

import csv
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "docs/tables/decomposition/table2_twfe_m3.csv"
FIGURE = ROOT / "docs/figures/portfolio/institutions.svg"


def axis(value: float) -> float:
    return 256 + (value + 0.3) * 880


def signed(value: float) -> str:
    return f"{value:+.3f}".replace("-", "−")


def render() -> str:
    with TABLE.open(encoding="utf-8", newline="") as stream:
        rows = [
            r
            for r in csv.DictReader(stream)
            if r["sample_mode"] == "outcome_specific" and r["outcome"] != "Composite"
        ]
    names = [r["outcome"] for r in rows]
    if names != ["Executive", "Public sector", "Legislative", "Judicial"]:
        raise ValueError(f"Check the dimensions and reading order: {names}")

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="492" '
        'viewBox="0 0 1000 492" role="img" aria-labelledby="title description">',
        '<title id="title">Governing-party populism and corruption by institution</title>',
        '<desc id="description">Standardised coefficients with 95% confidence intervals. '
        "Adjusted p-values account for four tests. See Table 4 of the report.</desc>",
        '<rect width="1000" height="492" rx="8" fill="#f8f6ef"/>',
        '<g fill="#21231f" font-family="Arial, sans-serif" font-size="21">',
        '<text x="36" y="52" font-family="Georgia, serif" font-size="35" '
        'font-weight="bold">Populism and corruption by institution</text>',
        '<text x="36" y="90" fill="#52554c">Standardised estimates and 95% confidence '
        "intervals within countries</text>",
        '<path d="M36 115H964M36 421H964" stroke="#b9b8ae"/>',
        '<g fill="#54564f" font-size="18" font-weight="bold">',
        '<text x="36" y="150">Institution</text>',
        '<text x="812" y="150" text-anchor="end">Estimate</text>',
        '<text x="962" y="150" text-anchor="end">Adjusted p</text></g>',
    ]
    for tick in range(-3, 3):
        x = axis(tick / 10)
        label = f"{tick / 10:.1f}".replace("-", "−") if tick else "0"
        colour = "#292a26" if not tick else "#cfcec4"
        svg.append(
            f'<path d="M{x:g} 171V388" stroke="{colour}" stroke-width="1.5"/>'
            f'<text x="{x:g}" y="150" font-size="18" text-anchor="middle">{label}</text>'
        )
    for i, row in enumerate(rows):
        value = float(row["standardized_coefficient"])
        lo = float(row["standardized_ci_low"])
        hi = float(row["standardized_ci_high"])
        q = float(row["fdr_q_value"])
        if not (-0.3 <= lo <= value <= hi <= 0.2 and 0 <= q <= 1):
            raise ValueError("Check plot range before rendering")
        y = 191 + i * 57
        name = escape(row["outcome"])
        colour, weight = ("#b63423", "bold") if q < 0.05 else ("#242620", "normal")
        svg.append(
            f'<g fill="{colour}" font-weight="{weight}">'
            f"<title>{name} {signed(value)}, 95% CI [{lo:.3f}, {hi:.3f}], q = {q:.4f}</title>"
            f'<text x="36" y="{y + 7}">{name}</text>'
            f'<path d="M{axis(lo):.2f} {y}H{axis(hi):.2f}" stroke="{colour}" stroke-width="4"/>'
            f'<circle cx="{axis(value):.2f}" cy="{y}" r="8"/>'
            f'<text x="812" y="{y + 7}" text-anchor="end">{signed(value)}</text>'
            f'<text x="962" y="{y + 7}" text-anchor="end">{q:.3f}</text></g>'
        )
    svg.append(
        '<text x="36" y="462" fill="#50514b" font-size="18">Model M3  ·  '
        "Country and year effects  ·  GDP and electoral democracy  ·  Four tests</text></g></svg>"
    )
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    FIGURE.write_text(render(), encoding="utf-8", newline="\n")
