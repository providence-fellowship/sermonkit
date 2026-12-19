"""Find transcripts that are missing what was said, and transcribe them again.

    uv run kit transcripts                 # find the transcripts that may be missing words, and list them
    uv run kit transcripts SERMON ...      # only these sermons
    uv run kit transcripts --fix           # and transcribe again each one that is missing words
    uv run kit transcripts --hint SERMON   # transcribe a sermon with the church's hint (or --words) and without, and compare
    uv run kit transcripts --corrected SERMON   # a person has corrected this transcript by hand: it is theirs

Whisper sometimes leaves a stretch of a recording without words, often a reading of
Scripture. The transcriber finds such stretches and transcribes them again as it goes,
and notes in the transcript what it filled (`filled`) and how short a stretch it looked
for (`refill`). Three kinds of transcript can still be missing words:

- one made before 0.6, with no `filled`. This measures it against its recording
  (kit.unheard): each stretch of `unheard.REFILL` seconds or more with sound and no words
  is written into the transcript as `unheard`, and `uv run kit check` warns about it until
  it is transcribed again;
- one made by 0.6.0 to 0.6.2, which looked only for stretches of five seconds and sent
  Whisper a hint that made it drop single sentences. Measuring does not find those (the
  sentence on either side covers the gap), so each is transcribed again. A transcript
  with `filled` and no `refill` is taken to be one of these unless git shows it was last
  saved with 0.6.3, which already looked for two seconds and sent no hint;
- one whose `unheard` was measured at five seconds, before 0.6.4: measured again.

A transcript a person has corrected is never replaced without being asked (`--replace`):
the record keeps a fingerprint of the sentences the kit wrote (`made`), and a transcript
made before that is taken to be the kit's own only when its model is a plain model name.
A person's transcript is not measured either: what it lacks is theirs to add.

A recording that is not on this computer is fetched from where the sermon is posted
(the tool fetch-recording) and removed again afterwards. The sermon's record is never
changed to name it, so a run that is stopped part-way leaves the record as it was.
"""

from __future__ import annotations

import difflib
import re
import subprocess
from pathlib import Path

from . import TRANSCRIPT_DIR, flows, records, runner, tools, unheard

FIRST_SHORT_REFILL = (0, 6, 3)  # the first version whose transcriber looked for two seconds and sent no hint


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def made_in() -> dict[str, tuple[int, ...]]:
    """The kit's version in the commit that last saved each transcript, by sermon id.
    Empty when git cannot say (no repository, or git not installed)."""
    def git(*args: str, given: bytes | None = None) -> bytes:
        return subprocess.run(["git", *args], cwd=TRANSCRIPT_DIR, input=given, capture_output=True, check=True).stdout

    if not TRANSCRIPT_DIR.is_dir():
        return {}
    try:
        log = git("log", "--format=%x01%H", "--name-only", "--", ".").decode("utf-8", "replace")
        last: dict[str, str] = {}
        commit = ""
        for line in log.splitlines():
            if line.startswith("\x01"):
                commit = line[1:].strip()
            elif line.strip().endswith(".json"):
                last.setdefault(Path(line.strip()).stem, commit)
        wanted = sorted(set(last.values()))
        shown = git("cat-file", "--batch", given="".join(f"{c}:pyproject.toml\n" for c in wanted).encode()) if wanted else b""
    except (OSError, subprocess.CalledProcessError):
        return {}
    versions: dict[str, tuple[int, ...]] = {}
    at = 0
    for commit in wanted:  # each answer: "<id> blob <size>\n<size bytes>\n", or "<what> missing\n"
        end = shown.find(b"\n", at)
        if end < 0:
            break
        header = shown[at:end].split()
        at = end + 1
        if len(header) == 3 and header[1] == b"blob":
            size = int(header[2])
            got = re.search(r'^version\s*=\s*"([^"]+)"', shown[at:at + size].decode("utf-8", "replace"), flags=re.M)
            at += size + 1
            if got:
                versions[commit] = _version(got.group(1))
    return {sermon: versions[c] for sermon, c in last.items() if c in versions}


def condition(transcript: dict, version: tuple[int, ...] | None = None) -> str:
    """What is known of a transcript: "whole" (made by a transcriber that looks for short
    stretches), "older" (made by 0.6.0 to 0.6.2: to be transcribed again), "measured"
    (measured against its recording for short stretches: `unheard` says what it lacks) or
    "unmeasured". `version` is the kit's version when it was last saved, from `made_in`."""
    if "filled" in transcript:
        if transcript.get("refill", unheard.LONGEST) <= unheard.REFILL:
            return "whole"
        return "whole" if version and version >= FIRST_SHORT_REFILL else "older"
    if transcript.get("measured", unheard.LONGEST) <= unheard.REFILL and "unheard" in transcript:
        return "measured"
    return "unmeasured"


