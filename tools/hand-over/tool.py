"""File a recording with a sermon whose record already exists."""

from __future__ import annotations

from pathlib import Path

from kit import media


def run(job) -> dict:
    file = Path(str(job.args["file"])).expanduser().resolve()
    if not file.is_file():
        raise SystemExit(f"There is no file at {file}.")
    info = media.probe(file)
    return {"recording": {"file": str(file), "original": file.name, "kind": info["kind"], "duration": info["duration"],
                          "fingerprint": media.fingerprint(file)}}
