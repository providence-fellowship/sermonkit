"""Doing the steps of a flow, and keeping the books.

The kit never calls an agent. Whoever is awake calls the kit: an agent, a person at a
terminal, or a script. For a step that is a program, the kit runs it. For a step that is
the agent's, the kit writes the job down (what to do, the material, the shape of the
answer), the agent does it and writes its answer, and the kit checks the answer against
the task's contract before any of it reaches the sermon's record.
"""

from __future__ import annotations

import copy
import json
import re
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

from . import WORK
from . import contracts, flows, records, tools
from .settings import settings as church_settings
from .text import marked


class WayFailed(Exception):
    """The provider's way in failed while doing the work. The tool's own checks did not."""


class AgentsJob(Exception):
    """A tool that begins sermons, whose way in is instructions, has work for the agent:
    the exception carries what the agent is to hand back. The runner writes the job."""


class Refused(Exception):
    """An answer did not fit its contract. `reasons` says why, one line each."""

    def __init__(self, reasons: list[str]):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


@dataclass
class Job:
    """Everything a tool is given for one piece of work."""

    tool: tools.Tool
    settings: dict
    church: dict
    record: dict | None = None  # the sermon; None for a tool that begins sermons or works on all of them
    needs: dict = field(default_factory=dict)  # each piece the task needs or may use, where the sermon has it
    gives: tuple[str, ...] = ()  # the pieces this run is asked for
    args: dict = field(default_factory=dict)  # what the caller passed, for a tool that begins sermons
    records: list = field(default_factory=list)  # every sermon, for a tool that begins sermons
    batch: list = field(default_factory=list)  # the sermons this run is for, when the task works on many at once
    step: str = ""
    provider: object = None  # for a tool that works through a provider: the provider, and the way in chosen
    way: object = None
    at: str = ""  # when this run began: the time written beside everything it saves
    in_flow: bool = True

    def mark_done(self) -> None:
        """Write this step into each sermon's record as done, before the tool has finished.
        For a tool whose work is to send the records somewhere: what it sends should
        already say the step is done. Call `unmark` if the tool then fails."""
        if not (self.in_flow and self.step):
            return
        self._before = []
        for record in self.batch:
            was = copy.deepcopy((record.get("flow") or {}).get("steps", {}).get(self.step))
            record.setdefault("flow", {}).setdefault("steps", {})[self.step] = {"at": self.at, "tool": self.tool.name, "by": "tool"}
            self._before.append((record, was, close(record)))
            records.save(record)

    def unmark(self) -> None:
        for record, entry, closed_here in getattr(self, "_before", []):
            steps = record.setdefault("flow", {}).setdefault("steps", {})
            if entry is None:
                steps.pop(self.step, None)
            else:
                steps[self.step] = entry
            if closed_here:
                record["flow"].pop("finished", None)
            records.save(record)
        self._before = []

    @property
    def work(self) -> Path:
        """The sermon's working folder, where recordings and other large files stay."""
        folder = WORK / (self.record["id"] if self.record else "_kit")
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    @property
    def folder(self) -> Path:
        """This step's own folder inside the working folder."""
        folder = self.work / (self.step or self.tool.name)
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    @property
    def resources(self) -> Path:
        return tools.resources(self.tool)

    def log(self, message: str) -> None:
        print(f"  {message}", flush=True)

    def use(self, name: str):
        """For a tool that chooses its provider sermon by sermon: go through this one, by
        the way the church chose for the tool's service. Stops when it is not set up."""
        from . import providers

        service = self.tool.through.split(".", 1)[0]
        self.provider = providers.get(name)
        self.way = providers.chosen(self.provider, service)
        lacking = providers.lacking(self.provider, self.way, service, self.tool.through)
        if lacking:
            raise SystemExit(f"{self.provider.title} is not set up: " + " ".join(lacking))
        return self.provider

    def through(self, **what):
        """Have the provider do this tool's action by the way in the church chose, which
        is a program. Returns what the provider hands back."""
        from . import providers

        service, action = self.tool.through.split(".", 1)
        try:
            return providers.call(self.provider, self.way, service, action, log=self.log, **what)
        except (SystemExit, Exception) as failure:
            raise WayFailed(str(failure) or type(failure).__name__) from None


    def also(self, action: str, **what):
        """Have the provider do another action of the same service by the same way, when
        that way has a program for it (a post looks first with `find`). Returns what the
        provider hands back, or None when the way has no program for the action."""
        from . import providers

        service = self.tool.through.split(".", 1)[0]
        code = providers.module(self.provider) if self.provider.offers(service, action) else None
        if code is None or not hasattr(code, providers._fn(self.way.name, service, action)):
            return None
        try:
            return providers.call(self.provider, self.way, service, action, log=self.log, **what)
        except (SystemExit, Exception) as failure:
            raise WayFailed(str(failure) or type(failure).__name__) from None