def made_whole(transcript: dict) -> bool:
    """Made by a transcriber that fills what its first pass missed."""
    return "filled" in transcript


def measured(transcript: dict, version: tuple[int, ...] | None = None) -> bool:
    """Nothing more to find out: made whole, or measured since against its recording."""
    return condition(transcript, version) in ("whole", "measured")


def missing(transcript: dict) -> list:
    """The stretches of an older transcript that were measured to have sound and no words."""
    return [] if made_whole(transcript) else list(transcript.get("unheard") or [])


def unsure() -> tuple[int, int]:
    """For `kit check`: how many transcripts are still to be measured, and how many were
    made by 0.6.0 to 0.6.2 and are to be transcribed again."""
    import json

    if not TRANSCRIPT_DIR.is_dir():
        return 0, 0
    versions = None
    to_measure = older = 0
    for path in TRANSCRIPT_DIR.glob("*.json"):
        try:
            transcript = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # check_transcript reports it
        if "filled" in transcript and transcript.get("refill", unheard.LONGEST) > unheard.REFILL and versions is None:
            versions = made_in()
        state = condition(transcript, (versions or {}).get(path.stem))
        to_measure += state == "unmeasured"
        older += state == "older"
    return to_measure, older


# Fetching a recording ------------------------------------------------------------------


def _fetch(record: dict) -> tuple[dict | None, float, str]:
    """A recording fetched from where the sermon is posted, as a task receives one. Returns
    it (None when there is none to be had), how far into it the transcript's times start,
    and why there is none. The record is not changed: the caller removes the file."""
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
    recording = dict(got["recording"])
    file = Path(recording["file"])
    recording["file"] = str(file if file.is_absolute() else Path.cwd() / file)
    way = sorted(ways, key=lambda w: w["kind"] != "audio")[0]
    return recording, float(way.get("offset") or 0), ""


def _recording(record: dict) -> tuple[dict | None, bool, float, str]:
    """The sermon's recording as a task receives it: the one here, or one fetched. Returns
    it, whether it was fetched (and so is to be removed), the offset, and why there is none."""
    if records.recording_path(record) is not None:
        return records.get(record, "recording"), False, 0.0, ""
    recording, offset, why = _fetch(record)
    return recording, recording is not None, offset, why


def _remove(recording: dict | None, fetched: bool) -> None:
    if fetched and recording:
        Path(recording["file"]).unlink(missing_ok=True)


# Measuring ----------------------------------------------------------------------------


def measure(record: dict) -> tuple[list | None, str]:
    """Measure an older transcript against its recording and write what it lacks into the
    transcript file. Returns the stretches, or None and why it could not be measured."""
    transcript = records.read_transcript(record)
    recording, fetched, offset, why = _recording(record)
    if recording is None:
        return None, why
    try:
        path = Path(recording["file"])
        spans = [[s[0] + offset, s[1] + offset, s[2]] for s in transcript["segments"]]
        heard = unheard.sound(unheard.loudness(path))
        if offset:  # the recording is the longer one the sermon was cut from
            first, last = int(offset / unheard.HOP), int((offset + transcript["duration"]) / unheard.HOP)
            heard = [False] * first + heard[first:last]
        found = [[round(a - offset, 1), round(b - offset, 1), s]
                 for a, b, s in unheard.find(spans, heard, longest=unheard.REFILL)]
    finally:
        _remove(recording, fetched)
    transcript["unheard"] = found
    transcript["measured"] = unheard.REFILL
    records.write_transcript(record["id"], transcript)
    return found, ""


# Transcribing again -------------------------------------------------------------------


def plain_model(name: str) -> bool:
    """A model's name as the kit's transcriber writes it (large-v3-turbo, or an
    organisation/model): not a description of how a transcript was made by hand."""
    return bool(re.fullmatch(r"[\w.\-]+(/[\w.\-]+)?", name or ""))


def persons(record: dict) -> bool:
    """The transcript is a person's: they gave it, or corrected the kit's since it was
    written (`kit transcripts --corrected` says so for one made before 0.6.4)."""
    return records.filled_by(record, "transcript") == "person" or bool(records.corrected(record))


