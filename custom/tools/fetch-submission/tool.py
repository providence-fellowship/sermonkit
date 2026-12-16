"""Begin a sermon from the submission the agent fetched (see prompt.md).

The agent does the fetching through its own connections and writes
work/submission/submission.json; this code checks it and hands the pieces to
the kit, so the details are validated the same way every week.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from kit import ROOT, media


def start(job) -> list[dict]:
    note = ROOT / "work" / "submission" / "submission.json"
    if not note.is_file():
        raise SystemExit(
            "No submission has been fetched yet. Follow custom/tools/fetch-submission/prompt.md: "
            "fetch the newest unprocessed submission, download the recording into work/submission/, "
            "write work/submission/submission.json, then run this again."
        )
    given = json.loads(note.read_text(encoding="utf-8"))
    file = Path(str(given.get("file") or ""))
    if not file.is_absolute():
        file = ROOT / file
    if not file.is_file():
        raise SystemExit(f"The submission names {file}, but there is no recording there. Fetch it again.")
    info = media.probe(file)
    day = str(given.get("date") or "").strip()
    if not day and job.settings["date_when_missing"] != "ask":
        today = datetime.now(ZoneInfo(job.church["church"]["timezone"])).date()
        if job.settings["date_when_missing"] == "last-sunday":
            today -= timedelta(days=(today.weekday() + 1) % 7)
        day = today.isoformat()
    pieces = {
        "recording": {"file": str(file), "original": file.name, "kind": info["kind"], "duration": info["duration"]},
        "date": day,
        "title": str(given.get("title") or "").strip(),
        "speaker": str(given.get("speaker") or "").strip(),
        "passage": str(given.get("passage") or "").strip(),
    }
    return [{"pieces": pieces, "match": {"original": file.name}}]