def close(record: dict) -> bool:
    """Note on a sermon that it has finished its flow, if it now has. See flows.close."""
    flow = flows.every().get((record.get("flow") or {}).get("name") or "")
    return flow is not None and flows.close(flow, record)


def make_job(step: flows.Step, record: dict | None, args: dict | None = None) -> Job:
    tool = tools.get(step.tool)
    task = tool.contract
    settings = tools.settings_for(tool, step.settings)
    needs = {}
    if record is not None and task is not None:
        for piece in (*task.needs, *task.uses):
            value = records.get(record, piece, settings)
            if value is not None:
                needs[piece] = value
    job = Job(tool=tool, settings=settings, church=church_settings(), record=record,
              needs=needs, gives=flows.gives(step), args=args or {}, step=step.id, at=records.now(),
              batch=[record] if record is not None else [])
    if tool.kind == "provider":
        from . import providers

        job.provider = tools.provider_of(tool, settings)
        job.way = providers.chosen(job.provider, tool.through.split(".", 1)[0]) if job.provider else None
    return job


# Taking an answer --------------------------------------------------------------------


def check_output(task: contracts.Task, asked: tuple[str, ...], output) -> list[str]:
    """What is wrong with a task's output. Every piece must be one the task gives or
    changes, in that piece's shape, or null for "not found"."""
    if not isinstance(output, dict):
        return ["the answer should be a JSON object with one key for each piece."]
    allowed = {*task.can_give, *task.changes}
    reasons = []
    for piece, value in output.items():
        if piece not in allowed:
            reasons.append(f"{piece!r} is not something {task.title!r} gives. It gives: {', '.join(sorted(allowed))}.")
        elif value is not None:
            reasons += contracts.validate(piece, value)
    return reasons


class NotDone(Exception):
    """The answer fitted, and what it held is saved, but a piece the task always gives did
    not come back. The step stays to be done."""

    def __init__(self, notes: list[str]):
        super().__init__("; ".join(notes))
        self.notes = notes


def accept(job: Job, output: dict, by: str, model: str = "", in_flow: bool = True) -> list[str]:
    """Check a task's output against its contract and write it to the sermon's record.
    Returns a line for each piece saying what happened. Raises Refused if it does not fit;
    nothing is written then. Raises NotDone when a piece the task always gives is still
    missing afterwards: "not found" is an answer for a piece a task may give, never for
    one it is there to give."""
    task, record = job.tool.contract, job.record
    reasons = check_output(task, job.gives, output)
    if reasons:
        raise Refused(reasons)
    at = job.at or records.now()
    notes = []
    for piece in dict.fromkeys([*job.gives, *task.changes, *output]):
        value = output.get(piece)
        if piece not in output and piece in task.changes:
            continue  # a piece it may change, left as it was
        outcome = records.put(record, piece, value, by=by, tool=job.tool.name, model=model, at=at,
                              clear=piece in task.changes, change=piece in task.changes)
        title = contracts.pieces()[piece].title.lower()
        notes.append({
            "set": f"{title}: saved",
            "same": f"{title}: unchanged",
            "kept": f"{title}: not changed, because a person gave what is there",
            "none": f"{title}: not found",
            "cleared": f"{title}: cleared",
        }[outcome])
    owed = [p for p in task.gives if p in job.gives and task.scope == "sermon" and not records.has(record, p, job.settings)]
    if in_flow and job.step and not owed:
        # A task that works on many sermons at once is done for every one it was run for.
        for each in (job.batch if task.scope == "collection" else [record]):
            each.setdefault("flow", {}).setdefault("steps", {})[job.step] = {"at": at, "tool": job.tool.name, "by": by}
            close(each)
            if each is not record:
                records.save(each)
    settle_id(record)
    records.save(record)
    if owed:
        names = ", ".join(contracts.pieces()[p].title.lower() for p in owed)
        raise NotDone(notes + [f"Not done: nothing came back for the {names}, which this step is there to give. "
                               "Put right what stopped it, then do the step again."])
    return notes


