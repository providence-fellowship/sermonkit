"""Which version of the kit this is, and which one the church has taken in.

The kit's version is in pyproject.toml, and CHANGELOG.md has an entry for every version.
A church records the version it has taken in (read the changes, and looked at what they
could improve in its own flows) in agent/kit-version, with `uv run kit version --read`.
When the two differ, `uv run kit next` and `uv run kit check` say so, so that an update
nobody told the church's agent about is noticed the next time it works.
"""

from __future__ import annotations

import re
import tomllib

from . import KIT, ROOT, SERMON_DIR

SEEN = ROOT / "agent" / "kit-version"
CHANGELOG = KIT / "CHANGELOG.md"
HEADING = re.compile(r"^## (\d+(?:\.\d+)+)\b.*$", re.MULTILINE)


def current() -> str:
    return tomllib.loads((KIT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def seen() -> str | None:
    """The version the church has taken in, or None when nothing is recorded."""
    if not SEEN.exists():
        return None
    return SEEN.read_text(encoding="utf-8-sig").strip() or None


def _order(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version))


def entries() -> list[tuple[str, str]]:
    """Each version's entry in CHANGELOG.md, newest first: (version, the entry's text)."""
    if not CHANGELOG.exists():
        return []
    text = CHANGELOG.read_text(encoding="utf-8")
    found = list(HEADING.finditer(text))
    return [(m.group(1), text[m.start():(found[n + 1].start() if n + 1 < len(found) else len(text))].strip())
            for n, m in enumerate(found)]


def unread(since: str | None = None) -> list[tuple[str, str]]:
    """The entries newer than `since`, or than the version the church has taken in. With
    neither, this version's alone: nothing says how far back the church has read."""
    was = since or seen()
    if was is None:
        return [entry for entry in entries() if entry[0] == current()]
    return [entry for entry in entries() if _order(was) < _order(entry[0]) <= _order(current())]


def earlier() -> list[str]:
    """The heading of every entry before this version's, newest first."""
    return [text.splitlines()[0].removeprefix("## ") for number, text in entries() if _order(number) < _order(current())]


def notice() -> str | None:
    """One line for `kit next` and `kit check` when the kit has changed under the church."""
    was, now = seen(), current()
    if was == now:
        return None
    if was is None:
        if not any(SERMON_DIR.glob("*.json")):
            return None  # a church that has not begun has nothing to compare
        return (f"The kit is at version {now}, and nothing records which version this church has taken in. "
                "Run `uv run kit version`.")
    return (f"The kit is now version {now}; this church last took in {was}. "
            "Run `uv run kit version` to see what changed.")


def mark() -> str:
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    SEEN.write_text(current() + "\n", encoding="utf-8", newline="\n")
    return current()
