"""Send what changed in the church's folder to its repository, without `git push`.

For a machine where git cannot be given the church's token. The changed files go to
GitHub's web address (its Git Data API) as one commit: text, pictures, removals and
renames. git is still used, on this machine only, to see what has changed and to bring
the folder level with GitHub afterwards.

The token is never printed, and never written anywhere by this code.

    uv run python tools/send-to-github/tool.py --check     reads the repository; changes nothing
"""

from __future__ import annotations

import base64
import json
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    from kit import ROOT
except ImportError:  # run as a file: the kit is two folders up
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from kit import ROOT

API = "https://api.github.com"
# Where Muse keeps the code that puts a stored token on a request.
MUSE_HELPER = "/opt/muse/skills/custom-connector-setup/bin"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a token must never follow a redirect to another address
        raise SystemExit("GitHub answered with a redirect, so nothing was sent. Check 'repository' in config/send-to-github.toml.")


def _trust() -> ssl.SSLContext:
    """Which sites' certificates are believed. The list that comes with Python's own
    packages when it is there, because Windows hands Python only the part of its list it
    has used before, and a request then fails now and again."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        raise SystemExit(f"git {args[0]} failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return done.stdout


def repository(settings: dict) -> str:
    """owner/name, from the settings or from the folder's own origin."""
    named = settings.get("repository") or ""
    if not named:
        found = re.search(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?\s*$", git("remote", "get-url", "origin"))
        if not found:
            raise SystemExit("This folder's `origin` is not a GitHub repository. Write repository = \"owner/name\" in config/send-to-github.toml.")
        named = f"{found[1]}/{found[2]}"
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", named):
        raise SystemExit(f"'repository' is {named!r}. It is written owner/name.")
    return named


def authorise(request: urllib.request.Request, settings: dict) -> None:
    """Put the church's token on a request, from wherever this machine keeps it."""
    credential = settings.get("credential") or ""
    if credential:
        sys.path.insert(0, MUSE_HELPER)
        try:
            from dynamic_credentials import add_surrogate_to_request
        except ImportError:
            raise SystemExit(f"'credential' is set to {credential!r}, which is for an agent with a secure store of its own, and this "
                             "machine has none this tool knows. Remove it from config/send-to-github.toml and set GITHUB_TOKEN instead.") from None
        add_surrogate_to_request(request, credential, allowed_hosts=["api.github.com"])
        return
    from kit.settings import secret

    token = secret("GITHUB_TOKEN")
    if not token:
        raise SystemExit("There is no token. Set GITHUB_TOKEN in this machine's environment (docs/publishing.md says how to make one), "
                         "or on Muse name the stored token as 'credential' in config/send-to-github.toml.")
    request.add_header("Authorization", f"Bearer {token}")


def call(settings: dict, method: str, path: str, payload: dict | None = None) -> dict:
    """One request to GitHub about the church's repository."""
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(f"{API}/repos/{repository(settings)}{path}", data=data, method=method)
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    request.add_header("User-Agent", "sermon-kit")
    if data:
        request.add_header("Content-Type", "application/json")
    authorise(request, settings)
    opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=_trust()))
    try:
        for attempt in (1, 2, 3):
            try:
                with opener.open(request, timeout=120) as answer:
                    return json.loads(answer.read().decode() or "{}")
            except urllib.error.HTTPError:
                raise
            except (urllib.error.URLError, TimeoutError):  # the line dropped: nothing was changed, so ask again
                if attempt == 3:
                    raise
                time.sleep(2 * attempt)
    except urllib.error.HTTPError as err:
        said = err.read().decode(errors="replace")[:300]
        hint = {401: " The token was refused: it may have run out, or been made for another repository.",
                403: " The token may not write here: it needs Contents set to read and write for this repository.",
                404: " GitHub does not show this repository to the token: check 'repository', and that the token is for it."}.get(err.code, "")
        raise SystemExit(f"GitHub answered {err.code} to {method} {path}.{hint} {said}") from None
    except (urllib.error.URLError, TimeoutError) as err:
        raise SystemExit(f"GitHub could not be reached ({getattr(err, 'reason', err)}). Nothing was sent.") from None