def settle_id(record: dict) -> None:
    """A sermon taken in before its title was known got a stand-in id. Once it has a
    title, and before it is public, it takes its real one."""
    flow = record.get("flow") or {}
    if not flow.get("stand_in_id") or not record.get("title") or not record.get("date"):
        return
    used = {r["id"] for r in records.every()} - {record["id"]}
    flow.pop("stand_in_id")
    records.rename(record, records.new_id(record["date"], record["title"], used))


# An agent's job ----------------------------------------------------------------------


def _material(job: Job) -> str:
    parts = []
    for piece, value in job.needs.items():
        title = contracts.pieces()[piece].title
        if piece == "transcript":
            parts.append(f"### {title}\n\nEach paragraph starts with its time marker.\n\n{marked(value['segments'])}")
        elif piece in ("recording", "video", "picture", "subtitles") and isinstance(value, dict) and value.get("file"):
            parts.append(f"### {title}\n\nThe file `{value['file']}`. Open it.")
        elif isinstance(value, (dict, list)):
            parts.append(f"### {title}\n\n```json\n{json.dumps(value, ensure_ascii=False, indent=1)}\n```")
        else:
            parts.append(f"### {title}\n\n{value}")
    return "\n\n".join(parts)


def _instructions(job: Job) -> str:
    values = {k: (", ".join(map(str, v)) if isinstance(v, list) else v) for k, v in job.settings.items()}
    values.update(church=job.church["church"]["name"], gives=", ".join(job.gives), resources=str(job.resources))
    return Template(tools.prompt(job.tool)).safe_substitute(values)


def _shape(job: Job) -> str:
    known = contracts.pieces()
    asked = [*job.gives, *[c for c in job.tool.contract.changes if c not in job.gives]]
    if not asked:
        return "There is nothing to hand back but the fact that it is done: write `{}`."
    lines = ["A JSON object with these keys. Use `null` for anything you could not find or do; never guess.", ""]
    for piece in asked:
        lines.append(f"- `{piece}`: {known[piece].about}")
        lines.append(f"  Shape: `{json.dumps(known[piece].schema, ensure_ascii=False)}`")
    return "\n".join(lines)


def prepare(job: Job) -> dict:
    """What an agent or a service is asked: {"instructions", "material", "image"}. A tool
    may build its own in a `prepare(job)` function."""
    module = tools.module(job.tool)
    if module is not None and hasattr(module, "prepare"):
        asked = {"image": None, **module.prepare(job)}
    else:
        asked = {"instructions": _instructions(job), "material": _material(job), "image": None}
    more = str(job.settings.get("instructions") or "").strip()
    if more:  # what this church adds, after what the tool asks
        asked["instructions"] = f"{asked['instructions'].rstrip()}\n\n### For this church\n\n{more}"
    if job.provider is not None and job.way is not None:  # how to get in, from the provider
        from . import providers

        service, action = job.tool.through.split(".", 1)
        values = {k: (", ".join(map(str, v)) if isinstance(v, list) else v) for k, v in job.settings.items()}
        failure = getattr(job, "failure", "")
        way = (providers.repair(job.provider, job.way, service, action, failure, values) if failure
               else providers.instructions(job.provider, job.way, service, action, values))
        asked["instructions"] = f"{asked['instructions'].rstrip()}\n\n{way}"
    return asked


def write_job(job: Job, asked: dict) -> Path:
    """Write an agent's job into the step's folder and return the job file's path."""
    answer = "answer.md" if job.tool.answer == "text" else "answer.json"
    sermon = job.record or {}
    look = ""
    if asked.get("image"):
        mime, data = asked["image"]
        picture = job.folder / f"picture.{mime.rpartition('/')[2].replace('jpeg', 'jpg')}"
        picture.write_bytes(data)
        look = f"\nThe picture the instructions mention is the file `{picture.name}` in this folder. Look at it.\n"
    shape = "" if job.tool.answer == "text" else f"\n## What to hand back\n\n{_shape(job)}\n"
    # A step of a flow is handed back with `do`; a tool run by itself, with `use` again.
    again = (f"uv run kit do {sermon.get('id', '')} {job.step}" if job.in_flow
             else f"uv run kit use {job.tool.name} {sermon.get('id', '')}")
    text = (
        f"# {job.tool.title}: {sermon.get('title') or sermon.get('id', '')}\n\n"
        f"Write your answer, and nothing else, to the file `{answer}` in this folder. "
        f"Then run `{again}` so the kit can check it and save it.\n{look}\n"
        f"## What to do\n\n{asked['instructions'].strip()}\n{shape}\n"
        f"## The material\n\n{asked['material'].strip()}\n"
    )
    path = job.folder / "job.md"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def read_answer(job: Job) -> str | None:
    for name in ("answer.md", "answer.json"):
        path = job.folder / name
        if path.exists() and path.read_text(encoding="utf-8").strip():
            return path.read_text(encoding="utf-8").strip()
    return None


