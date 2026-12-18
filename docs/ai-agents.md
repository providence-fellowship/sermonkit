# Working with an AI agent

The kit is designed for an AI agent to run. This page says which work needs one, what
kind suits which church, what to tell it, and exactly how an agent does one of the
kit's jobs.

## Which work needs an agent

| Work | Needs |
| --- | --- |
| Levelling, cutting, transcribing, slides, videos, subtitles, checking the data, building the website | Nothing but a computer. These are programs. |
| Reading a transcript (summary, topics, passage, title), writing posts, reading a title off a slide | A language model: the agent itself, which is what the kit uses unless the church chooses otherwise, or a free Gemini key with no agent at all. |
| Posting to YouTube, a podcast host or Facebook | An agent with a signed-in connection or browser, or a person doing it by hand. |
| A slide with its own artwork | An agent that can make pictures. |
| Setting the whole thing up for someone who is not technical | An agent with its own computer and browser. |

So an agent is not required to run ChurchKit. A person can run every command, and a
schedule can run the ones that are programs. An agent is the easiest way to do the steps
that take judgement or a signed-in account, and it is the only way most people will
want to do the set-up.

## Two kinds of agent

**A coding agent on your own computer.** You open the church's folder in it and ask it
to do the work. It uses your machine, your files and your connection, so it can
transcribe on your graphics card and download from YouTube. It works when you ask.

**An agent with its own computer,** such as Meta's Muse or xAI's GrokBot. It has a
machine, a browser and often an email address of its own, and it can work when nobody is
there. It is the kind that can take over a church's whole week, and the kind
[Start here](start.md) is written for. Each has its quirks, which we write down:
[Notes for Meta's Muse](with-muse.md), [Notes for xAI's GrokBot](with-grokbot.md).

## What to tell it

Everything an agent needs is in the repository. Point it there:

> Read `AGENTS.md` at the top of this repository and follow it. Then run
> `uv run kit next` and do the steps that are yours.

`AGENTS.md` tells it what the repository is, what it may change, the rules it must keep,
and when to stop and ask a person. Each flow's page in `flows/` tells it the job.

Useful things to ask of it:

- "Do this week's sermon. The recording is at ..."
- "The speaker on last Sunday's sermon is wrong. It was Daniel Okafor."
- "We want to start posting to Facebook as well. Set it up as the kit's page for
  Facebook says, change the flow and show me its page."
- "You did that by hand. Make it a tool and use the tool from now on."
- "Tell me what you checked and what you did not."

## How an agent does one of the kit's jobs

Some tools are the agent's. The kit never calls the agent; the agent calls the kit, in
three moves.

**1. Ask for the job.**

```sh
uv run kit do latest posts
```

```
  this one is the agent's. The job is written in work/2026-03-08-the-good-shepherd/posts/job.md
Waiting.
```

**2. Do it.** The job file says what to do, gives the material to do it with, and gives
the exact shape of the answer:

```markdown
# Write the posts: The Good Shepherd

Write your answer, and nothing else, to the file `answer.json` in this folder. Then run
`uv run kit do 2026-03-08-the-good-shepherd posts` so the kit can check it and save it.

## What to do

Write what Grace Community Church posts with this sermon, once for each of these
places: youtube, facebook.
...

## What to hand back

A JSON object with these keys. Use `null` for anything you could not find or do; never
guess.

- `wording`: The title and words to post in each place, written from the transcript.
...

## The material

### Title

The Good Shepherd
...
```

The agent writes its answer beside the job:

```json
{
 "wording": {
  "youtube": {"title": "The Good Shepherd | John 10:1-18", "words": "In this sermon ..."},
  "facebook": {"title": "The Good Shepherd | John 10:1-18", "words": "This Sunday ..."}
 }
}
```

**3. Hand it in.** The same command again:

```sh
uv run kit do latest posts
```

```
  wording: saved
Done.
```

The kit checks the answer against the task's contract before anything is saved. An
answer that does not fit is refused, with the reason, and nothing is written:

```
  'summary' is not something 'Write the posts' gives. It gives: wording.
Refused: the answer does not fit the task's contract. Nothing was saved.
```

Correct the answer and run the command again.

### What an agent must keep to

- **Do the job the job describes.** The description belongs to the tool, and it is the
  same for every agent, so the church gets the same kind of summary whoever writes it.
  Do not add to it, improve on it, or ask the person how they would like it done.
- **Never guess.** What cannot be found is `null`. The kit treats that as "not found" and
  leaves the piece for another step or a person. For the one thing a step is there to
  give (a summary, from the reading step), `null` means the step is not done; say what
  stopped you.
- **Use only the material.** A summary or a post adds nothing the preacher did not say.
- **Some jobs ask for text, not JSON.** The reading step asks for `answer.md` in a
  written form the job sets out. The job always names the file.