def may_replace(record: dict) -> tuple[bool, str]:
    """May the kit put a new transcript in place of this one without asking? Not when a
    person gave it or corrected it since, nor when the kit cannot tell that they did not."""
    if records.filled_by(record, "transcript") == "person":
        return False, "a person gave this transcript"
    changed = records.corrected(record)
    if changed:
        return False, "its words were changed by hand since the kit wrote it"
    if changed is None:
        model = str((record.get("transcript") or {}).get("model") or "")
        if not plain_model(model):
            return False, (f"it was made before 0.6.4 by \"{model}\", not by the kit's transcriber alone, "
                           "so it may have been corrected by hand")
    return True, ""


def transcribe_again(record: dict, replace: bool = False) -> tuple[bool, list[str]]:
    """Transcribe the sermon again with the tool `transcribe`, outside its flow, fetching
    the recording when it is not here. Only the transcript changes on the record."""
    places = record.get("places") or {}
    if records.recording_path(record) is None and any(entry.get("offset") for entry in places.values()):
        return False, ["its recording was cut from a longer one. Do the flow's steps that fetch and cut the "
                       "recording again, then `uv run kit do SERMON STEP --again` for the transcribing step."]
    step = flows.Step(id="transcribe", tool="transcribe")
    job = runner.make_job(step, record)
    job.in_flow = False
    unset = tools.lacking(job.tool, step.settings)
    if unset:
        return False, [f"{job.tool.name} is not set up.", *unset]
    recording, fetched, offset, why = _recording(record)
    if recording is None:
        return False, [why]
    if offset:
        _remove(recording, fetched)
        return False, ["its recording was cut from a longer one. Do the flow's steps that fetch and cut the "
                       "recording again, then `uv run kit do SERMON STEP --again` for the transcribing step."]
    try:
        job.needs["recording"] = recording
        output = tools.module(job.tool).run(job)
    except SystemExit as stop:
        return False, [str(stop)]
    finally:
        _remove(recording, fetched)
    if replace:  # asked for by name: the new transcript is the kit's from here on
        (record.setdefault("transcript", {})).pop("made", None)
        record.setdefault("filled", {})["transcript"] = {"by": "tool", "tool": "transcribe", "at": records.now()}
    notes = runner.accept(job, output or {}, by="tool", in_flow=False)
    return not any("not changed" in note for note in notes), notes


# Trying a hint ------------------------------------------------------------------------


def _words(transcript: dict) -> list[str]:
    return [w for s in transcript["segments"] for w in re.findall(r"[\w'’-]+", s[2])]


def try_hint(record: dict, hint: str) -> list[str]:
    """Transcribe the sermon with the hint and without, and say which is better: whether
    each name in the hint comes out as written only with it, and whether the first pass
    leaves out more with it. Nothing is saved."""
    step = flows.Step(id="transcribe", tool="transcribe")
    job = runner.make_job(step, record)
    job.in_flow = False
    unset = tools.lacking(job.tool, step.settings)
    if unset:
        return [f"{job.tool.name} is not set up.", *unset]
    recording, fetched, offset, why = _recording(record)
    if recording is None:
        return [why]
    module = tools.module(job.tool)
    made = {}
    try:
        job.needs["recording"] = recording
        for label, text in (("with", hint), ("without", "")):
            job.settings = {**job.settings, "hint": text}
            made[label] = module.run(job)["transcript"]
    finally:
        _remove(recording, fetched)
    names = sorted({w for w in re.findall(r"[\w'’-]+", hint) if w[:1].isupper()})
    said = {label: [w.lower() for w in _words(t)] for label, t in made.items()}
    lines = []
    helps = []
    for name in names:
        counts = {label: said[label].count(name.lower()) for label in made}
        lines.append(f"\"{name}\": {counts['with']} times with the hint, {counts['without']} without")
        if counts["with"] > counts["without"]:
            helps.append(name)
    left = {label: len(t.get("filled") or []) for label, t in made.items()}
    lines.append(f"stretches the first pass left without words: {left['with']} with the hint, {left['without']} without")
    shown = 0
    matcher = difflib.SequenceMatcher(a=said["without"], b=said["with"], autojunk=False)
    for op, a1, a2, b1, b2 in matcher.get_opcodes():
        if op == "equal" or shown >= 15:
            continue
        shown += 1
        lines.append(f"  without: {' '.join(said['without'][a1:a2]) or '(nothing)'}  |  with: {' '.join(said['with'][b1:b2]) or '(nothing)'}")
    if helps and left["with"] <= left["without"]:
        lines.append(f"Keep the hint: with it, {', '.join(helps)} came out as written, and nothing more was left out.")
    elif helps:
        lines.append(f"With the hint, {', '.join(helps)} came out as written, but the first pass left out more. "
                     "Try another sermon before keeping it; a word left out costs more than a name misspelt.")
    else:
        lines.append("Leave the hint out: no name in it came out better with it.")
    return lines


