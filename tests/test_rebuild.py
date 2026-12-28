"""Source and panel guards should run without downloading the external V-Dem file."""

import math
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest

from preprocessing import OUTPUT_COLUMNS
from rebuild import SENSITIVITY, VPARTY, VPARTY_SHA, check_sensitivity, sha256, stage, verify_panel

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data/processed/panel_populism_corruption.parquet"


@pytest.fixture
def panel():
    return pl.DataFrame(
        {
            "country_id": [1, 1, 2],
            "year": [2000, 2001, 2001],
            "e_gdppc": [1.0, 2.0, None],
            "log_gdppc": [0.0, math.log(2.0), None],
            "v2x_corr": [0.25, 0.1, 0.1],
        }
    )


def test_release_inputs_and_preprocessing_order():
    published = pl.read_parquet(PANEL)
    assert OUTPUT_COLUMNS == published.columns
    assert sha256(ROOT / VPARTY) == VPARTY_SHA
    assert verify_panel(published, published) == 0


@pytest.mark.parametrize("direction", [-math.inf, math.inf])
def test_one_log_step_accepted_but_two_rejected(panel, direction):
    data = panel.clone()
    data[1, "log_gdppc"] = math.nextafter(math.log(2), direction)
    assert verify_panel(panel, data) == 1
    data[1, "log_gdppc"] = math.nextafter(data[1, "log_gdppc"], direction)
    with pytest.raises(ValueError, match="log_gdppc"):
        verify_panel(panel, data)


def test_log_must_also_agree_with_gdp(panel):
    panel[1, "log_gdppc"] = 0.0
    with pytest.raises(ValueError, match="log_gdppc"):
        verify_panel(panel, panel)


@pytest.mark.parametrize(
    "row,column,value",
    [
        (0, "country_id", 2),
        (0, "year", 2001),
        (0, "e_gdppc", math.nextafter(1.0, 2.0)),
        (0, "v2x_corr", math.nextafter(0.25, 0.0)),
        (0, "v2x_corr", None),
        (2, "log_gdppc", 0.0),
        (0, "log_gdppc", None),
        (1, "log_gdppc", math.nan),
        (1, "log_gdppc", math.inf),
    ],
)
def test_reject_changed_cell(panel, row, column, value):
    data = panel.clone()
    data[row, column] = value
    with pytest.raises(ValueError, match=column):
        verify_panel(panel, data)


def test_reject_changed_structure(panel):
    for bad in (
        panel.reverse(),
        panel.head(2),
        panel.select(panel.columns[::-1]),
        panel.cast({"year": pl.Int32}),
        panel.rename({"country_id": "id"}),
    ):
        with pytest.raises(ValueError):
            verify_panel(panel, bad)


def test_staging_checks_bytes_before_conversion(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "work" / "data"
    with pytest.raises(FileNotFoundError, match="Missing input"):
        stage(source, target, VPARTY_SHA)
    source.write_bytes(b"release")
    digest = sha256(source)
    stage(source, target, digest)
    assert target.read_bytes() == source.read_bytes()
    source.write_bytes(b"releasE")
    with pytest.raises(ValueError, match="SHA-256"):
        stage(source, target, digest)


@pytest.mark.parametrize("change", ["missing", "sample", "coefficient"])
def test_sensitivity_rejects_regressions(panel, tmp_path, change, mocker):
    import pandas as pd

    fits = {}
    for label, (coef, low, high, p) in SENSITIVITY.items():
        term = "populism_governing"
        fit = mocker.Mock(nobs=3940, params=pd.Series({term: coef}), pvalues={term: p})
        fit.conf_int.return_value = pd.DataFrame([[low, high]], index=[term])
        fits[label] = fit
    mocker.patch("association.sensitivity.fit_aggregation_robustness", return_value=fits)
    mocker.patch("association.sensitivity.fit_control_set_robustness", return_value={})
    args = (panel, tmp_path / "fake.duckdb", tmp_path / "sensitivity.csv")
    check_sensitivity(*args)
    if change == "missing":
        fits.popitem()
    elif change == "sample":
        fits[label].nobs -= 1
    else:
        fits[label].params[term] += 0.0001
    with pytest.raises(ValueError, match="(?i)sensitivity"):
        check_sensitivity(*args)


@pytest.mark.parametrize("args", [[], ["--from-sources", "unused.RData"]])
def test_published_checksum_required_in_both_modes(tmp_path, args):
    # The CLI resolves paths relative to its own location. Leave the working tree alone.
    script = tmp_path / "scripts/reproduce.py"
    script.parent.mkdir()
    script.write_bytes((ROOT / "scripts/reproduce.py").read_bytes())
    module = tmp_path / "src/reproduction.py"
    module.parent.mkdir()
    module.write_bytes((ROOT / "src/reproduction.py").read_bytes())
    target = tmp_path / PANEL.relative_to(ROOT)
    target.parent.mkdir(parents=True)
    target.write_bytes(b"modified")
    result = subprocess.run([sys.executable, script, *args], capture_output=True, text=True)
    assert result.returncode != 0
    assert "differs from the published panel" in result.stderr
    assert not list((tmp_path / "build/reproductions").iterdir())
