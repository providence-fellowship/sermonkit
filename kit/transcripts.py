"""Find transcripts that are missing what was said, and transcribe them again.

    uv run kit transcripts                 # measure each transcript not yet measured, and list the ones missing words
    uv run kit transcripts SERMON ...      # only these sermons
    uv run kit transcripts --fix           # and transcribe again each one that is missing words

Whisper sometimes leaves a stretch of a recording without words, often a reading of
Scripture. Since 0.6 the transcriber finds such stretches and transcribes them again as
it goes, and notes in the transcript what it filled (`filled`). A transcript made before
that has no such note. This measures it against its recording (kit.unheard): each
stretch with sound and no words is written into the transcript as `unheard`, and
`uv run kit check` warns about it until it is transcribed again.

A recording that is not on this computer is fetched from where the sermon is posted
(the tool fetch-recording) and removed again afterwards.
"""

from __future__ import annotations

from pathlib import Path

from . import flows, records, runner, tools, unheard


def made_whole(transcript: dict) -> bool:
    """Made by a transcriber that fills what its first pass missed."""
    return "filled" in transcript


def measured(transcript: dict) -> bool:
    """Made whole by the transcriber, or measured since against its recording."""
    return made_whole(transcript) or "unheard" in transcript


def missing(transcript: dict) -> list:
    """The stretches of an older transcript that were measured to have sound and no words."""
    return [] if made_whole(transcript) else list(transcript.get("unheard") or [])


def _fetch(record: dict) -> tuple[Path | None, float, str]:
    """A recording fetched from where the sermon is posted. Returns the file (None when
    there is none to be had), how far into it the transcript's times start, and why
    there is none."""
    ways = records.playable(record)
    if not ways:
        return None, 0.0, "no recording on this computer and nowhere it is posted to fetch one from"
    job = runner.make_job(flows.Step(id="fetch", tool="fetch-recording"), record)
    job.in_flow = False
    try:
        got = tools.module(job.tool).run(job)
    except SystemExit as stop:
        return None, 0.0, f"could not fetch the recording: {stop}"
    except Exception as exc:  # a download failed; say so and go on to the next sermon
        return None, 0.0, f"could not fetch the recording: {type(exc).__name__}: {exc}"
    file = Path(got["recording"]["file"])
    way = sorted(ways, key=lambda w: w["kind"] != "audio")[0]
    return (file if file.is_absolute() else Path.cwd() / file), float(way.get("offset") or 0), ""


def measure(record: dict) -> tuple[list | None, str]:
    """Measure an older transcript against its recording and write what it lacks into the
    transcript file. Returns the stretches, or None and why it could not be measured."""
    transcript = records.read_transcript(record)
    path, offset, why = records.recording_path(record), 0.0, ""
    fetched = path is None
    if fetched:
        path, offset, why = _fetch(record)
        if path is None:
            return None, why
    try:
        spans = [[s[0] + offset, s[1] + offset, s[2]] for s in transcript["segments"]]
        heard = unheard.sound(unheard.loudness(path))
        if offset:  # the recording is the longer one the sermon was cut from
            first, last = int(offset / unheard.HOP), int((offset + transcript["duration"]) / unheard.HOP)
            heard = [False] * first + heard[first:last]
        found = [[round(a - offset, 1), round(b - offset, 1), s] for a, b, s in unheard.find(spans, heard)]
    finally:
        if fetched:
            path.unlink(missing_ok=True)
    transcript["unheard"] = found
    records.write_transcript(record["id"], transcript)
    return found, ""


def transcribe_again(record: dict) -> tuple[bool, list[str]]:
    """Fetch the recording when it is not here, and transcribe it again with the tool
    `transcribe`, outside the sermon's flow."""
    places = record.get("places") or {}
    if records.recording_path(record) is None and any(entry.get("offset") for entry in places.values()):
        return False, ["its recording was cut from a longer one. Do the flow's steps that fetch and cut the "
                       "recording again, then `uv run kit do SERMON STEP --again` for the transcribing step."]
    notes = []
    fetched = records.recording_path(record) is None and "recording" not in record
    if records.recording_path(record) is None:
        got = runner.do(None, flows.Step(id="fetch", tool="fetch-recording"), record)
        notes += [note for note in got["notes"] if not note.startswith("recording:")]
        if got["state"] != "done":
            return False, notes
    result = runner.do(None, flows.Step(id="transcribe", tool="transcribe"), record)
    notes += [note for note in result["notes"] if not note.startswith("recording:")]
    if fetched:  # leave the sermon as it was: the recording is not kept
        if path := records.recording_path(record):
            path.unlink(missing_ok=True)
        record.pop("recording", None)
        (record.get("filled") or {}).pop("recording", None)
        records.save(record)
    return result["state"] == "done", notes


def main(args) -> int:
    from .cli import _sermon

    chosen = [_sermon(s) for s in args.sermons] if args.sermons else records.every()
    chosen = [r for r in chosen if records.has(r, "transcript")]
    if not chosen:
        print("No sermon has a transcript.")
        return 0
    flagged, unmeasured, measured = [], [], 0
    for record in sorted(chosen, key=records.sort_key, reverse=True):
        transcript = records.read_transcript(record)
        if made_whole(transcript) or "unheard" in transcript:
            stretches = missing(transcript)
        elif args.limit is not None and measured >= args.limit:
            unmeasured.append((record["id"], "not measured this time (--limit)"))
            continue
        else:
            stretches, why = measure(record)
            measured += 1
            if stretches is None:
                unmeasured.append((record["id"], why))
                continue
            print(f"{record['id']}: measured" + (f", missing words: {unheard.describe(stretches)}" if stretches else ", nothing missing"), flush=True)
        if stretches:
            flagged.append((record, stretches))

    if unmeasured:
        print(f"\n{len(unmeasured)} could not be measured:")
        for sermon_id, why in unmeasured:
            print(f"  {sermon_id}: {why}")
    if not flagged:
        print(f"\nNo transcript is missing words ({len(chosen) - len(unmeasured)} measured).")
        return 0
    print(f"\n{len(flagged)} transcript{'s are' if len(flagged) != 1 else ' is'} missing words where the recording has sound:")
    for record, stretches in flagged:
        print(f"  {record['id']}: {unheard.describe(stretches)}")
    if not args.fix:
        print("\nTo transcribe them again: uv run kit transcripts --fix" + (f" {' '.join(args.sermons)}" if args.sermons else ""))
        return 0
    failed = 0
    for record, _ in flagged:
        print(f"\n{record['id']}: transcribing again", flush=True)
        done, notes = transcribe_again(record)
        for note in notes:
            print(f"  {note}")
        failed += not done
    print(f"\ntranscribed {len(flagged) - failed} again" + (f", {failed} did not finish" if failed else "") + ".")
    if len(flagged) > failed:
        print("A summary, sections, subtitles or a post made from an earlier transcript stay as they were. "
              "docs/fixing-things.md says when to do those steps again.")
    return 1 if failed else 0
