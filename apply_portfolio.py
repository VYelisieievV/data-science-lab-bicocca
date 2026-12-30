"""Owner setup for Populism & Corruption. See PORTFOLIO_SETUP.md before applying."""

import argparse
import hashlib
import json
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlencode

OWNER = "VYelisieievV"
REPO_ID = 1271332275
OLD = "data-science-lab-bicocca"
NEW = "populism-corruption"
SITE = "https://simone-ragusini.trail-seahorse.workers.dev/en/projects/data-science-lab"
DESCRIPTION = (
    "Interactive study of populism and political corruption across 96 countries, "
    "combining panel econometrics, predictive modelling and data visualisation."
)
TOPICS = (
    "python data-science political-science econometrics panel-data fixed-effects "
    "granger-causality data-visualization duckdb v-dem populism corruption"
).split()
PREVIEW = "docs/figures/portfolio/social-preview.png"
DIGEST = "a836ba84d729c2a55e64d153b5f1eb4e4e2a7f83cbe3d4b4fcaf8ccbdd53fde7"
WORKFLOW = "python.yml"
ROOT = Path(__file__).resolve().parent
OLD_DESCRIPTION = ""
OLD_TOPICS = set()


def api(path, method="GET", body=None, *, optional=False):
    """Use only the active github.com session. Never read or print credentials."""
    args = ["gh", "api", "--hostname", "github.com", "--method", method, path]
    if body is not None:
        args += ["--input", "-"]
    result = subprocess.run(
        args,
        input=json.dumps(body).encode() if body is not None else None,
        capture_output=True,
        timeout=45,
    )
    if result.returncode:
        error = result.stderr.decode(errors="replace").strip()
        if optional and method == "GET" and "HTTP 404" in error:
            return None
        raise RuntimeError(error or "GitHub CLI failed")
    return json.loads(result.stdout)


def current():
    for name in (NEW, OLD):
        repo = api(f"repos/{OWNER}/{name}", optional=True)
        if repo is None:
            continue
        if (
            repo["id"] != REPO_ID
            or repo["full_name"] != f"{OWNER}/{name}"
            or repo["default_branch"] != "main"
            or repo["archived"]
            or repo["private"]
        ):
            raise RuntimeError("Unexpected repository or name conflict. Review the project.")
        return repo
    raise RuntimeError("Project unavailable. Check your GitHub CLI login.")


def plan(repo):
    if (repo["description"] or "").strip() not in ("", OLD_DESCRIPTION, DESCRIPTION):
        raise RuntimeError("Description changed. Check the current wording.")
    if repo["homepage"] not in (None, "", SITE):
        raise RuntimeError("Website changed. Check the current URL.")
    if set(repo["topics"]) not in (OLD_TOPICS, set(TOPICS)):
        raise RuntimeError("Topics changed. Review them before replacing anything.")
    desired = {"name": NEW, "description": DESCRIPTION, "homepage": SITE}
    return {k: v for k, v in desired.items() if repo[k] != v}


def head(path, branch):
    return api(f"{path}/git/ref/heads/{branch}")["object"]["sha"]


def check_ci(path, branch, sha):
    query = urlencode({"event": "push", "branch": branch, "head_sha": sha, "per_page": 1})
    runs = api(f"{path}/actions/workflows/{WORKFLOW}/runs?{query}")["workflow_runs"]
    if not runs:
        return False
    run = runs[0]
    if run["head_sha"] != sha or run["head_branch"] != branch or run["event"] != "push":
        raise RuntimeError("Unexpected workflow revision.")
    print("CI:", run["html_url"], run["status"], run["conclusion"])
    if run["status"] != "completed":
        return False
    if run["conclusion"] != "success":
        raise RuntimeError("CI did not pass. Inspect the run before continuing.")
    return True


def checkout():
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=10
    ).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, timeout=10):
        raise RuntimeError("Use a clean checkout. Preserve any local work.")
    preview = ROOT / PREVIEW
    if hashlib.sha256(preview.read_bytes()).hexdigest() != DIGEST:
        raise RuntimeError("Unexpected preview. Review the image before continuing.")
    return commit


def published_revision(path, local):
    """Allow the standalone setup branch only if the published study is identical."""
    main = head(path, "main")
    if main == local:
        return main
    if head(path, "feature/portfolio-setup") != local:
        raise RuntimeError("Check out main or the current setup branch.")
    diff = api(f"{path}/compare/{main}...{local}")
    expected = {"apply_portfolio.py", "PORTFOLIO_SETUP.md", "tests/test_apply_portfolio.py"}
    if (
        diff["status"] != "ahead"
        or diff["behind_by"] != 0
        or {f["filename"] for f in diff["files"]} != expected
        or any(f["status"] != "added" for f in diff["files"])
    ):
        raise RuntimeError("The study differs from main. Review both branches.")
    print("Setup files only. Checking CI on the published study:", main)
    return main


def run(apply=False):
    user = api("user")["login"]
    repo = current()
    path = "repos/" + repo["full_name"]
    if apply and (user != OWNER or not repo["permissions"].get("admin")):
        raise RuntimeError("Apply requires the owner's authenticated GitHub CLI account.")
    local = checkout()
    sha = published_revision(path, local)
    changes = plan(repo)
    print("Account:", user, "Project:", path, "Setup revision:", local)
    print("Proposed settings:", json.dumps(changes, indent=2))
    print("Current topics:", ", ".join(sorted(repo["topics"])))
    print("Target topics:", ", ".join(TOPICS))
    if not check_ci(path, "main", sha):
        raise RuntimeError("Wait for main CI, then rerun the same command.")
    if not apply:
        print("Dry run complete. No changes.")
        return

    latest = current()
    if latest["full_name"] != repo["full_name"] or published_revision(path, local) != sha:
        raise RuntimeError("Repository changed during setup.")
    changes = plan(latest)
    if set(latest["topics"]) != set(TOPICS):
        api(f"{path}/topics", "PUT", {"names": TOPICS})
    if changes:
        api(path, "PATCH", changes)
    final = current()
    if plan(final) or set(final["topics"]) != set(TOPICS):
        raise RuntimeError("Settings differ after update. Review the project.")
    final_path = "repos/" + final["full_name"]
    if head(final_path, "main") != sha or not check_ci(final_path, "main", sha):
        raise RuntimeError("Verify the final main branch and workflow.")
    print("Verified:", final["html_url"], SITE)
    settings = final["html_url"] + "/settings"
    print("Finish in Settings > Social preview > Edit. Select:", ROOT / PREVIEW)
    print("Settings:", settings)
    try:
        webbrowser.open(settings)
    except (OSError, webbrowser.Error):
        print("Open the settings URL manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Apply the owner's approved plan")
    args = parser.parse_args()
    try:
        run(args.apply)
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f"Stopped: {exc}\nCheck the project before retrying. Completed steps persist.")