def parse_answer(job: Job, text: str) -> dict:
    """Turn an answer into the task's output. A tool whose answers are text has a
    `finish(job, text)` function that reads it; otherwise the answer is the JSON itself."""
    module = tools.module(job.tool)
    if module is not None and hasattr(module, "finish"):
        return module.finish(job, text)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as err:
        raise Refused([f"the answer is not valid JSON ({err})."]) from None


# Doing a step ------------------------------------------------------------------------


def do(flow: flows.Flow | None, step: flows.Step, record: dict, again: bool = False, done: bool = False,
       batch: list[dict] | None = None, args: dict | None = None) -> dict:
    """Do one step for one sermon. Returns {"state": "done" | "waiting" | "refused" |
    "failed" | "not ready", "notes": [...], "job": path of an agent's job file}.

    `batch` is for a task that works on many sermons at once (pushing, building): the
    sermons this one run is for, `record` among them."""
    in_flow = flow is not None
    if in_flow and not again:
        where = flows.state(flow, record)[step.id]
        if where["state"] in ("done", "skipped"):
            return {"state": "done", "notes": [f"already {where['state']}" + (f": {where['why']}" if where["why"] else "")]}
        if where["state"] != "ready":
            return {"state": "not ready", "notes": [where["why"]]}
    if step.is_pause:
        return {"state": "waiting", "notes": [f"a pause: {step.pause.strip()}",
                                               "to ask the church, in the way it chose: uv run kit ask \"...\"",
                                               f"when it has happened: uv run kit pass {record['id']} {step.id} --by WHO",
                                               *(f"and with what they say, {line}" for line in flows.at_approval(flow, step.id))]}
    job = make_job(step, record, args)
    job.in_flow = in_flow
    if batch:
        job.batch = batch
    tool, task = job.tool, job.tool.contract
    if tool.problems or task is None:
        return {"state": "failed", "notes": tool.problems or [f"{tool.name} has no task"]}
    missing = [p for p in task.needs if p not in job.needs]
    if missing:
        return {"state": "not ready", "notes": [f"needs {', '.join(missing)}, which this sermon does not have"]}
    unset = tools.lacking(tool, step.settings)
    if unset:
        return {"state": "not ready", "notes": [f"{tool.name} is not set up.", *unset]}
    if tool.kind == "person" and task.scope == "sermon":
        # A person hands something over for this sermon: it waits until they do.
        wanted = [name for name, spec in tool.takes.items() if spec.get("required") and job.args.get(name) in (None, "")]
        unknown = [name for name in job.args if name not in tool.takes]
        if unknown:
            return {"state": "failed", "notes": [f"{tool.name} does not take '{unknown[0]}'. It takes: {', '.join(tool.takes) or 'nothing'}."]}
        if wanted:
            how = " ".join(f"--{name} PATH" if name == "file" else f"--{name} ..." for name in wanted)
            return {"state": "waiting", "notes": [f"this one is a person's: {tool.takes[wanted[0]]['about']}",
                                                   f"hand it over with: uv run kit do {record['id']} {step.id} {how}"]}
    module = tools.module(tool)
    try:
        if tool.kind == "provider" and tools.does(tool, job.settings) == "program" and not done and read_answer(job) is None:
            # The church's way in is a program. If it fails, the work still has to be
            # done: the agent is given what failed, how to repair it, and the next way.
            try:
                if module is not None:
                    output = module.run_all(job) if task.scope == "collection" else module.run(job)
                else:
                    output = job.through()
                notes = accept(job, output if isinstance(output, dict) else {}, by="tool", in_flow=in_flow)
                return {"state": "done", "notes": notes}
            except WayFailed as failure:
                job.failure = str(failure)
                path = write_job(job, prepare(job))
                return {"state": "waiting", "job": str(path),
                        "notes": [f"{job.provider.title}, the way \"{job.way.name}\", failed: {job.failure}",
                                  f"so this one is now the agent's. What to do is written in {path}"]}
        if tool.kind in ("program", "person"):
            output = module.run_all(job) if task.scope == "collection" else module.run(job)
            notes = accept(job, output or {}, by="tool", in_flow=in_flow)
            return {"state": "done", "notes": notes}
        from . import providers

        if providers.answers_by_program(tool, job.settings) and not done and read_answer(job) is None:
            # The answering provider is a program (a model the kit asks). If it fails, the
            # job falls back to the church's own agent, the default answering provider.
            asked = prepare(job)
            answerer = providers.answerer_of(tool, job.settings)
            way = providers.chosen(answerer, "answering") if answerer else None
            try:
                if way is None or way.kind != "program":
                    raise SystemExit(f"{job.settings['answered_by']!r} has no way in that a program can use to answer.")
                handed = providers.call(answerer, way, "answering", "answer", log=job.log, model=job.settings.get("model") or "",
                                        system=asked["instructions"] + ("" if tool.answer == "text" else "\n\n" + _shape(job)
                                                                        + "\n\nReply with the JSON object and nothing else."),
                                        prompt=asked["material"], image=asked.get("image"))
            except (SystemExit, Exception) as failure:
                said = str(failure) or type(failure).__name__
                title = answerer.title if answerer else job.settings["answered_by"]
                asked["instructions"] = (f"{asked['instructions'].rstrip()}\n\n### {title} could not answer this\n\n"
                                         f"This church has {title} answer this step, and it failed just now:\n\n    {said}\n\n"
                                         "Answer it yourself, as above. Then tell the church (`uv run kit tell`) what failed, so "
                                         "the key or the setting can be put right; the next run asks it again.")
                path = write_job(job, asked)
                return {"state": "waiting", "job": str(path),
                        "notes": [f"{title} failed: {said}", f"so this one is now the agent's. The job is written in {path}"]}
            notes = accept(job, parse_answer(job, handed["text"]), by="agent", model=handed.get("model") or "", in_flow=in_flow)
            return {"state": "done", "notes": notes}
        text = "{}" if done else read_answer(job)
        if text is None:
            if in_flow and again:  # reopen the step, so it waits for the new answer
                record.setdefault("flow", {}).setdefault("steps", {})[step.id] = {"again": records.now()}
                records.save(record)
            path = write_job(job, prepare(job))
            return {"state": "waiting", "job": str(path),
                    "notes": [f"this one is the agent's. The job is written in {path}"]}
        model = job.settings.get("model") or "agent"
        notes = accept(job, parse_answer(job, text), by="agent", model=model, in_flow=in_flow)
        for name in ("answer.md", "answer.json"):  # taken: a later run asks afresh
            answer = job.folder / name
            if answer.exists():
                answer.replace(job.folder / f"accepted-{name}")
        return {"state": "done", "notes": notes}
    except Refused as refused:
        return {"state": "refused", "notes": refused.reasons}
    except NotDone as short:
        for name in ("answer.md", "answer.json"):  # that answer is spent; the next run asks afresh
            answer = job.folder / name
            if answer.exists():
                answer.replace(job.folder / f"accepted-{name}")
        return {"state": "failed", "notes": short.notes}
    except SystemExit as stop:
        return {"state": "failed", "notes": [str(stop)]}
    except Exception as exc:  # a tool failed; say so and let the caller go on to other work
        return {"state": "failed", "notes": [f"{type(exc).__name__}: {exc}", traceback.format_exc(limit=3)]}


