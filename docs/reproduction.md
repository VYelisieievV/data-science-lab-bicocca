# Reproducing the populism and corruption study

Use Python 3.13.12 and [uv](https://docs.astral.sh/uv/) from the repository root.
Both commands run on CPU and create a fresh directory under `build/reproductions/`.
They leave the academic tables, figures, notebooks, PDF and published panel intact.
The first run needs internet access to install the locked packages.

## Start with the published panel

```bash
uv run --locked --python 3.13.12 python scripts/reproduce.py
```

This checks the published Parquet's SHA-256, fits the models, runs the code
cells of notebook 04, generates figures and compares results with the archived
tables and notebook 03. See the [output guide](technical-guide.md#reproduce-the-analysis-from-the-published-panel).
No raw data download is needed for this route.

## Start with the two source datasets

1. Download [vdem.RData from the V-Dem Institute](https://github.com/vdeminstitute/vdemdata/blob/f4dd26922e658442524dfd954bf14f7ebe622d5d/data/vdem.RData)
   using **Download raw file**. Save it one directory above the repository.
   The [V-Party CSV](../data/raw/V-Party/V-Dem-CPD-Party-V2.csv) is already included.
2. Run the command below. Replace `../vdem.RData` with the path to the downloaded
   file if needed. Allow space for a temporary CSV of about 406 MB, a DuckDB
   file of about 130 MB, the environment and the outputs. The conversion reads
   the full 28,092 × 4,618 data frame into memory.
3. Open the directory printed after `Output`. Check `environment.json` for the
   actual input and panel hashes, versions and log rounding count. Inspect
   `data/processed/` for the rebuilt Parquet and its first 100 rows, and
   `sensitivity.csv` for the six additional estimates with 95% confidence
   intervals and p-values.

```bash
uv run --locked --extra sources --python 3.13.12 python scripts/reproduce.py --from-sources ../vdem.RData
```

The optional `sources` extra installs the R data reader. Neither Docker nor an
R installation is required. The run verifies both source files before decoding
them, converts the V-Dem data frame to CSV, runs [the existing DuckDB import](../docker/duckdb/init.sql)
with temporary paths, then calls [the preprocessing script](../src/preprocessing.py).
The local database and intermediate CSV are discarded after the run. The script
implements notebook 02 and checks the final sensitivity tables from notebook 03.
The exploratory notebook and the PDF build are outside these commands.

### Versions and integrity

| Input | SHA-256 |
|---|---|
| [V-Dem Country-Year Full+Others v16](https://doi.org/10.23696/vdemds26), R file | `39b412d39a061c18f20c98e4ad4d6355b05a0441df31be4ee9aec420dc3d95ea` |
| [V-Party Country-Party-Date v2](https://doi.org/10.23696/vpartydsv2), CSV | `fc1abc47d97519462c046d7bb3d6dc41946f5325939c13b2ce82799d2c55bea8` |
| [Published panel](../data/processed/panel_populism_corruption.parquet) | `f68ea3bbf624e93dec52399d885163858a49fb9efb03d198f00a71ab33c38410` |

The historical V-Dem CSV was unavailable for a byte comparison. The verified
input is the official v16 R file. The CSV hash in the run metadata identifies
the local conversion. The [V-Dem FAQ](https://v-dem.net/about/faq/) describes
attribution and share-alike conditions. Check the [V-Party terms](https://www.v-dem.net/data/v-party-dataset/)
and the terms for third-party indicators separately before redistributing data.

If a hash fails, check the release, file format and local changes. Keep the
published Parquet in place for both commands. For independent exploration,
write preprocessing output to `build/preprocessing` as shown in the
[notebook workflow](technical-guide.md#notebook-and-preprocessing-workflow).

### What the checks establish

The senior-government filter selects 1,628 party records. Requiring more than
three coders for each populism component leaves 953 records across 96 countries.
The script aggregates them to 945 country-election years, using vote weights
and a simple mean when weights are unavailable or sum to zero. It carries the
latest observation forward within each country, adding 3,020 annual records.
The inner join with V-Dem preserves all 3,965 country-years from 1970 to 2019.

The rebuilt panel must have the same 31 columns in the same order, matching
types, row order, keys, missing values, lags and leads. Every value must match
exactly except `log_gdppc`. With the same GDP input, the log can differ by one
adjacent float64 value at most, both from the published log and from an
independent scalar calculation. This accounts for platform rounding. A larger
difference stops the workflow before model fitting.

| Check | Expected | Linux x86-64 (WSL2) | Windows x86-64 |
|---|---|---|---|
| Differences among 122,915 panel cells | Only log rounding | 3 | 1 |
| Sensitivity estimates at notebook precision | 6 with 3,940 rows each | 6 passed | 6 passed |
| Rebuilt vs published input on the same system | 3,097 numbers in 28 tables within 1e-10 | Max absolute change 1.28e-13 | Max absolute change 4.44e-14 |
| Historical tables vs either run | Review any differences | 27 match, 1 review | 27 match, 1 review |
| Base / tuned XGBoost R² | Saved notebook 0.453 / 0.509 | 0.454481 / 0.510554 | 0.455848 / 0.501382 |

These are reference runs with Python 3.13.12, seed 0 and two XGBoost threads.
The cross-run comparison was performed separately. Each command compares its
own output against the academic record. The sole table cell marked `REVIEW`
is the base XGBoost R². Additional predictive metrics, including tuning and
SHAP, appear in `metrics.csv`. The two input paths gave identical predictions
and 25 pixel-identical images on each system. Sampling can produce different
predictions across platforms even with fixed country folds and seed.

### Interpreting the estimates

The [between-country estimate](tables/association/table2_between_vs_within.csv)
is positive (+0.2255, p = 0.127). The [within-country M3 estimate](tables/association/table1_twfe_grid.csv)
is negative (−0.0638, 95% CI −0.123 to −0.004, p = 0.0358) with country and
year effects, GDP and electoral democracy. Changing the controls to GDP, rule
of law and regime gives −0.0265 (p = 0.258). The sign persists across the six
sensitivity fits, but statistical significance depends on the specification.

The [two-lag tests](tables/causal-direction/table2_granger.csv) for the composite
index give p = 0.686 and 0.241 in the two directions. For the four individual
dimensions, consult the [multiple-testing adjusted q-values](tables/decomposition/table12_cross_dimension_summary.csv).
The judicial association survives adjustment (q = 0.0087). Neither a panel
association nor temporal predictive power establishes causality.
