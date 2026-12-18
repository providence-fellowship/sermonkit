"""Begin a sermon from the newest recording in the church's storage.

The sermon side is here: which recordings are already taken in, where the download
goes, and what the record begins with. Finding and downloading the file is the storage
provider's, by the way in the church chose. Where that way is a program, the kit runs
it. Where it is the website or the agent's own connection, the agent is given a job:
it downloads the file and writes work/from-storage/fetched.json, and this tool, run
again, begins the sermon from that.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from kit import ROOT, WORK, media, runner, tools
from kit.media import date_in

FOLDER = WORK / "from-storage"
NOTE = FOLDER / "fetched.json"


def _job_text(job, taken: list[str]) -> str:
    asked = runner.prepare(job)
    listed = "\n".join(f"- {name}" for name in taken) or "- (none yet)"
    where = FOLDER.relative_to(ROOT).as_posix()
    return (
        f"# {job.tool.title}\n\n"
        f"## What to do\n\n{asked['instructions'].strip()}\n\n"
        f"## Already taken in\n\n{listed}\n\n"
        f"## What to hand back\n\n"
        f"Download the recording into the folder `{where}/`. Then write `{where}/fetched.json`:\n\n"
        f"    {{\"file\": \"{where}/<its name>\", \"original\": \"<its name in the folder>\"}}\n\n"
        f"If no recording is waiting, write `{{\"none\": true}}` instead. Then run the same "
        f"`uv run kit start ...` command again, and the kit begins the sermon from it.\n"
    )


def _write_job(job, taken: list[str]) -> Path:
    path = FOLDER / "job.md"
    path.write_text(_job_text(job, taken), encoding="utf-8", newline="\n")
    return path


def start(job) -> list[dict]:
    FOLDER.mkdir(parents=True, exist_ok=True)
    taken = sorted({str((r.get("recording") or {}).get("original") or "") for r in job.records} - {""})
    if NOTE.exists():  # the agent fetched it, by the way in the church chose or by falling back
        handed = json.loads(NOTE.read_text(encoding="utf-8"))
        NOTE.replace(FOLDER / "fetched-taken.json")
    elif tools.does(job.tool, job.settings) == "program":
        try:
            handed = job.through(skip=taken, into=str(FOLDER))
        except runner.WayFailed as failure:
            job.failure = str(failure)
            path = _write_job(job, taken)
            raise SystemExit(f"{job.provider.title}, the way \"{job.way.name}\", failed: {failure}\n"
                             f"So this one is now the agent's. What to do is written in {path}") from None
    else:
        path = _write_job(job, taken)
        raise SystemExit(f"This one is the agent's: the recording is fetched by the way \"{job.way.name}\" into "
                         f"{job.provider.title}. What to do is written in {path}")
    if not handed or handed.get("none"):
        job.log("no recording is waiting that has not been taken in")
        return []
    file = Path(str(handed.get("file") or ""))
    if not file.is_absolute():
        file = ROOT / file
    if not file.is_file():
        raise SystemExit(f"The recording was to be at {file}, and there is nothing there. Fetch it again.")
    original = str(handed.get("original") or file.name)
    if original in taken:
        raise SystemExit(f"{original} has been taken in already. Nothing was begun twice.")
    info = media.probe(file)
    day = date_in(original)
    if not day and job.settings["date_when_missing"] != "ask":
        today = datetime.now(ZoneInfo(job.church["church"]["timezone"])).date()
        if job.settings["date_when_missing"] == "last-sunday":
            today -= timedelta(days=(today.weekday() + 1) % 7)
        day = today.isoformat()
    pieces = {"recording": {"file": str(file), "original": original, "kind": info["kind"], "duration": info["duration"]}, "date": day}
    return [{"pieces": pieces, "match": {"original": original}}]