def pass_pause(flow: flows.Flow, step: flows.Step, record: dict, by: str, note: str = "") -> str:
    where = flows.state(flow, record)[step.id]
    if where["state"] == "done":
        return "already passed"
    if where["state"] != "ready":
        return f"not reached yet: {where['why']}"
    entry = {"at": records.now(), "by": by}
    if note:
        entry["note"] = note
    record.setdefault("flow", {}).setdefault("steps", {})[step.id] = entry
    flows.close(flow, record)
    records.save(record)
    return "passed"


# Beginning sermons -------------------------------------------------------------------


def start_step(flow: flows.Flow) -> flows.Step | None:
    for step in flows.order(flow):
        tool = flows.tool_of(step)
        if tool and tool.contract and tool.contract.scope == "start":
            return step
    return None


def _find(known: list[dict], match: dict | None) -> dict | None:
    """The record a found sermon already has, by the place it came from or the name of
    the file it arrived as."""
    if not match:
        return None
    for record in known:
        if match.get("place") and (record.get("places") or {}).get(match["place"], {}).get("id") == match.get("id"):
            return record
        if match.get("original") and (record.get("recording") or {}).get("original") == match["original"]:
            return record
        if match.get("planned") and record.get("date") == match["planned"] and (record.get("filled") or {}).get("date", {}).get("tool") == "plan":
            return record
    return None