- **Some jobs hand back a file.** A slide is saved as a picture, and the answer gives
  its path.
- **A job with nothing to hand back** is finished with
  `uv run kit do SERMON STEP --done`.

### What the record keeps

Every piece an agent gives is noted in the sermon's record as given by an agent, with
the tool and the time. Set `model` in the tool's settings to have the agent's model name
saved as well:

```toml
# config/read-transcript.toml
model = "the agent's model name"
```

`uv run kit show SERMON` shows who gave each piece.

## With no agent: Gemini

The thinking steps are the agent's unless the church chooses otherwise. The agent is a
provider like any other, [the church's agent](providers/agent.md), which offers the
service `answering` with nothing to set up, and `answered_by = "agent"` is the default.
Gemini is optional.

`read-transcript`, `write-posts` and `read-picture` can be answered instead by Google's
Gemini, which the kit calls itself. The same job goes to it and the same checks are made
on the answer.

```toml
# config/read-transcript.toml
answered_by = "gemini"
```

Gemini is a provider that offers the service `answering`
([Providers and ways in](providers-and-ways-in.md)); `answered_by` names it. It needs a
free key ([Settings](settings.md), "Keys"), and `config/gemini.toml` holds the model to
ask. With it, those steps become ones a program can do, and `uv run kit go` runs them
with nobody there. When it fails, the step falls back to the agent, with what failed
written at the top of the job.

An agent can use this too, to save its own effort on long transcripts. That is the
church's choice; write it in `agent/decisions.md`.

## An agent uses tools, and builds the ones that are missing

An agent working in the kit does not do the church's work by hand. Every action goes
through a tool: one of the kit's, one the church already has in `custom/`, or one the
agent writes then and there, in the kit's own format, and uses from that day on
([Make your own](custom.md)). If it had to work something out by hand once, to learn
how a site or a service behaves, it turns what it learned into a tool before the next
time. When a tool falls short the agent improves the tool; it does not finish the job
around it.

That is a rule in `AGENTS.md`, not a preference, and it is worth holding an agent to:

- A tool does the same thing every week, with nobody watching. An agent working by
  hand does it a little differently each time.
- The kit checks what a tool hands back, and the flow names it, so the church can see
  how its work is done.
- The work survives a change of agent. It is in the repository, not in one agent's
  memory.
- What one church's agent builds well can be given back to the kit for every church.

If you see an agent work something out afresh every week, or run the same string of
commands, ask it: "Make that a tool, name it in the flow, and use it from now on."

**Getting in to an outside system is written down too.** Each system the work reaches
(GitHub, YouTube, Spotify, Facebook, email) is a provider, with every way of getting in
to it: a program that uses a key, the agent's own connection, or the system's website,
with what the agent will see written out in order
([Providers and ways in](providers-and-ways-in.md)). A program is steadier week to
week. The website needs nothing set up but a sign-in. An agent weighs them for your
church, and a program is only the better choice when the agent can make the key itself,
or walk you through it with little for you to do. What the agent learns there it writes
in the church's own notes on that provider, so it does not learn it twice.

Each provider has a page ([The providers](providers.md)) that says which way in to
choose, what to have ready, what to ask your agent to do, and exactly where it will stop
and hand over to you. Hand your agent the page for the system you are setting up.

**An agent finds a way itself before it asks you.** When something blocks it, it tries
another way, reads the error, reads the provider's page and the notes kept on it, and
asks you only when nothing else is available: for a password typed into a sign-in page,
a code from your phone, terms in your name, or a yes. When it does need you in its
browser, it leaves that screen in front and waits.

**When the way in fails, the work still gets done.** The agent repairs it if it can.
If it cannot, it uses another way you have set up, and tells you that it did and what
needs fixing.

**Where more than one way can do a job, the choice is yours.** At set-up, when a flow
changes, and when an update brings a new tool or a new way in, the agent tells you what
the choices are, what each would ask of you, and which it recommends. It asks only where you would
feel the difference. If it has chosen something for you that you were not asked about,
ask it what the other ways were.

## When the kit is updated

Each version of the kit has an entry in `CHANGELOG.md`, and the church's copy records
the version it has taken in. An agent is told by the kit itself when the two differ,
the next time it works, whoever did the update. It then reads what changed, does
anything the entry says a church has to do, looks over the church's flows for what the
new version could improve, and comes to you with a short account and its
recommendations. Nothing about how your sermons are handled changes until you say yes.

You should not have to explain a new version to your agent. If it has not mentioned
one, ask: "Run `uv run kit version` and tell me what is new for us."

## What an agent writes down

An agent working for a church keeps what it learns in `agent/` in the repository:
decisions, snags and the way round them, what the work depends on outside the
repository, and a log of each run. How the work is done is not written there; it is the
flow. `agent/README.md` has the formats, and the reason is simple: the church must be
able to change agents, and anyone helping must be able to see what was done.
