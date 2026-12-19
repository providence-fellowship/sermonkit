"""Helpers for tools that handle recordings: looking at a file, running ffmpeg, and
downloading."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
import urllib.request
from datetime import date
from pathlib import Path

AGENT = "church-kit/1.0"


class MediaError(RuntimeError):
    pass


def need(program: str) -> str:
    found = shutil.which(program)
    if not found:
        raise MediaError(f"{program} is not installed on this machine. Install ffmpeg (ffmpeg.org) and try again.")
    return found


def probe(path: Path) -> dict:
    """What a media file is: {"kind": "audio" | "video", "duration": seconds, "width",
    "height"}. A picture attached to an audio file (cover art) does not make it a video."""
    done = subprocess.run(
        [need("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if done.returncode != 0:
        raise MediaError(f"{path.name} cannot be read as audio or video: {done.stderr.strip()[-300:]}")
    info = json.loads(done.stdout)
    streams = info.get("streams", [])
    video = [s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")]
    if not video and not any(s.get("codec_type") == "audio" for s in streams):
        raise MediaError(f"{path.name} has no audio or video in it.")
    out = {"kind": "video" if video else "audio", "duration": round(float(info.get("format", {}).get("duration") or 0), 2)}
    if video:
        out.update(width=video[0].get("width"), height=video[0].get("height"))
    return out


def square(source: Path, target: Path, size: int = 1400) -> Path:
    """A square copy of a sermon's picture, for a place that crops art to a square
    (Spotify's episode art). Nothing is cut off: the picture is set in the middle of a
    square of its own ground colour (the commonest colour along its edge), then made
    `size` pixels a side."""
    from PIL import Image

    with Image.open(source) as opened:
        picture = opened.convert("RGB")
    width, height = picture.size
    edge = [picture.getpixel((x, y)) for x in range(0, width, max(1, width // 64)) for y in (0, height - 1)]
    edge += [picture.getpixel((x, y)) for y in range(0, height, max(1, height // 64)) for x in (0, width - 1)]
    alike: dict[tuple, list] = {}  # edge colours, grouped where they differ only slightly
    for colour in edge:
        alike.setdefault(tuple(v // 8 for v in colour), []).append(colour)
    commonest = max(alike.values(), key=len)
    ground = tuple(round(sum(c[i] for c in commonest) / len(commonest)) for i in range(3))
    side = max(width, height)
    canvas = Image.new("RGB", (side, side), ground)
    canvas.paste(picture, ((side - width) // 2, (side - height) // 2))
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((size, size), Image.LANCZOS).save(target, "JPEG", quality=90)
    return target


def fingerprint(path: Path) -> str:
    """What tells one recording from another whatever it is called: the SHA-256 of its
    bytes. Two recordings with the same name (every week's "Sunday service.mp3") are
    told apart by this, never by the name."""
    import hashlib

    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        while chunk := source.read(1 << 20):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def ffmpeg(*args: str) -> str:
    """Run ffmpeg, replacing any file it is told to write. Returns what it printed, which
    some filters report their measurements in."""
    done = subprocess.run(
        [need("ffmpeg"), "-hide_banner", "-nostdin", "-y", *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if done.returncode != 0:
        raise MediaError(f"ffmpeg failed: {done.stderr.strip()[-600:]}")
    return done.stderr


def download(url: str, dest: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=120) as resp, open(dest, "wb") as out:
                while chunk := resp.read(1 << 20):
                    out.write(chunk)
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def fetch(url: str, limit: int = 8_000_000) -> tuple[str, bytes]:
    """A small file from the web as (mime type, bytes)."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as resp:
        return resp.headers.get_content_type(), resp.read(limit)


def picture(value: dict | None) -> tuple[str, bytes] | None:
    """A sermon's picture as (mime type, bytes) for something that will look at it, or
    None when it cannot be had. `value` is the picture piece: {"file"} or {"url"}. For a
    YouTube thumbnail the large one is tried first, since it reads better."""
    if not value:
        return None
    if value.get("file"):
        path = Path(value["file"])
        kinds = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
        return (kinds[path.suffix.lower()], path.read_bytes()) if path.exists() and path.suffix.lower() in kinds else None
    urls = [value.get("url", "")]
    if "i.ytimg.com/vi/" in urls[0]:
        urls.insert(0, urls[0].rsplit("/", 1)[0] + "/maxresdefault.jpg")
    for url in filter(None, urls):
        try:
            mime, data = fetch(url)
        except OSError:
            continue
        if mime in ("image/jpeg", "image/png", "image/webp"):
            return mime, data
    return None


_ISO = re.compile(r"(?<!\d)(\d{4})[-_.]?(\d{2})[-_.]?(\d{2})(?!\d)")


def date_in(name: str) -> str:
    """A date written in a file's name as year, month, day (2026-03-08 or 20260308), or ""."""
    for year, month, day in _ISO.findall(name):
        try:
            found = date(int(year), int(month), int(day))
        except ValueError:
            continue
        if 1990 <= found.year <= 2100:
            return found.isoformat()
    return ""
