# Decisions

How Providence Fellowship's sermon work is done: what was decided, why, and by whom.
Newest last. "The owner" is the church member who hands over recordings and approves
posts.

## 2026-12-13: The owner approves every post

Decided by: the owner.
Why: nothing goes out under the church's name unseen.
What changes: each place is staged and the agent stops before the final button. The
owner may waive it for a week; on 2026-12-13 they waived it for Spotify.

## 2026-12-13: All work happens on the agent's machine

Decided by: the owner.
Why: the agent once tried to fetch a large file through the owner's computer.
What changes: never run anything on the owner's computers.

## 2026-12-13: One video file for every place

Decided by: the agent (Grok's bot).
Why: Spotify rejected a file that YouTube accepted, because its keyframes were too far
apart.
What changes: 30 frames a second, a keyframe every 10 seconds. See
`agent/tools/sermon-slide/README.md`.

## 2026-12-13: The Facebook post does not name the speaker

Decided by: the owner, after rejecting two drafts.
Why: the post is about the sermon, in the church's voice.
What changes: see "Facebook post" in `agent/flow.md`.

## 2026-12-13: The site is served from this repository

Decided by: the owner.
Why: the church moved to Sermon Kit's current layout.
What changes: https://sermons.providencefellowship.org is served from this repository,
which was renamed `sermonkit`. The older repository no longer serves it.

## 2026-12-13: Sermons are handed over through the upload form

Decided by: the owner.
Why: the details and the recording arrive together, in one place, and only the church
account can open the form.
What changes: the owner submits the private Sermon Upload form each week (anchor verse,
preacher, sermon title, audio upload) instead of sending a message and uploading to a
Drive folder. See "What is handed over" in `agent/flow.md`.

## 2026-12-13: Proposals and approvals happen by email

Decided by: the owner.
Why: the owner does not keep the agent's chat open or its app signed in, but does keep
the church mailbox signed in on their phone, so email is the channel that will
actually be seen.
What changes: each week the agent prepares everything as `agent/flow.md` describes,
then emails the owner the details and waits for their go-ahead in that thread before
posting. Follow-up, corrections and changes to the flow are settled by email and
written back into `agent/`. This stays until the owner says they are confident enough
to drop the weekly go-ahead.

## 2026-12-13: Church accounts are used for posting

Decided by: the owner.
Why: personal accounts ask their owner to approve each new sign-in, and the work
should belong to the church when people change.
What changes: the church's own accounts are ready and are what the agent posts with
(the upload form and folder, the church mailbox for sign-in codes, the YouTube
channel, Spotify for Creators, and the Facebook Page), replacing the personal
accounts used on the first run.

## 2026-12-13: The agent runs the weekly work and writes the summaries

Decided by: the owner.
Why: an agent now does this work, and there is no Gemini key on the repository.
What changes: `church.toml` sets `[weekly] run_by = "agent"` and
`[inference] provider = "agent"`, replacing `"actions"` and `"gemini"`.

## 2026-12-13: Zero approval cards a week; build tools around them

Decided by: the owner.
Why: the weekly flow is approved by email; app approval cards on top of that
are friction the owner will not accept, and several cannot be given a lasting
allow at all.
What changes: where a built-in connector insists on a fresh card for a weekly
step, the agent builds a small scoped tool around it instead (as already done
for repository pushes). Known card sources to tool around: moving the
original recording in Drive, and posting to the Facebook Page. Every such
hurdle and its tool are recorded in the hurdles log.

## 2026-12-13: Push every file change to the repository

Decided by: the owner.
Why: work that only exists on the agent machine is lost work; the repository
is the record future agents and the church rely on.
What changes: every change to a repository file is committed and pushed as
soon as it is made, after the sermon check reports 0 errors. Binary assets
that the push helper cannot carry stay local and are documented as such.

## 2026-12-15: Moved to Sermon Kit 0.2; the weekly flow is a flow file

Decided by: the owner.
Why: the kit was rebuilt around tasks, tools and flows; `agent/flow.md` is
no longer read by anything.
What changes: the agreed weekly work is now `flows/weekly.toml` (form or
email handover, transcribe, read with whole_service, slide options, posts,
one email approval pause, cut, level, subtitles, video, YouTube, Spotify,
Facebook, publish). How each step is done here moved into `config/` for
each tool. The church's own tools moved to `tools/slide-church`
(make-a-slide), `tools/post-facebook-page` (post-to-a-place) and
`tools/publish-github-api` (publish-the-data, replacing push-to-github
because git push does not work from the agent's machine). Filing the
original recording is not a step (no kit task moves a file): the agent
runs the drive mover itself after the flow, as `agent/setup.md` says.
The slide step gives one picture: options are rendered, the first choice
is the sermon's picture, the others go on the approval email, and a
different pick is set with `uv run kit set SERMON picture ...` before the
video is made. `agent/flow.md` is deleted.
Changed: `flows/weekly.toml`, `config/*.toml`, `tools/slide-church/`,
`tools/post-facebook-page/`, `tools/publish-github-api/`,
`tools/drive-mover/`, `resources/slide-church/`, `agent/setup.md`.

## 2026-12-15: Keep the website flow; never go --start without --flow

Decided by: the owner.
Why: all 374 existing sermons are on the website flow, and removing it
warns about every one. But the weekly flow posts the sermon itself, so
importing from the podcast could make a second record for one sermon.
What changes: `flows/website.toml` stays, `since = "2026-12-14"` in
`config/import-podcast.toml` (the day after the latest sermon already in
the data) so an import can only bring in newer sermons, and
`uv run kit go --start` is never run without `--flow`. The weekly flow
starts with `uv run kit start weekly ...` and needs no --start.
Changed: `config/import-podcast.toml`, `flows/weekly.toml` (starts note).

## 2026-12-15: Moved to Sermon Kit 0.3; the church's own work is in custom/

Decided by: the owner (the repository was moved upstream).
Why: 0.3 gives a church its own pieces, tasks, tools, checks and products
in `custom/`, each called with `custom-` in front, so they can never
collide with the kit's; `tools/` now holds only the kit's.
What changes: the church's tools are `custom-slide-church`,
`custom-post-facebook-page`, `custom-publish-github-api` and
`custom-drive-mover` in `custom/tools/`, settings in
`config/custom-<name>.toml`, slide files in
`resources/custom-slide-church/`, and `flows/weekly.toml` names them so.
Filing the recording is now a real step (`file`, after the three posts,
before `publish`): the church's own task `custom-file-the-recording`
gives its own piece `custom-filed`, done by `custom-drive-mover`. The
publish tool sends `custom/` where it sent `tools/`. This supersedes the
0.2 entry's paths and its "filing is not a step".
Changed: `custom/`, `config/custom-*.toml`, `flows/weekly.toml`,
`agent/setup.md`, `agent/hurdles.md`.

## 2026-12-15: Moved to Sermon Kit 0.4; the agent's four suggestions made as settings

Decided by: the owner. Written by the people who maintain Sermon Kit, not
by the church's agent; the agent has not yet confirmed any of it.
Why: the agent suggested these after the move to 0.3 and was told to build
none. The owner chose to have them made as settings, and to have the check
come with the kit.
What changes:
- `config/write-posts.toml`: the one long `voice` is now a short voice for
  every place, with a table for each place (`[per_place.youtube]`,
  `[per_place.podcast]`, `[per_place.facebook]`) holding that place's title
  pattern and rules. The words are the agent's own, moved.
- `config/post-podcast.toml`: `send = "video"`.
- `config/make-video.toml`: `keyframe_seconds = 10`.
- `config/posted-everywhere.toml`: turns on the kit's check
  `posted-everywhere` for sermons dated 2026-12-14 or later, at youtube,
  podcast and facebook. It is a warning.
- `config/sermon-index.toml`: `credit = false` removed, so the website's
  footer credits the Sermon Indexer.
Not changed: the weekly flow still ends with `custom-publish-github-api`.
The kit now has `send-to-github` for the same job (`CHANGELOG.md`, 0.4.0).
Whether to move to it is open, and is the agent's to try and recommend.
Changed: the five files above, `flows/website.md`.

## 2026-12-15: Sermon Kit 0.4.1 taken in; the five offers chosen

Decided by: the owner, one by one, including the footer credit line in the
entry above.
What changes:
- Publishing moved to the kit's `send-to-github` (credential setting names
  the token in the agent's secure store; `--check` read the repository and
  a real send worked before the switch). The weekly and website flows both
  name it; the church's own `custom-publish-github-api` and its settings
  are deleted. The same fine-grained token is used; no new token was made.
- `posted-everywhere` stays a warning. Raise it to `level = "error"` after
  the first live weekly sermon has passed it; remind the owner then.
- The church's own Facebook and slide tools stay; the kit's alternatives
  would ask approval cards or change the design.
- The two by-hand actions are now tools named in the weekly flow:
  `custom-fetch-submission` (take-in step; agent fetches the form/email
  submission and downloads the recording, its code begins the sermon) and
  `custom-send-proposal` (new `propose` step before the approval pause;
  task `custom-send-the-proposal`, piece `custom-proposal-sent`).
Changed: `config/send-to-github.toml`, `flows/weekly.toml`,
`flows/website.toml`, `custom/tools/fetch-submission/`,
`custom/tools/send-proposal/`, `custom/tasks/send-the-proposal.json`,
`custom/pieces/proposal-sent.json`, `agent/setup.md`, `agent/hurdles.md`;
deleted `custom/tools/publish-github-api/` and
`config/custom-publish-github-api.toml`.

## 2026-12-17: ChurchKit 0.5.0 taken in; providers

Decided by: the owner (repository moved upstream; migration run before
Sunday's first live sermon).
What changes: Sermon Kit is ChurchKit. Posting and saving work through
providers. The weekly flow's youtube and podcast steps are now the kit's
`post` tool for places youtube and spotify (Spotify is its own place;
`podcast` is the feed), publish is `send`, and the website flow's publish
is `send`. Ways in: github `token` (same fine-grained token, credential
setting moved to `config/github.toml`), youtube `website`, spotify
`website` with `send = "video"` and the show feed set so `also_feed`
brings back the audio address. The old `how` texts are now
`resources/youtube/notes.md` and `resources/spotify/notes.md`.
`write-posts` and `posted-everywhere` name spotify where they named
podcast. The church's own Facebook poster, slide, drive mover, intake
and proposal tools carry on unchanged; no facebook provider way is
chosen. Notify/requests defaults were left as they are for the owner to
choose.
Changed: `flows/weekly.toml`, `flows/website.toml`, `config/github.toml`,
`config/youtube.toml`, `config/spotify.toml`, `config/write-posts.toml`,
`config/posted-everywhere.toml`, `resources/youtube/notes.md`,
`resources/spotify/notes.md`, `agent/setup.md`, `agent/hurdles.md`;
deleted `config/post-youtube.toml`, `config/post-podcast.toml`,
`config/send-to-github.toml`.

## 2026-12-18: ChurchKit 0.5.2 taken in; asking by email

Decided by: the owner.
What changes: asking and urgent news go by email to the church mailbox;
routine news stays in chat (`config/notify.toml`: ask and urgent =
email, routine = chat; `config/email.toml`: way built-in, to and
answers_from "the church mailbox", by role). The church's own Facebook
tool stays for this Sunday; moving Facebook to the kit's new token way
is decided after Sunday. No fallbacks, no elders' request rule yet, the
weekly flow stays the one-day flow, Sunday's posts go out public.
Changed: `config/notify.toml`, `config/email.toml`.

## 2026-12-18: ChurchKit 0.6.3 taken in; transcripts repaired

Decided by: the owner (move to 0.6 and run the transcript repair on the owner's
computer with the graphics card, "as soon as 0.6 is out"; done by the owner's worker,
not by the church's agent).
What changes:
- The kit is merged from 0.5.2 to 0.6.3. `uv run kit migrate` moved the feed's address
  into `config/podcast.toml` (from `config/import-podcast.toml` and
  `config/spotify.toml`, which held the same address). `uv run kit flows write`: the
  flows' pages now say what each tool does in 0.6.3; the example pages are the kit's.
- `config/transcribe.toml`: `device = "cpu"` and `hint` taken out, as 0.6.3 asks. Tested
  first on three sermons (11-15, 09-20, 11-29) with and without the hint: the preachers'
  names are never spoken in them, "Providence" comes out right without it, and with it
  Whisper left more stretches out (five against one in 11-15).
- `config/youtube.toml`: `verified = true` under `[setup]`. The channel already carries
  public videos over 15 minutes ("The Blessing of Peace", 31 minutes), which only a
  verified channel can.
- `uv run kit transcripts --fix`: all 372 transcripts measured against their recordings
  (fetched from the feed and removed again); 280 had stretches of sound with no words
  and were transcribed again with large-v3-turbo; the other 92 are marked measured.
  The 280 gained 29,524 words in all; the stretches read back as what was said, often a
  reading of Scripture that had been left out. "The Blessing of Peace" was one of them:
  its hand-corrected transcript is replaced by the new one (its record's recording is
  left as it was). Summaries, sections and posts made from the older transcripts stay
  as they are.
- Not changed: the church's own Facebook tool, its flows, `trial_post` for YouTube,
  Spotify and Facebook (the church's to confirm), and anything posted.
Changed: `config/transcribe.toml`, `config/youtube.toml`, `config/podcast.toml` (new),
`config/import-podcast.toml`, `config/spotify.toml`, `flows/*.md`, `data/transcripts/`
(372), `data/sermons/` (280, the transcript's model and time).

## 2026-12-18: "The Blessing of Peace" keeps its hand-corrected transcript

Decided by: the owner.
What changes: the transcript of 2026-12-13 "The Blessing of Peace" is put back as it was
before the 0.6.3 repair transcribed it again (the hand-corrected one, with "LORD" in the
Aaronic blessing), and it is now marked as a person's word: the record has no `filled`
entry for `transcript`, so `uv run kit show` says `[person]` and transcribing again
keeps it. Before, it was noted as the tool's (`by: tool`), which is why the repair could
replace it. Its one measured gap (5 seconds at 0:25) is two sentences joined into one,
not words left out; do not run `kit transcripts --fix` on it.
Changed: `data/transcripts/2026-12-13-the-blessing-of-peace.json`,
`data/sermons/2026-12-13-the-blessing-of-peace.json`.

## 2026-12-19: ChurchKit 0.6.4 taken in; 80 older transcripts made whole

Decided by: the owner (done by the owner's worker on the owner's computer).
What changes: the kit is updated with `uv run kit update` and sent with
`uv run kit save`. `uv run kit transcripts` measured the 92 transcripts made before 0.6
again, now for stretches of two seconds: 80 had sound with no words, and were
transcribed again with `--fix` (from the feed's copies, which were removed afterwards;
no sermon's recording entry changed). They gained 1,775 words in all; the stretches read
back as what was said (the opening of the Lord's Prayer in 2019-09-03, a closing prayer
in 2019-11-17). The 279 made by 0.6.3 were left. "The Blessing of Peace" is a person's
transcript and was neither measured nor touched. `hint` is not set, so there was no hint
to try. Afterwards: "No transcript is missing words (0 measured now, 371 already known)".
Changed: `data/transcripts/` (92: 80 transcribed again, 12 noted as measured),
`data/sermons/` (80, the transcript's model, time and fingerprint).
