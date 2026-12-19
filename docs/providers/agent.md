# The church's agent

The AI agent the church runs the kit with, doing the thinking steps itself: reading a
transcript (summary, topics, passage, title), reading a picture, and writing the posts.
It is what the kit uses for those steps unless the church chooses otherwise, and it needs
nothing set up. A church that runs the kit with an agent already has it. (A few jobs, such
as designing a slide, are always the agent's, and have no other provider to choose.)

The kit writes each job to `work/<sermon>/<step>/job.md`: the instructions, the material,
and the exact shape of the answer. The agent writes its answer beside it, and the kit
checks the answer against the task's contract before it saves anything. `uv run kit next`
lists the jobs waiting. [Working with an AI agent](../ai-agents.md) shows one from start
to finish.

## Which way in to choose

There is one, **`itself`**, and nothing to choose. A thinking tool uses it when its
`answered_by` is `agent`, which is the default, so a church that has never touched the
setting is already using it.

Choose a model instead, such as [Google Gemini](gemini.md), only for a step the church
wants answered without its agent: a schedule that runs with nobody there, a church with no
agent at all, or an agent whose plan is too small for a year of long transcripts. That is
`answered_by = "gemini"` in the tool's settings, one tool at a time
([Settings](../settings.md#who-answers-a-thinking-step)). When the model fails, the step
comes back to the agent, so the agent stays the fallback either way.

## What to have ready

Nothing to set up. Only an agent that can read and write files in the church's repository
and run its commands, which is what runs the kit at all.

Know roughly what a week costs it. The longest job is reading the transcript: an hour of
preaching is about 15,000 words of reading for the agent, once. Writing the posts and
reading a picture are small. A week with one sermon is a handful of jobs.

## What to ask your agent to do

> Do this week's thinking steps yourself, as the kit's jobs say.

For the agent: `uv run kit next` lists what is yours. For each, `uv run kit do SERMON STEP`
writes the job; do exactly that job, write the answer and nothing else to the file it
names, and run the same command again. If the kit says "Refused", read the reasons,
correct the answer and run it again. Leave `answered_by` as it is.

## What only a person can do

Choose the agent and its plan, and pay for one if the church chooses a paid plan. The kit
itself never needs one. Decide, with the agent, whether any step should be answered by a
model instead.

## Traps

- **An agent on a free or small plan.** It may be slow, or stop for the day partway
  through a long transcript. Nothing is lost: the job waits in `uv run kit next` until the
  agent comes back to it. If it happens every week, give `read-transcript` to a model
  ([Google Gemini](gemini.md)) and keep the shorter steps with the agent.
- **A schedule with nobody there.** A timer can run every step a program can do, but a
  job for the agent waits until the agent next runs. For a flow that must finish by itself,
  the thinking steps need a model ([Running it on a schedule](../on-a-schedule.md)).
- **Doing the job its own way.** The job's instructions belong to the tool. The agent does
  not reword a summary, choose topics or lay out a slide by its own taste; what a church
  may change is the tool's settings (`uv run kit tool NAME`).
- **`model` with the agent** is only a label saved with each answer, such as the agent's
  own model name. It does not change who answers.

## Reference

This part is written from `providers/agent/provider.toml` by `uv run kit reference`. `uv run kit provider agent` prints the same, with the way in this church chose and what is still to set up.

The provider is `agent`. The AI agent the church runs the kit with. It answers the thinking steps itself (reading a transcript, reading a picture, writing the posts) unless a tool's `answered_by` names another provider. Every church that has an agent has this, with nothing to set up.

### What it gives

**Answering** (`answering`). Doing a thinking step's job: reading a transcript, reading a picture, writing the posts. The church's agent does it unless a tool's `answered_by` names a model to ask in its place; either way the same instructions and material are given, and the answer is checked the same way. **The kit uses the church's agent for this unless the church chooses another provider; nothing has to be set up for it.**

- **`answering.answer`:** Do a step's job from its instructions and material, and hand back the answer in the shape the job asks for. Hands back: The answer, in `answer.json` or `answer.md` in the step's folder in `work/`, which the kit checks against the task's contract.

### Ways in

In the order they are preferred. The church chooses one, as `way` in `config/agent.toml`, and may list others it has set up and checked as `fallback`.

- **`itself`** (instructions for the agent, in `providers/agent/itself.md`). The kit writes the job to `work/<sermon>/<step>/job.md`, and the agent does it and writes its answer beside it. `uv run kit next` lists the jobs waiting. *Needs:* Nothing to set up: an agent that can read files, run commands and write files in the church's repository.
