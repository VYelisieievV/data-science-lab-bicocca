# Interactive study

The page presents the published estimates for [*Populism and Corruption*](../output/pdf/Populism_and_Corruption.pdf).
It builds locally with the Python standard library and runs without a backend, cookies,
analytics or third-party scripts. The source tables are aggregate estimates. The site
does not serve country-level data or require access to DuckDB.

## Build and preview

From the repository root, run

```bash
python demo/build.py
python -m http.server 8743 --bind 127.0.0.1 --directory build/study
```

Open [the local preview](http://127.0.0.1:8743/). Each build writes a complete
static site to `build/study/`. Only that output directory is suitable for deployment.
The `_headers` file sets browser policies on Cloudflare. The local Python server does
not apply those policies.

The social preview uses `social-preview.png` (1200 × 630). When moving the site,
update the canonical and Open Graph URLs in `index.html` together.

## Data and checks

The comparison chart uses the [between and within estimates](../docs/tables/association/table2_between_vs_within.csv)
and the [four fixed-effects models](../docs/tables/association/table1_twfe_grid.csv).
The direction selector uses the two-lag Granger rows in the
[joint tests](../docs/tables/decomposition/table4_direction_joint_tests.csv).
The institutional comparison uses standardised coefficients from
[model M3](../docs/tables/decomposition/table2_twfe_m3.csv) for the available and common samples.

The interface displays the archived estimates and intervals. It does not refit a
model when a control changes. See the [reproduction guide](../docs/reproduction.md)
for the full analysis and its limitations. The report links to the 20-page portfolio edition on the default branch. The tables
and reproduction guide link to the study revision used for the estimates. Review the
links, text and chart scales if the reference tables change.

```bash
uv run --locked --extra dev pytest -q tests/test_study.py
```

For manual checks, tab through the navigation and chart rows, activate controls with
Enter or Space, and use Escape to close the mobile menu. Check the tables with scripts
disabled. Each chart then appears with all comparison panels visible. At narrow widths,
table regions can be focused and scrolled horizontally.

## Credits

The research is by Irida Pajenga, Simone Ragusini, Vladyslav Yelisieiev and Edoardo Zero.
The illustration uses original SVG artwork. The Latin variable fonts are self-hosted
with their SIL Open Font License files. The files came from Fontsource packages
`@fontsource-variable/dm-sans` 6.0.0 and `@fontsource-variable/source-serif-4` 6.0.1.

- [DM Sans license](fonts/dm-sans-OFL.txt)
- [Source Serif 4 license](fonts/source-serif-4-OFL.txt)
