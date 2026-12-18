# config/

This church's settings for each tool, one file a tool: `config/<tool>.toml`. The
website's are `config/sermon-index.toml`. A tool the church made for itself is called
with `custom-` in front, so its file is `config/custom-<name>.toml`.

How the church gets in to each outside system is a file named for its provider:
`config/youtube.toml`, `config/github.toml`, `config/podcast.toml`. It holds the way in
the church chose (`way`), any to fall back on, and the provider's own settings, such as
the playlist or feed sermons are brought in from. `config/notify.toml` and
`config/requests.toml` say how the church is told and asked things.

A file named `config/<tool>.prompt.md` is a prompt of the church's own for a tool an
agent does, used in place of the tool's. Most churches have none.

A tool ships with defaults that suit most churches. A file here holds only what this
church sets differently, and what a tool or a provider had to ask the church (a podcast
feed's address, how the church's posts should sound). A tool with no file here runs on its
defaults.

- `uv run kit tools` lists every tool and whether it is set up, and
  `uv run kit providers` every provider and the way in chosen.
- `uv run kit tool NAME` shows one tool's settings, what each means, where the value in
  force came from, and what set-up is still to do.
- `docs/settings.md` explains this folder and `church.toml`.

Everything here is public once it is pushed. Never write a password, a key, a sign-in
code, an email address, a phone number or a private link in these files. Keys go in
`.env` (which is never pushed) or in the machine's own environment.
