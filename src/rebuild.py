"""Rebuild the study panel from pinned inputs in an isolated reproduction directory."""

from __future__ import annotations

import csv
import hashlib
import math
import shutil
from pathlib import Path

import duckdb
import polars as pl
import pyarrow as pa
import pyarrow.csv

from preprocessing import run

VDEM_SHA = "39b412d39a061c18f20c98e4ad4d6355b05a0441df31be4ee9aec420dc3d95ea"
VPARTY_SHA = "fc1abc47d97519462c046d7bb3d6dc41946f5325939c13b2ce82799d2c55bea8"
VPARTY = Path("data/raw/V-Party/V-Dem-CPD-Party-V2.csv")
VDEM = Path("data/raw/V-Dem/V-Dem-CY-Full+Others-v16.csv")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage(source: Path, dest: Path, expected: str) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Missing input: {source}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    if sha256(dest) != expected:
        raise ValueError(f"{source.name} differs from the expected release (SHA-256)")


def convert_vdem(source: Path, dest: Path) -> None:
    try:
        import pyreadr
    except ImportError as exc:
        raise ImportError("Install the R reader with uv run --locked --extra sources") from exc

    frame = pyreadr.read_r(str(source))["vdem"]
    table = pa.Table.from_pandas(frame, preserve_index=False)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pa.csv.write_csv(table, dest, write_options=pa.csv.WriteOptions(batch_size=256))


def verify_panel(reference: pl.DataFrame, observed: pl.DataFrame) -> int:
    """Compare every stored value, allowing only adjacent float64 log results."""
    if reference.shape != observed.shape or reference.schema != observed.schema:
        raise ValueError("Panel shape, column order or types differ from the published panel")
    for name in reference.columns:
        if name != "log_gdppc" and not reference[name].equals(observed[name]):
            raise ValueError(f"Panel differs in {name}, including row order or missing values")

    changed = 0
    for i, (gdp, expected, actual) in enumerate(
        zip(reference["e_gdppc"], reference["log_gdppc"], observed["log_gdppc"], strict=True)
    ):
        if gdp is None and expected is None and actual is None:
            continue
        if gdp is None or expected is None or actual is None or not math.isfinite(actual):
            raise ValueError(f"Invalid log_gdppc or missing value at row {i}")
        # Require proximity both to the frozen value and to a fresh scalar calculation.
        for target in (expected, math.log(gdp)):
            if actual != target and math.nextafter(target, actual) != actual:
                raise ValueError(f"log_gdppc exceeds one floating-point step at row {i}")
        changed += actual != expected
    return changed


# Notebook 03, final sensitivity tables at their displayed precision (coef, CI, p).
SENSITIVITY = {
    "Senior governing party (baseline)": (-0.0715, -0.141, -0.002, 0.043),
    "All government parties (coalition, vote-wtd)": (-0.0567, -0.126, 0.013, 0.110),
    "All parties (seat-share-wtd)": (-0.0832, -0.214, 0.047, 0.212),
    "Minimal (GDP only)": (-0.0715, -0.141, -0.002, 0.043),
    "Implemented (GDP + polyarchy)": (-0.0638, -0.123, -0.004, 0.036),
    "Original design (GDP + rule + regime)": (-0.0265, -0.073, 0.019, 0.258),
}


def check_sensitivity(panel: pl.DataFrame, db: Path, dest: Path) -> None:
    from association.sensitivity import fit_aggregation_robustness, fit_control_set_robustness

    frame = panel.to_pandas()
    models = fit_aggregation_robustness(frame, db) | fit_control_set_robustness(frame, db)
    if models.keys() != SENSITIVITY.keys():
        raise ValueError("Unexpected sensitivity models")
    with dest.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["model", "n", "coef", "CI_low", "CI_high", "p"])
        for label, model in models.items():
            (term,) = [name for name in model.params.index if "populism" in name]
            coef = model.params[term]
            low, high = model.conf_int().loc[term]
            p = model.pvalues[term]
            values = (round(coef, 4), round(low, 3), round(high, 3), round(p, 3))
            if model.nobs != 3940 or values != SENSITIVITY[label]:
                raise ValueError(f"Sensitivity check failed for {label}: {model.nobs}, {values}")
            writer.writerow([label, model.nobs, coef, low, high, p])


def rebuild(root: Path, work: Path, source: Path, panel: Path, published_sha: str) -> dict:
    """Replace only the disposable working copy after reading the checked reference."""
    rdata = work / "vdem.RData"
    stage(source, rdata, VDEM_SHA)
    stage(root / VPARTY, work / VPARTY, VPARTY_SHA)
    convert_vdem(rdata, work / VDEM)

    db = work / "study.duckdb"
    sql = (root / "docker/duckdb/init.sql").read_text(encoding="utf-8")
    raw = (work / "data/raw").as_posix().replace("'", "''")
    with duckdb.connect(str(db)) as connection:
        connection.execute(sql.replace("'/data/raw/", f"'{raw}/"))

    target = work / panel
    reference = pl.read_parquet(target)
    run(db, target.parent)
    observed = pl.read_parquet(target)
    changed = verify_panel(reference, observed)
    check_sensitivity(observed, db, work / "sensitivity.csv")
    print(f"Panel verified ({changed} log roundoffs). All six sensitivity checks passed.")
    return {
        "mode": "sources",
        "published_panel_sha256": published_sha,
        "panel_sha256": sha256(target),
        "vdem_rdata_sha256": VDEM_SHA,
        "vdem_csv_sha256": sha256(work / VDEM),
        "vparty_csv_sha256": VPARTY_SHA,
        "log_roundoffs": changed,
    }