def _start_job(flow: flows.Flow, job: Job, head: str, hand_back: str) -> Path:
    """Write the agent's job for a tool that begins sermons, in work/_kit/<step>/job.md."""
    asked = prepare(job)
    path = job.folder / "job.md"
    path.write_text(head + f"## What to do\n\n{asked['instructions'].strip()}\n"
                    + (f"\n{hand_back.strip()}\n" if hand_back.strip() else ""), encoding="utf-8", newline="\n")
    return path


def start(flow: flows.Flow, step: flows.Step, args: dict | None = None) -> dict:
    """Run a tool that begins sermons, and write a record for each one it found. A sermon
    that already has a record is refreshed, but only in the pieces this same tool gave."""
    job = make_job(step, None, args)
    job.records = records.every()
    tool, task = job.tool, job.tool.contract
    reasons = [f"{tool.name} does not take '{name}'. It takes: {', '.join(tool.takes) or 'nothing'}."
               for name in job.args if name not in tool.takes]
    reasons += [f"{tool.name} needs --{name}: {spec['about']}" for name, spec in tool.takes.items()
                if spec.get("required") and job.args.get(name) in (None, "")]
    unset = tools.lacking(tool, step.settings)
    if unset:
        reasons += [f"{tool.name} is not set up."] + unset
    if reasons:
        raise Refused(reasons)
    module = tools.module(tool)
    # A tool that begins sermons may let the agent do the provider's part only when it
    # says how the agent hands the result back (`hand_back`). Otherwise its way in must be a program.
    hand_back = getattr(module, "hand_back", None)
    if tool.kind == "provider" and tools.does(tool, job.settings) != "program" and hand_back is None:
        raise Refused([f"{tool.name} begins sermons, so its way in to {job.provider.title} must be a program. The way "
                       f"chosen, {job.way.name if job.way else 'none'}, is not: `uv run kit provider {job.provider.name}` lists the ways."])
    try:
        found = module.start(job)
    except AgentsJob as asked_of_agent:
        path = _start_job(flow, job, f"# {tool.title}\n\n", str(asked_of_agent))
        raise Refused([f"This one is the agent's: {tool.name} goes through {job.provider.title} by the way \"{job.way.name}\".",
                       f"What to do is written in {path}"]) from None
    except WayFailed as failure:
        # The work still has to be done: the agent is told what failed, how to repair it,
        # and the next way the church set up.
        job.failure = str(failure)
        path = _start_job(flow, job, f"# {tool.title}: the way in failed\n\n"
                          f"Nothing was brought in. When it works again, run `uv run kit start {flow.name}`: it brings in what is new.\n\n",
                          hand_back(job) if hand_back else "")
        raise Refused([f"{job.provider.title}, the way \"{job.way.name}\", failed: {job.failure}",
                       f"so this is now the agent's. What to do is written in {path}"]) from None
    used = {r["id"] for r in job.records}
    added = updated = 0
    touched: list[dict] = []
    at = records.now()
    for item in found:
        pieces = {k: v for k, v in item["pieces"].items() if v not in (None, "", [], {})}
        reasons = check_output(task, task.gives, pieces)
        if reasons:
            raise Refused([f"{tool.name}: {r}" for r in reasons])
        record = _find(job.records, item.get("match"))
        fresh = record is None
        if fresh:
            # With no date or title yet, the id is a stand-in (today's date) until both are known.
            day = pieces.get("date") or datetime.now(ZoneInfo(job.church["church"]["timezone"])).date().isoformat()
            record = {"id": records.new_id(day, pieces.get("title") or "sermon", used),
                      "flow": {"name": flow.name, "steps": {step.id: {"at": at, "tool": tool.name, "by": "tool"}}}}
            if not pieces.get("title") or not pieces.get("date"):
                record["flow"]["stand_in_id"] = True
            used.add(record["id"])
            job.records.append(record)
        before = json.dumps(record, sort_keys=True)
        by = "person" if tool.kind == "person" else "tool"
        for piece, value in pieces.items():
            mine = (record.get("filled") or {}).get(piece, {}).get("tool") == tool.name
            if not fresh and piece not in ("places",) and records.has(record, piece) and not mine:
                continue  # someone else's: a person's word, or another tool's work
            records.put(record, piece, value, by=by, tool=tool.name, at=at)
        if fresh or json.dumps(record, sort_keys=True) != before:
            records.save(record)
            touched.append(record)
            added, updated = added + fresh, updated + (not fresh)
    return {"added": added, "updated": updated, "records": touched}


