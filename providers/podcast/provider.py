"""A podcast's feed: a public address, fetched as it is."""

from __future__ import annotations

import urllib.request

from kit.media import AGENT


def feed_feed_read(settings: dict, feed: str = "", **_) -> bytes:
    if not feed.startswith("https://") and not feed.startswith("http://"):
        raise SystemExit(f"The feed's address is {feed!r}. It should be a web address, beginning https://.")
    request = urllib.request.Request(feed, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=60) as resp:
        return resp.read()


def feed_check(settings: dict) -> str:
    return "A feed is public: there is nothing to sign in to. `uv run kit start` on a flow that begins from the feed reads it."
