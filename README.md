# Data Science Lab: Populism and Corruption

Data Science Lab project for Bicocca semester 2, analysing whether populist
party power is associated with political corruption using the **V-Dem** and
**V-Party** datasets.

<p align="center">
  <img
    src="https://www.shutterstock.com/image-vector/illustration-businessman-hands-giving-taking-600nw-2480386373.jpg"
    alt="Illustration of money changing hands"
    width="360"
    height="220"
  />
  <img
    src="https://c.files.bbci.co.uk/132DF/production/_100295587_thepopulists2.jpg"
    alt="Illustration about populism"
    width="360"
    height="220"
  />
</p>

## Research Question

Do countries governed by populist parties exhibit higher political corruption,
which dimension of corruption is most affected, and in which direction does the
relationship run over time?

The core challenge is causal direction. Two competing stories are plausible:

- Populists cause corruption by capturing institutions and weakening oversight
  once in power.
- Corruption causes populism when voters back anti-elite parties in response to
  corrupt establishments.

Relevant stakeholders include anti-corruption agencies, election watchdogs, and
voters evaluating populist candidates' anti-establishment claims.

## Data

The project uses native V-Dem and V-Party variables:

| Role | Variable(s) | Notes |
|------|-------------|-------|
| Predictor | V-Party `v2xpa_popul` | Aggregated to country-year as governing-party or weighted parliamentary populism score |
| Outcome | V-Dem `v2x_corr` | Main political corruption index |
| Sub-outcomes | `v2x_execorr`, `v2lgcrrpt`, `v2jucorrdc`, `v2x_pubcorr` | Executive, legislative, judicial, and public-sector corruption |
| Regression controls | `log_gdppc`, `v2x_polyarchy` | The two controls that actually enter the FE models (GDP, electoral democracy) |
| Other columns (not estimated controls) | `e_regiongeo`, `e_pop` | Region (time-invariant → absorbed by country FE; used only to stratify CV folds) and population (descriptive; not in the reported models) |
| Join keys | `country_id`, `year` | V-Party country-year panel joined to V-Dem country-year data |

The repository includes the processed panel and the **V-Party v2** CSV.
For a [verified rebuild from the sources](docs/reproduction.md), supply the
official **V-Dem v16** R file. The command creates a temporary DuckDB database
and checks the resulting panel before fitting any models.

The following examples use a persistent database for interactive notebook work.
For that workflow, supply the V-Dem v16 Full+Others CSV and follow the Docker
instructions below.

```python
import duckdb
import polars as pl

con = duckdb.connect("data/duckdb/vdem.duckdb", read_only=True)

vdem = pl.read_database(
    "SELECT * FROM raw.vdem_country_year",
    con,
)
vparty = pl.read_database(
    "SELECT * FROM raw.vparty_country_party_date",
    con,
)
```

Keep new downloads and generated databases local. The V-Party CSV and reference
PDFs are tracked. After loading the datasets, report the actual analysis
window from the downloaded releases rather than assuming a fixed end year:

```python
pl.read_database("SELECT * FROM meta.analysis_window", con)
```

### DuckDB

The two raw CSVs can also be loaded into a local DuckDB database through Docker.
The setup uses the official `duckdb/duckdb:1.5.4` image. The generated database
lives at `data/duckdb/vdem.duckdb` and is ignored by git.

Expected local CSV paths:

- `data/raw/V-Dem/V-Dem-CY-Full+Others-v16.csv`
- `data/raw/V-Party/V-Dem-CPD-Party-V2.csv`

Import the CSVs into DuckDB and open a DuckDB shell:

```bash
docker compose run --rm duckdb
```

This command uses the default Compose command:

```bash
/duckdb /data/duckdb/vdem.duckdb -init /duckdb-init/init.sql
```

`docker/duckdb/init.sql` recreates the raw tables from the CSVs every time this
command runs.

The import recreates these tables:

