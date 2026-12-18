# What this work depends on

Last checked: 2026-12-17, taking in ChurchKit 0.5.0.

## The agent

Meta's Muse (Providence Bot), with its own computer, browser, mailbox and
secure store, and a schedule. The weekly flow is `flows/weekly.toml`; the
agent is the language model for `read-transcript` and `write-posts`
(`answered_by = "agent"`, no Gemini key). Approval is by email: the agent
emails one proposal to the church mailbox and posts nothing until the owner
replies from that mailbox. Only replies from the church mailbox count.

## Accounts

| Account | Belongs to | Used for | If the sign-in is lost |
| --- | --- | --- | --- |
| Church Google account | the church | upload form, Drive folders, mailbox, YouTube channel | reset by the owner; no 2-step verification, by the owner's decision (shared account) |
| Spotify for Creators | the church | the podcast show | password saved for the browser; emailed code to the church mailbox as fallback |
| Facebook Page + Meta app | the church | the Page and its posting token | owner signs in as the profile with full control of the Page |
| GitHub organisation | the church | this repository and the website | reset by email to the church mailbox |
| Agent mailbox | the agent | submission notices, proposal emails | the agent product's own account |

## Connections and keys

### Repository token (send)

- What it can do: save files to this repository, and nothing else.
- Ends: within a year of 2026-12-13; renew when sends start failing with 401.
- Used by: `send`, both flows' `publish` step.
  `git push` does not work from the agent's machine (no credential, SSH
  blocked) and the built-in GitHub connection asks for approval every save.
- Where it lives: the agent's secure store (`custom.github-sermonkit`),
  swapped in as a bearer header; the agent never sees it. Another agent
  sets `SERMONS_TOKEN` in its environment instead.
- To make it again, with the owner signed in to GitHub as the organisation
  owner: profile picture, Settings, Developer settings, Personal access
  tokens, Fine-grained tokens, Generate new token. Resource owner: the
  church organisation. Repository access: only this repository.
  Permissions: Contents, read and write. Then register it in the agent's
  secure store for api.github.com as a bearer header (the owner types it
  into the secure entry page; never into chat).

### Facebook Page token (post-facebook-page)

- What it can do: post videos to the church Page, read its engagement.
- Ends: expected never; stops if the profile loses full control of the
  Page, the app is removed, permissions are revoked, or the profile
  password changes and tokens are invalidated.
- Used by: `custom/tools/post-facebook-page`, the weekly flow's `facebook` step.
  The built-in connection asks for approval every post; the browser route
  errored repeatedly. Confirm posts with the connection afterwards.
- Where it lives: the agent's secure store (`custom.facebook-page`),
  bearer header. Another agent sets `FACEBOOK_PAGE_TOKEN` instead.
- To make it again, with the owner signed in as the profile with full
  control of the Page: the Page is not in the business portfolio (adding
  it would pull in Instagram, require agreeing to terms, and drop other
  people's access; owner decision 2026-12-13), so do not use a system
  user. In Graph API Explorer, choose the church's existing Meta app,
  get a user token with `pages_manage_posts`, `pages_read_engagement`,
  `pages_show_list` for this Page only, then query the Page with
  `fields=access_token,name` and register that Page token in the secure
  store for graph.facebook.com, graph-video.facebook.com and
  rupload.facebook.com as a bearer header.

### Drive mover deployment address

- What it can do: move one named file from the upload folder to the done
  folder, nothing else. See `custom/tools/drive-mover/README.md`.
- Where it lives: a private file on the agent's machine, backed up in a
  private unshared file in the church Drive. Never in this repository.
  The secure vault cannot hold it (path-segment credential returned 404
  three times).
- To make it again: follow `custom/tools/drive-mover/README.md` "Rebuilding it
  from scratch". The agent reads the address off the deployment page and
  stores it itself; never ask the owner to copy it.

### Saved browser sign-ins

Church Google, Facebook and Spotify passwords are saved in the agent's
secure store for its browser. YouTube: switch to the church channel
identity first, never create a channel. Spotify: "Log in with a password".

## Programs on the agent's machine

- `uv` (installed with pip; not on PATH by default on Muse, it is in the
  agent's tools folder), then from the repository top:
  `uv sync --extra transcribe`.
- `ffmpeg` 8.1.2.
- Transcription model large-v3-turbo, cached on the machine and loaded
  offline. Downloading it by name opens many parallel connections and
  floods the owner with approval cards; fetch the model file in one
  single connection into the cache instead (see `agent/hurdles.md`).
- Slide assets are in `resources/custom-slide-church/`; rebuild with
  `python3 custom/tools/slide-church/rebuild_assets.py` if they are lost.

## Kept outside the repository

| What | Where | How to get it again |
| --- | --- | --- |
| Each week's original recording | church Drive: upload folder, then done folder | the owner submits the form, or emails it |
| Drive mover address backup | private unshared file in church Drive | read it back and restore the agent's private file |
| Agent helper backups | private unshared zip in church Drive | restore the custom-connector helpers |
| Transcription model | agent machine cache | single-connection download, above |

## What starts the work each week

A script bound to the upload form emails the agent's mailbox on each
submission (fixed text, no answers copied in). An hourly check on Sundays
and Mondays is the backstop, and sends one next-morning reminder if a
proposal is waiting (any day, at or after 8:00 AM church time). The agent
then starts the weekly flow itself: fetch the recording and details, then
`uv run kit start weekly` after fetching the submission with
`custom-fetch-submission` (see its prompt.md). The proposal email is the
flow's `propose` step (`custom-send-proposal`).
Never run `uv run kit go --start` without `--flow`: it would also run the
website flow's podcast import.

## After the flow finishes

Filing is the flow's `file` step (`custom-drive-mover`, task
`custom-file-the-recording`, piece `custom-filed`), before `publish` so
the note of it is sent with the rest; if the move fails, publish anyway
and the step is tried again next run. After `publish`, the agent opens
the sermon's page and checks it plays, writes the run log in
`agent/log/`, and saves any log/notes change with
`send` after `uv run kit check` reports
0 errors. Every push rebuilds the live website.

## Starting again from nothing

1. Clone this repository. Install uv and ffmpeg; `uv sync --extra transcribe`.
2. Read `AGENTS.md`, `agent/decisions.md`, `agent/hurdles.md`, this file,
   and the newest `agent/log/`. Run `uv run kit flows` and `uv run kit next`.
3. With the owner: reconnect the church Google account, Facebook and
   Spotify sign-ins; remake the two tokens by the steps above.
4. Restore or redeploy the drive mover; restore the model cache.
5. First sermon is a live test with the owner watching.

- The church's Meta app (Providence Fellowship) was switched from
  In development to Live on 2026-12-18, so posts it makes to the Page
  are seen by everyone, not only people with a role on the app. No App
  Review was requested; the app stays the church's alone. The one
  missing requirement was a privacy policy URL: the owner's
  `PRIVACY.md` in this repository, linked from the app's Basic settings
  (not from the church website). After the switch the Page token was
  checked read-only and still read the Page back.
