# Populism & Corruption

**Does political corruption rise when more populist parties govern?** Across 96 countries
from 1970 to 2019, we found no consistent evidence of an increase. The answer depends
on which institutions we examine and whether we compare different countries or follow
the same country over time.

**[Explore the interactive study](https://simone-ragusini.trail-seahorse.workers.dev/en/projects/data-science-lab)** ·
[Read the 20-page report (PDF)](output/pdf/Populism_and_Corruption.pdf)

![Within countries, the judicial estimate is negative. The 95% confidence intervals for the executive, public sector and legislature all include zero.](docs/figures/portfolio/institutions.svg)

Each dot shows the estimated association with governing-party populism. The lines show
95% confidence intervals. The judicial estimate was the only one that remained statistically
significant after adjusting for four comparisons. [View the underlying estimates](docs/tables/decomposition/table2_twfe_m3.csv).

## Three findings

1. **The comparison changes the picture.** The estimated association was positive between
   countries and negative within countries. Both [unadjusted intervals](docs/tables/association/table2_between_vs_within.csv)
   included zero. Adding income and electoral democracy produced a small negative
   [estimate](docs/tables/association/table1_twfe_grid.csv) that weakened when we accounted
   for the previous year’s corruption.
2. **Timing matters.** We found no clear evidence that one measure helped predict the other
   over the following two years for the [overall index](docs/tables/causal-direction/table2_granger.csv).
   A signal for legislative corruption weakened when we examined changes from year to year
   or restricted the sample to election years.
3. **The judiciary stood out.** The standardised judicial estimate was −0.173
   (95% interval −0.284 to −0.063). It remained negative when all four institutions
   used the [same set of country-years](docs/tables/decomposition/table2_twfe_m3.csv).

## Data and methods

We combined expert assessments of governing parties from [V-Party v2](https://doi.org/10.23696/vpartydsv2)
with annual measures of corruption from [V-Dem v16](https://doi.org/10.23696/vdemds26).
The panel contains **3,965 country-years**. The main model uses 3,940 observations from
95 countries with complete controls.

| Question | How we examined it |
| --- | --- |
| Do the measures move together? | [Country and year fixed effects](notebooks/03_association.ipynb) account for stable differences between countries and shared shocks. |
| Which measure changes first? | [Lagged models and robustness checks](notebooks/04_causal_direction.ipynb) examine both directions. |
| Does the pattern differ by institution? | [Four institutional measures](notebooks/05_corruption_decomposition.ipynb) allow for multiple comparisons and differences in coverage. |

**These findings do not establish causality.** Both datasets rely on expert judgements.
Carrying election scores forward can hide changes between elections, and unmeasured
events can influence both politics and corruption.

## Reproduce the results

With [uv](https://docs.astral.sh/uv/) installed, run these commands from the repository root.

```bash
uv run --locked --python 3.13.12 python scripts/reproduce.py
uv run --locked --extra dev pytest -q
```

The first command verifies the bundled panel and writes a new run under
`build/reproductions/`. It requires no raw data download. In the reference runs,
27 of 28 tables matched the academic results within tolerance. The only flagged cell
was the baseline XGBoost prediction score. The [reproduction guide](docs/reproduction.md)
documents the difference and the full rebuild from source data.

[Run the interactive study locally](demo/README.md) · [Technical guide](docs/technical-guide.md) ·
[View automated checks](https://github.com/VYelisieievV/data-science-lab-bicocca/actions/workflows/python.yml)

## Authors and materials

Irida Pajenga, Simone Ragusini, Vladyslav Yelisieiev and Edoardo Zero completed this
Data Science Laboratory project at the University of Milan-Bicocca in 2025–2026.

The portfolio edition preserves the study, references and AI declaration from the
academic report. It replaces the cover and omits student identifiers and contact details.
The interactive study and the automated reproduction workflow were added after the project.

The repository has no project-wide licence. See the [data sources and reuse notes](docs/reproduction.md#versions-and-integrity)
and the [font licences](demo/README.md#credits).