- `raw.vdem_country_year`
- `raw.vparty_country_party_date`

Useful checks inside the DuckDB shell:

```sql
SELECT * FROM meta.import_summary;
SELECT * FROM meta.analysis_window;
```

Import the CSVs and run a SQL query directly from the terminal:

```bash
docker compose run --rm duckdb /data/duckdb/vdem.duckdb \
  -init /duckdb-init/init.sql \
  -c "SELECT * FROM meta.import_summary;"
```

Run a SQL query against the existing database without rerunning the import:

```bash
docker compose run --rm duckdb /data/duckdb/vdem.duckdb \
  -c "SELECT * FROM meta.import_summary;"
```

Open the existing database without rerunning the import:

```bash
docker compose run --rm duckdb /data/duckdb/vdem.duckdb
```

## Methodology

1. Build the country-year panel and aggregate party-level populism to the
   country level.
2. Explore cross-sectional correlations between populism and corruption.
3. Estimate panel regressions with country and year fixed effects.
4. Use lead-lag / Granger-style checks to probe directionality.
5. Decompose corruption by subtype to identify which dimension moves most.

### Notebook and preprocessing workflow

Run the work in this order:

1. `notebooks/01_eda_populism_corruption.ipynb` explores coverage, distributions,
   descriptive group differences, and five country case studies. Its broader samples
   are for EDA and are not the final regression sample.
2. `notebooks/02_preprocessing.ipynb` documents the decisions used to construct the
   strict regression-ready panel.
3. `src/preprocessing.py` reproduces notebook 02 as a deterministic script without
   changing either notebook.

To inspect preprocessing alone after a manual DuckDB import, write to a separate
directory so the published panel stays intact:

```bash
uv run --locked python src/preprocessing.py --output-dir build/preprocessing
```

Alternative input and output locations can be supplied explicitly:

```bash
uv run --locked python src/preprocessing.py \
  --db-path data/duckdb/vdem.duckdb \
  --output-dir build/preprocessing
```

The current strict output is `data/processed/panel_populism_corruption.parquet`:
**3,965 country-year rows, 96 countries, 1970–2019, and 31 columns** (the two
orientation-harmonised sub-measures `v2lgcrrpt_01` / `v2jucorrdc_01` were added for the
per-sphere decomposition). The script also writes `panel_preview.csv` in the output directory,
containing the first 100 rows.

The coverage reduction is intentional. Before the coder-count filter there are 1,628
eligible senior-governing-party observations across 163 countries. Requiring more than
three coders for both components of the populism index leaves 953 observations across
96 countries. This trades geographic coverage for more reliable expert-coded inputs;
the resulting 96-country panel is the primary modeling sample.

The processed schema is:

| Columns | Purpose |
|---|---|
| `country_id`, `year`, `country_name` | Country-year identifiers |
| `party_names`, `n_senior_gov_parties`, `is_election_year`, `years_since_last_election` | Governing-party and forward-fill context |
| `populism_governing` | Continuous primary treatment |
| `v2x_corr`, `v2x_execorr`, `v2x_pubcorr`, `v2lgcrrpt`, `v2jucorrdc`, `v2lgcrrpt_01`, `v2jucorrdc_01` | Composite and dimensional corruption outcomes (the `_01` pair is orientation-harmonised for the decomposition) |
| `log_gdppc`, `v2x_polyarchy` | The two controls that enter the FE regressions |
| `e_gdppc`, `e_regiongeo`, `e_pop` | Descriptive / CV-stratification columns — **not** estimated controls (region is absorbed by country FE; population is unused in the models) |
| `populism_governing_lag{1,2,3,5}`, `v2x_corr_lag{1,2,3,5}` | Historical values for panel models |
| `populism_governing_lead{1,2,3}` | Future treatment values for reverse-direction checks |

See notebook 02's data dictionary for the complete column-level descriptions.