# The command --------------------------------------------------------------------------


def main(args) -> int:
    from .cli import _sermon

    chosen = [_sermon(s) for s in args.sermons] if args.sermons else records.every()
    if not getattr(args, "hint", False):
        chosen = [r for r in chosen if records.has(r, "transcript")]
    if not chosen:
        print("No sermon has a transcript.")
        return 0
    if getattr(args, "corrected", False):
        if not args.sermons:
            print("Name the sermons whose transcripts a person corrected: uv run kit transcripts --corrected SERMON ...")
            return 1
        for record in chosen:
            (record.get("filled") or {}).pop("transcript", None)  # no note means a person gave it
            records.save(record)
            print(f"{record['id']}: the transcript is a person's now. The kit will not measure it or put another in its place "
                  "unless asked by name (--fix --replace).")
        return 0
    if getattr(args, "hint", False):
        hint = args.words or str(tools.settings_for(tools.get("transcribe")).get("hint") or "")
        if not hint.strip():
            print("The church has no hint (`hint` in config/transcribe.toml). Give words to try: --hint --words \"WORDS\"")
            return 1
        if not args.sermons:
            print("Name the sermons to try it on: uv run kit transcripts --hint SERMON ...")
            return 1
        for record in chosen:
            print(f"{record['id']}: transcribing with the hint and without", flush=True)
            for line in try_hint(record, hint):
                print(f"  {line}")
        return 0

    versions = made_in()
    flagged, unmeasured, known, measured_now, theirs = [], [], 0, 0, []
    for record in sorted(chosen, key=records.sort_key, reverse=True):
        if persons(record) and not (args.replace and args.sermons):
            theirs.append(record["id"])
            continue
        transcript = records.read_transcript(record)
        state = condition(transcript, versions.get(record["id"]))
        if state == "whole":
            known += 1
            continue
        if state == "older":
            flagged.append((record, None))
            continue
        if state == "measured":
            known += 1
            stretches = missing(transcript)
        elif args.limit is not None and measured_now >= args.limit:
            unmeasured.append((record["id"], "not measured this time (--limit)"))
            continue
        else:
            stretches, why = measure(record)
            if stretches is None:
                unmeasured.append((record["id"], why))
                continue
            measured_now += 1
            print(f"{record['id']}: measured" + (f", missing words: {unheard.describe(stretches)}" if stretches else ", nothing missing"), flush=True)
        if stretches:
            flagged.append((record, stretches))

    if theirs:
        print(f"{len(theirs)} transcript{'s are' if len(theirs) != 1 else ' is'} a person's, and left as they are: "
              f"{', '.join(theirs[:5])}{' and more' if len(theirs) > 5 else ''}")
    if unmeasured:
        print(f"\n{len(unmeasured)} could not be measured:")
        for sermon_id, why in unmeasured:
            print(f"  {sermon_id}: {why}")
    if not flagged:
        print(f"\nNo transcript is missing words ({measured_now} measured now, {known} already known).")
        return 0
    print(f"\n{len(flagged)} transcript{'s' if len(flagged) != 1 else ''} to be transcribed again:")
    for record, stretches in flagged:
        print(f"  {record['id']}: " + (f"missing words where the recording has sound: {unheard.describe(stretches)}" if stretches
                                       else "made by 0.6.0 to 0.6.2, which could leave out a sentence that measuring does not find"))
    if not args.fix:
        print("\nTo transcribe them again: uv run kit transcripts --fix" + (f" {' '.join(args.sermons)}" if args.sermons else ""))
        return 0
    failed, held = 0, []
    for record, _ in flagged:
        ok, why = may_replace(record)
        if not ok and not args.replace:
            held.append((record["id"], why))
            continue
        print(f"\n{record['id']}: transcribing again", flush=True)
        done, notes = transcribe_again(record, replace=args.replace)
        for note in notes:
            print(f"  {note}")
        failed += not done
    tried = len(flagged) - len(held)
    print(f"\ntranscribed {tried - failed} again" + (f", {failed} did not finish" if failed else "") + ".")
    if tried > failed:
        print("A summary, sections, subtitles or a post made from an earlier transcript stay as they were. "
              "docs/fixing-things.md says when to do those steps again.")
    if held:
        print(f"\n{len(held)} not transcribed again, so that what a person wrote is not lost:")
        for sermon_id, why in held:
            print(f"  {sermon_id}: {why}")
        print("Ask the church before replacing one; a person's corrections would have to be made again. "
              "To replace them: uv run kit transcripts --fix --replace " + " ".join(s for s, _ in held))
    return 1 if failed else 0
