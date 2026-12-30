# Populism & Corruption · owner setup

This guide is for **VYelisieievV**. Use a clean checkout of
`VYelisieievV/data-science-lab-bicocca` on `feature/portfolio-setup`.
This standalone branch adds only the setup script, this guide and the tests.
There is no need to merge it. If these files have since landed on main,
use a clean checkout of main instead.
Python 3.9 or later, Git and GitHub CLI signed in to github.com are sufficient.
The [script](apply_portfolio.py) needs no training data or Python packages.

## One request for Codex

After reading the plan, the repository owner can give Codex this instruction:

> Follow PORTFOLIO_SETUP.md. Review the script and run the read-only checks.
> Apply the listed settings if the checks pass.
> Use the supplied image for Social preview.
> Verify the public result and report anything left for me to do.

Reading this guide alone does not grant permission to apply changes. If asked
only to review, stop after the dry run. Never request tokens or account passwords.

## What changes

- Rename `data-science-lab-bicocca` to **populism-corruption**.
- Set the website to [the interactive project](https://simone-ragusini.trail-seahorse.workers.dev/en/projects/data-science-lab).
- Use this description — Interactive study of populism and political corruption across 96 countries, combining panel econometrics, predictive modelling and data visualisation.
- Set exactly these 12 topics — `python`, `data-science`, `political-science`, `econometrics`, `panel-data`, `fixed-effects`, `granger-causality`, `data-visualization`, `duckdb`, `v-dem`, `populism`, `corruption`.
- Set the [approved social preview](docs/figures/portfolio/social-preview.png) in GitHub Settings.

Keep licensing, visibility, permissions, protection rules, deployments, local
remotes, personal profiles and external posts unchanged. Do not delete branches,
close pull requests manually or publish additional commits.

## 1. Review in the repository root

Check the owner, repository ID **1271332275**, branch, working tree and revision.
If a checkout has unrelated changes, preserve them and use a separate clean checkout.
If authentication is missing, let the owner sign in using GitHub CLI.

```sh
gh auth status --hostname github.com
git status --short --branch
git rev-parse HEAD
python apply_portfolio.py
```

Read the script, inspect the preview and compare the planned values above.
The dry run checks the remote identity, existing settings, image digest, local
revision and the GitHub Actions push run for the published main revision.
GitHub Actions only runs on main pushes and pull requests in this project.
On the setup branch, the script checks that the only differences from main
are the three added setup files. If the project environment is installed,
run `python -m pytest -q tests/test_apply_portfolio.py` locally. Review the printed
workflow link and both Python jobs. Wait if the workflow is still running.

## 2. Apply only as the owner

```sh
python apply_portfolio.py --apply
```

The script only updates repository settings. It does not write to Git branches.

The updates are separate API requests. A failed operation may leave earlier
steps in place. Inspect the live state, rerun the dry run and retry the approved
command only when the original conditions still hold. If the name is taken or
an unexpected value is present, ask the owner before changing the plan.
Do not reset history, roll back other work or pick a different name automatically.

## 3. Social preview and verification

1. Open Settings → General → Social preview on the renamed repository.
   The script prints the settings URL and absolute PNG path and tries to open
   the page. With an authorized browser session, choose Edit → Upload an image
   and select `docs/figures/portfolio/social-preview.png` (1280 × 640). If already correct, leave it.
   If interactive upload is unavailable, give the owner the path and URL.
2. Reload Settings and visually compare the saved preview with the approved PNG.
   Check the repository as a visitor. Verify the exact name, description, website,
   topics, README images and first two links. Open the interactive project and
   check the link back to GitHub. Verify the old repository URL still redirects.
3. Check the latest main revision and green Actions run. Report the new URL,
   main SHA, workflow URL, preview status and any remaining redirects.
   Flag old absolute links for a separate follow-up, including
   `README.md`, `demo/build.py`, `demo/index.html` and `tests/test_study.py`.
   Leave the portfolio deployment and social profiles to their maintainers.
