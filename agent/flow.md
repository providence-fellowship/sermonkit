# How Providence Fellowship's sermons are handled

Written 2026-12-13 from the church's first full run ("The Blessing of Peace", Chad
Cronin, Numbers 6:22-27), which was done by Grok's bot. That agent's own notes were
rewritten into this file by the people who maintain Sermon Kit, with private details
taken out. **No agent has yet worked from this file.** If you are a new agent, read it,
then go through it with the owner and correct it before the first run.

"The owner" below is the church member who hands over recordings and approves posts.

The general guide this follows is `docs/publishing.md`. Where the two differ, this file
is how Providence does it.

## In short

Raw sermon audio is handed over. It is trimmed to the sermon, levelled, and made into a
video of one slide. A transcript and the wording for each post are written from it. It
is posted to YouTube, Spotify and Facebook. Then it is added to the sermon website at
https://sermons.providencefellowship.org.

## Standing rules

- Do all the work on your own machine. Never run anything on the owner's computers, even
  to fetch a large file.
- Stage each place and stop before the final Publish or Post button for the owner's yes,
  unless they waive it that week.
- Never post or send anything without the owner's approval.
- Audio is levelled to -16 LUFS. The video is one still slide (title, passage, speaker)
  in the church's style.

## 1. What is handed over

- The owner sends the speaker, the passage and the title, for example
  "Chad Cronin / Numbers 6:22-27 / The Blessing of Peace".
- The owner uploads the raw recording to the upload folder in Google Drive. It is a WAV,
  about 280 MB for 33 minutes.
- The Drive connector the first agent had would not download a file that large (limits
  of 50 and 100 MB). What worked: the owner shares that one file by link, and it is
  fetched with `curl`. A shared folder the agent's own account can read would be better.
- Under discussion, not set up: a form that collects the three details and the recording
  together.

## 2. Trim

- The recording starts with noise before the service and an opening prayer. Transcribe
  the first few minutes, find the "Amen", and propose the cut to the owner with the
  sentences around it. On 2026-12-13 the cut was at 1:43.
- Check the end as well. On 2026-12-13 the recording ended at "Let's pray" with nothing
  after it, so nothing was cut.

## 3. Slide and video

Tools: `agent/tools/sermon-slide/` (read its README first: the logo, backgrounds and
fonts are not in the repository yet).

- Make the slide with `make_slide.py`. The default layout, "bands", matches the church's
  recent videos. 2026-12-13 used a navy and gold background. Show the owner the slide
  before rendering the video.
- Make the video with `make_video.sh`. It levels the audio and prints the measured
  loudness (2026-12-13: -16.3 LUFS).
- One file is used for all three places. See the tools' README for why it is 30 frames a
  second with a keyframe every 10 seconds.
- Give the owner the finished video to check before posting.

## 4. Transcript and wording

Done before posting, from the trimmed audio.

- Transcribe with faster-whisper, with a prompt that names the speaker, the church and
  the passage. On 2026-12-13 the first pass (the `small` model) dropped or garbled a few
  stretches; those were done again with `large-v3-turbo` and merged. The kit's model is
  the `large-v3` family: use it for the whole sermon if the machine allows.
- Tell the owner about any uncertain word, names above all.
- Write `transcript.srt` for YouTube's subtitles.
- **YouTube description:** a short summary, a "Scripture:" line and a "Preacher:" line,
  chapter times (check them against the transcript), then the church's name and
  https://www.providencefellowship.org.
- **Spotify description:** one line, "Speaker - Passage" ("Chad Cronin - Numbers
  6:22-27"), a blank line, then the longer description.
- **Facebook post.** The owner rejected two drafts before this was right:
  - Short, warm, in the church's own voice ("This week we're in...", "we talk about...").
  - Do not name the speaker. Talk about the sermon itself, not a report of an event. No
    link; the video is posted directly.
  - Approved example: "What does it really mean to be blessed by God? This week we're in
    Numbers 6:22-27, the blessing God gave His people, and we see how every line of it
    points to Jesus: the One who keeps us, shows us grace we could never earn, and gives
    us real peace. Come sit with us for this one."

## 5. YouTube

- Channel: Providence Fellowship, https://www.youtube.com/@ProvidenceFellowship. On
  2026-12-13 the browser was signed in as the owner's own Google account, so the first
  step was switching to the church's channel.
- Title: "Title - Passage" ("The Blessing of Peace - Numbers 6:22-27"). Description with
  chapters. Not made for kids. Add to the Sermons playlist. Public.
- The subtitles button is greyed out during upload. Publish, then add the `.srt` from the
  video's Subtitles page.
- YouTube's checks take about ten minutes. The owner was content to publish before they
  finished.

## 6. Spotify

- Show: Providence Fellowship, in Spotify for Creators.
- Sign-in is the church's own account, by a one-time code sent to the church mailbox. On
  2026-12-13 the owner read the code out. Signing in with the owner's personal Google
  account does not work; it is not linked to the show.
- Upload the video file.
- Title: the sermon title alone. Episode type Full. Season and episode numbers blank.
  Not explicit, not promotional. Keep the show's default art.
- Spotify finishes processing before it will publish. Facebook was done after it, not
  at the same time.

## 7. Facebook

- Page: https://www.facebook.com/ProvidenceFellowshipMadison/
- On 2026-12-13 sign-in was the owner's personal account, then switching into the Page.
  It asked the owner to approve on their own phone and to pass a passkey check
  themselves. Expect that on any new machine.
- Post the video from the Page. Facebook makes it a Reel, which the owner is content
  with. The caption is the Facebook post text exactly. Public.

## 8. The sermon website

- Write the record, transcript and summary in `data/` (`docs/data-format.md`). The
  record's `guid` is the episode's guid from the church's podcast feed, once Spotify has
  published it. `published_to` holds the three links; `source_file` the recording's
  name.
- Put the sermon's `youtube_id` in `data/overrides.json` as well. `sync` drops it from
  the record otherwise (this happened twice on 2026-12-13).
- `uv run python -m sermons.check`, then push. Open the page and play it.

## Not settled

- **Accounts that belong to the church.** On 2026-12-13 the Drive folder, the YouTube
  sign-in and the Facebook sign-in were the owner's personal accounts. The plan is an
  account for the agent with: access to the upload folder; access to the church mailbox,
  for Spotify's codes; the manager role on the YouTube channel; admin on the Facebook
  Page.
- **`church.toml` still says `[weekly] run_by = "actions"` and `[inference] provider =
  "gemini"`,** from before an agent did this work. GitHub therefore runs `sync` on every
  push. There is no Gemini key on the repository. Ask the owner before changing either.
- **Which player the sermon page shows.** The owner prefers the podcast audio first, with
  a switch to the video. The kit cannot do that yet.
