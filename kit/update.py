"""Bringing a newer version of the kit into the church's folder: `uv run kit update`.

The kit's new version is merged in with git, here on this machine, so the church's copy
keeps the kit's history and the next update merges from this one. Where a file was
changed on both sides, it is settled by whose it is (docs/updating.md, "Whose files are
whose"): the church's stays the church's, and the project's takes the project's. Nothing
is sent: the church's own way of saving sends the merge, with whatever the update asks
the church to change, as one saved change (`uv run kit save`).
"""

from __future__ import annotations

import subprocess
from pathlib import PurePosixPath

from . import ROOT

UPSTREAM = "https://github.com/solafide-dev/church-kit.git"
CHURCH_FOLDERS = ("config", "data", "resources", "branding", "custom", "agent")


def whose(path: str) -> str:
    """"church" or "kit": who a file in the church's folder belongs to."""
    parts = PurePosixPath(path).parts
    if not parts:
        return "kit"
    if path == "church.toml":
        return "church"
    if parts[0] in CHURCH_FOLDERS:
        return "kit" if len(parts) == 2 and parts[1] == "README.md" else "church"
    if parts[0] == "flows":
        return "kit" if len(parts) > 2 and parts[1] == "examples" else "church"
    if parts[:2] == (".github", "workflows"):
        return "kit" if parts[-1] == "site.yml" else "church"
    return "kit"


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and done.returncode != 0:
        raise SystemExit(f"git {args[0]} failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return done


def upstream() -> str:
    """Where the kit's new versions come from: the setting `upstream` in
    config/github.toml, or the kit's own repository."""
    from . import providers

    try:
        named = providers.settings_for(providers.get("github")).get("upstream")
    except Exception:  # a church with no GitHub provider still updates from the kit
        named = ""
    return str(named or UPSTREAM)


def update(branch: str = "main", log=print) -> dict:
    """Merge the kit's newest version into this folder. Returns {"merged": bool,
    "settled": {path: whose}}. Changes nothing when the folder already has it."""
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise SystemExit("This folder has changes that are not saved yet. Save them first (`uv run kit save \"...\"`), so "
                         "that the update arrives by itself and nothing of the church's is mixed into the merge.")
    source = upstream()
    log(f"fetching the kit from {source}")
    git("fetch", "--quiet", source, branch)
    if git("merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD", check=False).returncode == 0:
        log("this folder already has the kit's newest version")
        return {"merged": False, "settled": {}}
    done = git("merge", "--no-edit", "--no-ff", "-m", "Take in the kit's newest version", "FETCH_HEAD", check=False)
    settled: dict[str, str] = {}
    if done.returncode != 0:
        conflicted = [p for p in git("diff", "--name-only", "--diff-filter=U").stdout.splitlines() if p]
        if not conflicted:
            git("merge", "--abort", check=False)
            raise SystemExit(f"git could not merge the kit: {(done.stderr or done.stdout).strip()[-400:]}")
        for path in conflicted:
            side = whose(path)
            took = git("checkout", "--ours" if side == "church" else "--theirs", "--", path, check=False)
            if took.returncode != 0:  # removed on one side: keep what that side has
                gone = git("rm", "--quiet", "--", path, check=False)
                if gone.returncode != 0:
                    git("merge", "--abort", check=False)
                    raise SystemExit(f"{path} could not be settled ({took.stderr.strip()[-200:]}). Nothing was merged. "
                                     "Merge by hand as docs/updating.md says.")
            else:
                git("add", "--", path)
            settled[path] = side
        git("commit", "--no-edit", "--quiet")
    log("merged" + (f"; settled by whose each file is: " + ", ".join(f"{p} ({s}'s)" for p, s in settled.items()) if settled else ""))
    return {"merged": True, "settled": settled}
