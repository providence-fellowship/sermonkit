# The providers

A provider is one outside system the church's work reaches: where its files are kept, where its sermons are posted, how its people are told things. It says what the system can be asked to do, and every way of getting in to it. [Providers and ways in](providers-and-ways-in.md) explains how they work and how a church chooses a way in.

Each provider has a page of its own: what it is for, which way in to choose, what to have ready, what to ask the agent to do and what only a person can do, and then its ways in and settings. `uv run kit providers` prints the list with the way in this church chose, and `uv run kit provider NAME` everything about one.

## By what they give

Each provider offers one or more **services**, and a service is the same thing whichever provider gives it: a tool asks for the service, and the church's settings say which provider that is.

### Publishing

`posting`. Putting a sermon up where people watch or listen, or finding one put up already, and bringing back its link. Its actions: `find`, `post`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [Facebook](providers/facebook.md) | The church's Facebook Page, where a sermon's video is put up as a post. | `posting.post`, `posting.find` |
| [Spotify](providers/spotify.md) | Spotify for Creators, where the church's podcast is hosted and each sermon is put up as an episode. Spotify also publishes the podcast's feed, which other podcast apps read. | `posting.post`, `posting.find` |
| [YouTube](providers/youtube.md) | The church's YouTube channel, where a sermon's video is put up. | `posting.post`, `posting.find` |

### Importing

`importing`. Bringing in sermons that are already posted somewhere: the list of what is there, and each one's recording. Its actions: `fetch`, `list`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [A podcast's feed](providers/podcast.md) | Any podcast, read through its feed: the public address every podcast host publishes, which lists each episode with its audio file. It is how sermons that are already posted to a podcast are brought in, whichever host the church uses. Nothing can be posted through a feed; posting is the host's own provider (Spotify has one). | `importing.list`, `importing.fetch` |
| [YouTube](providers/youtube.md) | The church's YouTube channel, where a sermon's video is put up. | `importing.list`, `importing.fetch` |

### Storage

`storage`. Folders of the church's own where recordings are kept: one they arrive in, and one they are moved to when the work on them is done. Its actions: `fetch`, `file`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [Google Drive](providers/drive.md) | The church's Google Drive, where recordings are dropped into a folder to be taken in, and moved to another folder once the sermon is done. | `storage.fetch`, `storage.file` |

### Repository

`repository`. The church's own copy of its files, kept where others can read it and where its history is held. Its actions: `send`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [GitHub](providers/github.md) | Where the church's repository is kept: its sermon data, flows, settings and the agent's notes. Sending a change there is what saves the church's work, and GitHub then rebuilds the website. | `repository.send` |

### Notifying

`notify`. Telling the church something, asking it something and waiting for the answer, and taking requests from its people. Its actions: `ask`, `requests`, `tell`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [The agent's own chat](providers/chat.md) | The conversation the church already has with its agent. The simplest way to tell the church something or to ask it something, and the one every agent has. It only reaches a person when they next open the chat. | `notify.tell`, `notify.ask`, `notify.requests` |
| [Email](providers/email.md) | Email between the agent and the church's people. It reaches a person wherever they are, and the thread is a record of what was asked and what was answered. An email's sender can be faked, so who may ask for what is the church's rule, not the email's word. | `notify.tell`, `notify.ask`, `notify.requests` |

### Answering

`answering`. Doing a thinking step's job in the agent's place: the same instructions and material the agent would be given, sent to a language model, and its answer checked the same way. Its actions: `answer`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [Google Gemini](providers/gemini.md) | A language model from Google that a program can ask. It answers the thinking steps (reading a transcript, reading a picture, writing the posts) in the agent's place, for a church with no agent or one that wants to save its agent's effort. Its free tier is enough for a church's week. | `answering.answer` |

## A provider of the church's own

A church can make providers of its own in `custom/providers/`, called with `custom-` in front of their names ([Make your own](custom.md#a-provider)). One with a `guide.md` beside its `provider.toml` gets a page the same way, written by `uv run kit reference` as `README.md` in its own folder, where GitHub shows it.