Direction matters when interpreting the outcomes: `v2x_corr`, `v2x_execorr`, and
`v2x_pubcorr` increase with corruption, while the plain latent `v2lgcrrpt` and
`v2jucorrdc` estimates increase with cleanliness. A negative coefficient for the latter
two therefore corresponds to more corruption.

## Analysis Notes

- `v2x_corr` runs from cleaner to more corrupt. A positive coefficient on
  populism means higher estimated corruption, not better integrity.
- V-Party is party-level and election-dated, while V-Dem is country-year. The
  party-to-country aggregation choice is substantive: governing party,
  seat-share weighted mean, vote-share weighted mean, or maximum/populist
  presence answer slightly different questions.
- For expert-coded C-type variables, use the plain point estimate for the main
  regression and keep `_codelow`, `_codehigh`, or `_sd` variants for uncertainty
  checks.
- Filter low-coder expert estimates where possible. V-Dem guidance is to
  discard cells with `_nr <= 3` before aggregation.
- Cite the exact V-Dem and V-Party releases used. Scores are recomputed between
  releases, so absolute values should not be compared across versions.

## Limitations

- Both variables are expert-coded, so shared expert-coding bias is possible.
- V-Dem and V-Party releases can have different temporal coverage; the merged
  analytical window should be defined by the loaded data after the join.
- Governing-party aggregation is a judgment call, especially in coalition
  governments.
- Fixed effects help with confounding, but the design is not a true experiment.

## Setup

### 1. Install uv

`uv` is the package manager this project uses. It also manages the Python interpreter,
so you don't need to install Python separately.

**macOS / Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Restart your terminal after installing so `uv` is on your `PATH`.

### 2. Install dependencies

Python 3.12 and 3.13 are supported. From the repository root:

```bash
uv sync --locked --extra dev
uv run --locked --extra dev pytest -q
```

The development environment includes the model, plotting and test dependencies.
For notebooks, install the additional Jupyter and Seaborn tools:

```bash
uv sync --locked --all-extras
uv run --locked --all-extras jupyter lab
```

### 3. Reproduce the analysis from the published panel

