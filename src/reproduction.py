"""Audit regenerated tables against the published panel analysis."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from PIL import Image

BENCHMARK = "association/table3_benchmark.csv"
# Saved output of notebook 03 at 20cd0b5, with its original decimal precision.
HISTORICAL = {
    "base.oof_r2_mean": 0.453,
    "base.oof_r2_std": 0.052,
    "base.linear_oof_r2": 0.380,
    "tuned.tuned_oof_r2_mean": 0.509,
    "tuned.tuned_oof_r2_std": 0.052,
    "base.feature_importances.v2x_polyarchy": 0.1561,
    "base.feature_importances.log_gdppc": 0.0598,
    "base.feature_importances.populism_governing": 0.0363,
    "tuned.feature_importances.v2x_polyarchy": 0.1525,
    "tuned.feature_importances.log_gdppc": 0.0508,
    "tuned.feature_importances.populism_governing": 0.0158,
}


def _read(path: Path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.reader(src))


def compare_table(name: str, original: Path, generated: Path) -> tuple[dict, list]:
    """Compare every cell, preserving labels, column order and missingness."""
    header, *old = _read(original)
    columns, *new = _read(generated)
    if header != columns or len(old) != len(new):
        raise ValueError(f"{name}: columns or row count changed")
    cells = []
    maximum = 0.0
    count = 0
    status = "MATCH"
    for row, (left, right) in enumerate(zip(old, new, strict=True), 1):
        for col, expected, actual in zip(header, left, right, strict=True):
            state = "FAIL"
            try:
                a, b = float(expected), float(actual)
            except ValueError:
                if expected == actual:
                    state = "MATCH"
            else:
                count += 1
                if math.isfinite(a) and math.isfinite(b):
                    maximum = max(maximum, abs(a - b))
                    if math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-10):
                        state = "MATCH"
                    elif (
                        name == BENCHMARK
                        and col == "r2"
                        and left[0] == "XGBoost, GroupKFold"
                        and b <= 1
                    ):
                        state = "REVIEW"
            cells.append((name, row, col, expected, actual, state))
            if state != "MATCH" and status != "FAIL":
                status = state
    return dict(table=name, rows=len(old), numbers=count, max_delta=maximum, status=status), cells


def check_folds(results: dict) -> None:
    base, tuned = results["base"]["folds"], results["tuned"]["folds"]
    if len(base) != 5 or sum(f["n_test"] for f in base) != 3940:
        raise ValueError("Unexpected number of folds or test observations")
    countries = {c for fold in base for c in fold["test_country_ids"]}
    if len(countries) != 95:
        raise ValueError("Expected 95 countries")
    for idx, (a, b) in enumerate(zip(base, tuned, strict=True), 1):
        test = set(a["test_country_ids"])
        if (
            a["fold"] != idx
            or b["fold"] != idx
            or len(test) != 19
            or len(a["test_country_ids"]) != 19
            or any(a[key] != b[key] for key in ("test_country_ids", "n_test"))
        ):
            raise ValueError(f"Unmatched outer fold {idx}")
        inner = b["validation_country_ids"]
        ids = [country for group in inner for country in group]
        if len(inner) != 3 or len(ids) != 76 or set(ids) != countries - test:
            raise ValueError(f"Overlapping or missing countries in inner fold {idx}")


def prediction_rows(results: dict):
    for key, expected in HISTORICAL.items():
        value = results
        for part in key.split("."):
            value = value[part]
        if not math.isfinite(value):
            raise ValueError(f"Non-finite prediction metric: {key}")
        precision = 4 if "feature_importances" in key else 3
        status = "MATCH" if round(value, precision) == expected else "REVIEW"
        yield key, expected, value, value - expected, status


def _inventory(root: Path, pattern: str) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.glob(pattern) if p.is_file()}


def check_outputs(root: Path, run: Path) -> list[str]:
    tables = _inventory(root / "docs/tables", "*/*.csv")
    figures = _inventory(root / "docs/figures", "*/*.png")
    if len(tables) != 28 or len(figures) != 15:
        raise ValueError("Incomplete reference tables or figures")
    if (
        _inventory(run / "docs/tables", "*/*.csv") != tables
        or _inventory(run / "docs/figures", "*/*.png") != figures
    ):
        raise ValueError("Generated filenames differ from the reference inventory")
    for table in tables:
        if not (run / "docs/tables" / table).with_suffix(".md").read_text(encoding="utf-8").strip():
            raise ValueError(f"Empty Markdown table for {table}")
    assets = list((run / "report/images").glob("*.png"))
    if len(assets) != 10:
        raise ValueError("Expected ten report images")
    for path in assets + [run / "docs/figures" / name for name in figures]:
        with Image.open(path) as image:
            image.verify()
    return sorted(tables)


def compare_results(root: Path, run: Path) -> int:
    results = json.loads((run / "prediction.json").read_text(encoding="utf-8"))
    check_folds(results)
    tables = check_outputs(root, run)
    metrics = list(prediction_rows(results))
    with (run / "metrics.csv").open("w", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(["metric", "historical", "observed", "delta", "status"])
        writer.writerows(metrics)

    stats = []
    cells = []
    for name in tables:
        path = Path("docs/tables") / name
        summary, rows = compare_table(name, root / path, run / path)
        stats.append(summary)
        cells.extend(rows)
    for filename, data in [
        ("comparison.csv", cells),
        ("differences.csv", [c for c in cells if c[-1] != "MATCH"]),
    ]:
        with (run / filename).open("w", encoding="utf-8", newline="") as dest:
            writer = csv.writer(dest)
            writer.writerow(["table", "data_row", "column", "historical", "observed", "status"])
            writer.writerows(data)
    with (run / "tables.csv").open("w", encoding="utf-8", newline="") as dest:
        table_writer = csv.DictWriter(dest, fieldnames=list(stats[0]))
        table_writer.writeheader()
        table_writer.writerows(stats)

    statuses = [s["status"] for s in stats]
    print(
        f"{statuses.count('MATCH')}/{len(tables)} tables match. See tables.csv and differences.csv."
    )
    for key, expected, actual, _, status in metrics:
        print(f"{status:6}  {key}: {expected} -> {actual:.6f}")
    if "FAIL" in statuses:
        print("FAIL: unexpected table differences")
        return 1
    if "REVIEW" in statuses or any(row[-1] == "REVIEW" for row in metrics):
        print("REVIEW: prediction metrics differ from the saved notebook. See metrics.csv.")
    return 0
