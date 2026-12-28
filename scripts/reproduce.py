"""Reproduce the published panel analysis in an empty workspace."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reproduction import compare_results  # noqa: E402

PANEL = Path("data/processed/panel_populism_corruption.parquet")
PANEL_SHA256 = "f68ea3bbf624e93dec52399d885163858a49fb9efb03d198f00a71ab33c38410"
NOTEBOOK = "04_causal_direction.ipynb"
GENERATORS = (
    "generate_artifacts.py",
    "generate_decomposition_artifacts.py",
    "generate_report_assets.py",
)


def prepare(work: Path) -> None:
    """Stage only code and inputs. No historical tables, plots or report assets."""
    if hashlib.sha256((ROOT / PANEL).read_bytes()).hexdigest() != PANEL_SHA256:
        raise ValueError(f"{PANEL} differs from the published panel")
    # Notebook 04 is plain Python. Run the same cells in order with the locked
    # interpreter, without a separate Jupyter kernel or cached cell outputs.
    notebook = json.loads((ROOT / "notebooks" / NOTEBOOK).read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    script = work / Path(NOTEBOOK).with_suffix(".py")
    script.write_text("\n\n".join(cells) + "\n", encoding="utf-8")
    files = [PANEL]
    files.extend(Path("scripts", name) for name in GENERATORS)
    files.extend(p.relative_to(ROOT) for p in (ROOT / "src").rglob("*.py"))
    for rel in files:
        (work / rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / rel, work / rel)


def generate(work: Path) -> None:
    env = dict(
        os.environ,
        MPLBACKEND="Agg",
        MPLCONFIGDIR=str(work / "mpl"),
        PYTHONHASHSEED="0",
        PYTHONUTF8="1",
        PYTHONWARNINGS="error::RuntimeWarning",
    )
    for name in (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "POLARS_MAX_THREADS",
        "LOKY_MAX_CPU_COUNT",
    ):
        env[name] = "2"
    steps = [
        ["scripts/generate_artifacts.py", "--with-tuning"],
        [Path(NOTEBOOK).with_suffix(".py").name],
        ["scripts/generate_decomposition_artifacts.py"],
        ["scripts/generate_report_assets.py"],
    ]
    for step in steps:
        print("Running", " ".join(step), flush=True)
        subprocess.run([sys.executable, *step], cwd=work, env=env, check=True)


def main() -> int:
    parent = ROOT / "build/reproductions"
    parent.mkdir(parents=True, exist_ok=True)
    tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        work = Path(tmp)
        prepare(work)
        generate(work)
        run = Path(tempfile.mkdtemp(prefix=tag, dir=parent))
        for name in ("docs", "report", "prediction.json"):
            (work / name).rename(run / name)

    print(f"Output: {run}", flush=True)
    packages = (
        "numpy",
        "pandas",
        "polars",
        "scipy",
        "scikit-learn",
        "xgboost",
        "shap",
        "matplotlib",
        "linearmodels",
        "pyarrow",
    )
    metadata = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "packages": {name: version(name) for name in packages},
        "panel_sha256": PANEL_SHA256,
        "lock_sha256": hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
    }
    (run / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return compare_results(ROOT, run)


if __name__ == "__main__":
    raise SystemExit(main())