From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv run --locked --python 3.13.12 python scripts/reproduce.py
```

This CPU workflow needs no account, Docker, Jupyter server or raw data.
The first run downloads the locked packages. Allow a few minutes for installation
and the nested XGBoost search. Linux x86-64 is the reference platform.

The command verifies the panel checksum, then runs the association models,
the Python cells of [notebook 04](notebooks/04_causal_direction.ipynb) in order,
the decomposition and the report image generator in an empty workspace.
It uses only the code and the 3,965-row panel as inputs. Historical results
are read separately for comparison. Each run gets a new directory in
`build/reproductions/` and leaves the published files intact.

| Output | Contents |
|---|---|
| `tables.csv` | Row counts, numeric cell counts, largest absolute differences and status for all 28 tables |
| `comparison.csv`, `differences.csv` | Every cell side by side and the subset requiring attention. Data rows start at 1 |
| `metrics.csv` | Predictive scores and SHAP values compared with the saved [notebook 03](notebooks/03_association.ipynb) outputs |
| `prediction.json` | Held-out countries, inner validation groups, selected parameters and scores for each fold |
| `environment.json` | Platform, interpreter, package versions and hashes of the panel and lock file |
| `docs/tables/`, `docs/figures/`, `report/images/` | 28 CSV and Markdown table pairs, 15 analysis figures and 10 report images |

**Reading the comparison.** `MATCH` requires the same labels, row order and missing
values. Numeric cells use absolute and relative tolerances of 1e-10. The extra
notebook metrics use their original displayed precision. `REVIEW` flags prediction
differences for inspection and lets the run finish. A missing output, inconsistent
folds, a changed input checksum or any other table discrepancy fails the run.
Image checks cover presence and file integrity. The PDF is not rebuilt.

The saved XGBoost out-of-fold R² values were 0.453 before tuning and 0.509 after
tuning. With Python 3.13.12 on Linux x86-64, a reference run gave 0.454481 and
0.510554. The five outer folds each hold out 19 countries. The remaining
countries are split into three inner folds to tune the model. The pipeline sorts
by country and year, fixes the seed at 0 and uses two XGBoost threads.
Row and feature subsampling remain at 80%, so scores can vary across platforms.
Predicting across countries and estimating a within-country association answer
different questions. Neither establishes causality.

### Rebuild from the sources and run the same analysis

Follow the [source and verification guide](docs/reproduction.md) to obtain the
pinned V-Dem v16 file. With `vdem.RData` one directory above the repository, run

```bash
uv run --locked --extra sources --python 3.13.12 python scripts/reproduce.py --from-sources ../vdem.RData
```

This also checks the six sensitivity estimates from notebook 03 and saves the
rebuilt panel, preview and `sensitivity.csv` in the new run directory. Both
commands preserve the original data and figures. Running individual generators
or notebooks directly can overwrite published artifacts.

### 4. Dependency audit

Run `uv audit --locked` for the full dependency report. CI shows the
[Pillow ImageMath advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
as a warning only while no fix exists. The analysis uses Matplotlib and does
not call ImageMath. Update Pillow and remove the exception when a fix ships.

### 5. Register the git hooks

```bash
uv run --locked --extra dev pre-commit install
```

Run this once after cloning. It sets up automatic formatting checks on every `git commit`.
You don't need to run it again on future pulls.

The optional agent hooks are separate from Git hooks. Their local audit logs
record timestamps and outcomes only. Machine-specific settings belong in
`.claude/settings.local.json` (see the example alongside it).

---

## Tools

Python stack managed with [`uv`](https://github.com/astral-sh/uv); linting and
formatting with [`ruff`](https://docs.astral.sh/ruff/) via
[`pre-commit`](https://pre-commit.com/); dataframes with
[`polars`](https://pola.rs/).

### uv

`uv` pins exact package versions in `uv.lock` so everyone on the team gets the same
environment. When someone adds or updates a
dependency and pushes the updated lock file, the rest of the team just runs `uv sync`
again to get in sync.

```bash
uv sync --locked --extra dev  # install the development environment
uv run <command>         # run any command inside the project's virtual environment
uv add <package>         # add a new dependency (updates pyproject.toml + uv.lock)
```

### pre-commit + ruff

`pre-commit` runs checks automatically every time you `git commit`. This project
uses it to run `ruff` for linting and formatting. ruff is included in the dev
dependencies, so you don't need to install it separately.

**What happens on commit:**
- ruff checks your code for style issues and import ordering
- if it finds something fixable, it fixes the files in place and the commit is aborted
- you re-stage the fixed files (`git add`) and commit again; it should pass the second time
- if ruff finds something it can't fix, it prints the error and you fix it manually

To run the checks manually across all files without committing:

```bash
uv run --locked --extra dev pre-commit run --all-files
```

### pytest

`pytest` is the test runner. Tests live under `tests/`. Run it through `uv run` so it uses
the project's environment:

```bash
uv run --locked --extra dev pytest            # run all tests
uv run --locked --extra dev pytest -x         # stop on first failure
uv run --locked --extra dev pytest -k name    # run only tests whose name matches a pattern
```

---

## Layout

| Path          | Purpose                                              |
|---------------|------------------------------------------------------|
| `src/`        | Project source code                                  |
| `notebooks/`  | Jupyter notebooks for exploration and analysis       |
| `data/raw/`   | V-Party CSV and reference PDFs. Add the V-Dem CSV locally. |
| `docs/`       | Design notes and documentation                       |
| `docs/internal/` | Historical [report notes](docs/internal/notes_for_report.md) |
| `specs/`      | Feature specs                                         |
| `report/`     | Final report / write-up                              |
| `tests/`      | Test suite                                            |