def changed(paths: list[str]) -> tuple[list[str], list[str]]:
    """The files to send and the files to remove, among the folders that are sent."""
    paths = [p for p in paths if (ROOT / p).exists() or git("ls-files", "--", p).strip()]
    if not paths:
        return [], []
    parts = git("status", "--porcelain", "-z", "--untracked-files=all", "--", *paths).split("\0")
    send, remove = [], []
    while parts:
        entry = parts.pop(0)
        if not entry:
            continue
        status, path = entry[:2], entry[3:]
        if status[0] in "RC" or status[1] in "RC":  # renamed or copied: the old name comes next
            old = parts.pop(0)
            if "R" in status:
                remove.append(old)
        if "D" in status and not (ROOT / path).is_file():
            remove.append(path)
        elif (ROOT / path).is_file():
            send.append(path)
    return sorted(set(send)), sorted(set(remove) - set(send))


def send(settings: dict, message: str, log=print) -> str:
    """Send what changed as one commit. Returns the commit's name, or "" when nothing had
    changed."""
    files, removed = changed(list(settings["paths"]))
    if not files and not removed:
        log("nothing has changed since the last time")
        return ""
    branch = settings.get("branch") or "main"
    there = call(settings, "GET", f"/git/ref/heads/{branch}")["object"]["sha"]
    here = git("rev-parse", "HEAD").strip()
    if here != there:
        raise SystemExit(f"GitHub has changes this folder does not ({there[:7]} there, {here[:7]} here), so nothing was sent. "
                         "Run `git pull` first, then send again.")
    tree = call(settings, "GET", f"/git/commits/{there}")["tree"]["sha"]
    entries = []
    for path in files:
        blob = call(settings, "POST", "/git/blobs", {"content": base64.b64encode((ROOT / path).read_bytes()).decode(), "encoding": "base64"})
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    entries += [{"path": path, "mode": "100644", "type": "blob", "sha": None} for path in removed]
    new_tree = call(settings, "POST", "/git/trees", {"base_tree": tree, "tree": entries})
    commit = call(settings, "POST", "/git/commits", {"message": message, "tree": new_tree["sha"], "parents": [there]})["sha"]
    call(settings, "PATCH", f"/git/refs/heads/{branch}", {"sha": commit})
    log(f"sent {len(files)} file(s)" + (f", removed {len(removed)}" if removed else "") + f": {commit[:7]}")
    level(commit, branch, log)
    return commit


def level(commit: str, branch: str, log=print) -> None:
    """Bring this folder level with GitHub, so git here knows what was sent. Its files are
    already what was sent, so none is touched."""
    try:
        git("fetch", "--quiet", "origin", branch)
        git("reset", "--quiet", commit)
    except SystemExit as err:
        log(f"sent, but this folder could not be brought level with GitHub ({err}). Run `git fetch` and `git reset {commit[:7]}` before the next send.")


def run_all(job) -> dict:
    from kit.check import PUBLIC_FOLDERS, Report, check_private

    report = Report()
    for name in PUBLIC_FOLDERS:
        check_private(ROOT / name, report)
    if report.errors:
        raise SystemExit("Nothing was sent, because something private is written where the public can read it:\n  " + "\n  ".join(report.errors))
    sermons = job.batch
    one = sermons[0] if len(sermons) == 1 else {}
    title = one.get("title") or one.get("id") or f"{len(sermons)} sermons"
    job.mark_done()  # so that what is sent already says this step is done
    try:
        commit = send(job.settings, job.settings["message"].format(title=title, id=one.get("id", "")), log=job.log)
    except BaseException:
        job.unmark()
        raise
    if commit:
        job.log("GitHub rebuilds the website in a few minutes")
    return {}


if __name__ == "__main__":
    import argparse

    from kit import tools

    asked = argparse.ArgumentParser(description="Send the church's changed files to GitHub without git push.")
    asked.add_argument("--check", action="store_true", help="read the repository back; change nothing")
    asked.add_argument("--message", help="send what has changed now, saved with this note")
    args = asked.parse_args()
    mine = tools.settings_for(tools.get("send-to-github"))
    if args.check:
        about = call(mine, "GET", "")
        head = call(mine, "GET", f"/git/ref/heads/{mine['branch']}")["object"]["sha"]
        files, removed = changed(list(mine["paths"]))
        print(f"repository: {about['full_name']} ({'private' if about['private'] else 'public'})")
        print(f"can write:  {'yes' if about.get('permissions', {}).get('push') else 'no: the token needs Contents set to read and write'}")
        print(f"branch:     {mine['branch']} at {head[:7]}")
        print(f"waiting:    {len(files)} file(s) to send, {len(removed)} to remove")
    elif args.message:
        send(mine, args.message)
    else:
        asked.error("give --check or --message")