# Running what code can ---------------------------------------------------------------


def on_flow(flow: flows.Flow) -> list[dict]:
    """The sermons on a flow. A hidden sermon is left out: nobody is working on it. For
    a flow that runs for the church as a whole, its current run."""
    if flow.on == "church":
        run = records.run_of(flow.name)
        return [run] if run else []
    return [r for r in records.every(include_hidden=False) if (r.get("flow") or {}).get("name") == flow.name]


def go(flow: flows.Flow, sermons: list[dict], show=print) -> dict:
    """Do every step that is ready and that code can do, for each sermon, until nothing
    more can run without an agent or a person. A step that works on many sermons at once
    (pushing them, building the website) runs once, for all that are ready for it.
    Returns what is left waiting."""
    ran = failed = 0
    stuck: set[tuple[str, str]] = set()  # (sermon, step) that did not finish in this run
    current = list(sermons)

    def ready(record: dict, together: bool) -> list[flows.Step]:
        out = []
        for step_id, where in flows.state(flow, record).items():
            step = flow.steps[step_id]
            if where["state"] != "ready" or (record["id"], step_id) in stuck or flows.doer(step) != "code":
                continue
            if (flows.tool_of(step).contract.scope == "collection") == together:
                out.append(step)
        return out

    while True:
        for index in range(len(current)):
            while True:
                record = current[index] = _reread(current[index])
                steps = ready(record, together=False)
                if not steps:
                    break
                step = steps[0]
                show(f"{record['id']}: {flows._label(step)}")
                result = do(flow, step, record)
                for note in result["notes"]:
                    show(f"  {note}")
                if result["state"] == "done":
                    ran += 1
                else:
                    stuck.add((record["id"], step.id))
                    failed += result["state"] in ("failed", "refused")
        batches: dict[str, list[dict]] = {}
        for index in range(len(current)):
            record = current[index] = _reread(current[index])
            for step in ready(record, together=True):
                batches.setdefault(step.id, []).append(record)
        if not batches:
            break
        step_id, batch = next(iter(batches.items()))
        step = flow.steps[step_id]
        show(f"{batch[0]['id'] if len(batch) == 1 else f'{len(batch)} sermons'}: {flows._label(step)}")
        result = do(flow, step, batch[0], batch=batch)
        for note in result["notes"]:
            show(f"  {note}")
        if result["state"] == "done":
            ran += 1
        else:
            stuck.update((r["id"], step_id) for r in batch)
            failed += result["state"] in ("failed", "refused")
    waiting: list[tuple[str, str, str]] = []
    for record in current:
        for step_id, where in flows.state(flow, record).items():
            if where["state"] in ("ready", "blocked"):
                step = flow.steps[step_id]
                who = "code (it did not finish)" if flows.doer(step) == "code" and where["state"] == "ready" else flows._DOERS[flows.doer(step)]
                waiting.append((record["id"], step_id, where["why"] if where["state"] == "blocked" else who))
    return {"ran": ran, "failed": failed, "waiting": waiting}


def _reread(record: dict) -> dict:
    """The record as it is on disk now. Its id may have changed when it got its title."""
    if records.path_for(record["id"]).exists():
        return records.read(record["id"])
    original = (record.get("recording") or {}).get("original")
    for other in records.every():
        if original and (other.get("recording") or {}).get("original") == original:
            return other
    return record
