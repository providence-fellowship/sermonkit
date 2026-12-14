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
- Proposals and approvals happen by email, not in a chat window. The owner does not
  keep the agent's chat open, but does keep the church mailbox signed in on their
  phone. Each week the agent prepares everything the way this flow describes, then
  emails the owner the details and waits for their go-ahead in that email thread.
  Questions, corrections and changes to this flow are also settled in that thread,
  and the agent writes what was agreed into this file and `agent/decisions.md`.
  This stays until the owner says they are confident enough to drop the weekly
  go-ahead. If no reply comes, nothing is posted; send one reminder the next
  morning, and note in the run's log that it is waiting.
- Audio is levelled to -16 LUFS. The video is one still slide (title, passage, speaker)
  in the church's style.

## 1. What is handed over

- The owner submits the private Sermon Upload form, which only the church account can
  open. It collects the anchor verse, the preacher (a choice of the regular preachers,
  or another name written in), the sermon title, and the raw recording as an audio
  upload. The recording lands in the form's upload folder in Google Drive.
- The recording is a WAV, about 280 MB for 33 minutes. The agent reads the form's
  responses and fetches the recording from Drive on its own machine.
- A script on the form emails the agent's mailbox on each submission, so the agent
  starts without waiting to be asked. An hourly check on Sundays and Mondays is the
  backstop until that trigger has proven itself.
- Either way works: the owner may instead email the agent the anchor verse, preacher
  and sermon title with the recording attached. A large attachment sent from Gmail
  arrives as a Drive link, which the agent downloads.
- Decided 2026-12-13, replacing the earlier Drive-folder-and-message handover.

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
  recent videos. 2026-12-13 used a navy and gold background.
- For now, render a few slide options and attach them to the weekly proposal email,
  together with what was done to the audio (whether it was trimmed, where, and why)
  and the rest of the proposal (summaries, post wording). The owner replies saying
  which slide to use. After a few weeks the design language should be agreed, and
  this back-and-forth can stop; record the agreed design here when it settles.
- Make the video with `make_video.sh` from the chosen slide. It levels the audio and
  prints the measured loudness (2026-12-13: -16.3 LUFS).
- One file is used for all three places. See the tools' README for why it is 30 frames a
  second with a keyframe every 10 seconds.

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
  https://www.providencefellowship.org. Keep the chapters going: the owner likes them
  on the latest published video.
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

- Channel: Providence Fellowship, https://www.youtube.com/@ProvidenceFellowship. The
  browser is signed in as the church account, but that account also has a "No channel"
  identity, and YouTube may open on it and offer to create a channel. Never create one.
  Switch account to the @ProvidenceFellowship channel identity first, then open
  YouTube Studio. Verified 2026-12-13: upload flow reachable, nothing uploaded.
- Title: "Title - Passage" ("The Blessing of Peace - Numbers 6:22-27"). Description with
  chapters. Not made for kids. Add to the Sermons playlist. Public.
- The subtitles button is greyed out during upload. Publish, then add the `.srt` from the
  video's Subtitles page.
- YouTube's checks take about ten minutes. The owner was content to publish before they
  finished.

## 6. Spotify

- Show: Providence Fellowship, in Spotify for Creators.
- Sign-in is the church's own account. Use "Log in with a password": the password is
  saved for the browser, so sign-in needs nobody. The emailed one-time code is the
  fallback; it goes to the church mailbox. Signing in with a personal Google
  account does not work; it is not linked to the show. Verified 2026-12-13: show
  accessible, new-episode flow reachable, nothing created.
- Upload the video file.
- Title: the sermon title alone. Episode type Full. Season and episode numbers blank.
  Not explicit, not promotional. Keep the show's default art.
- Spotify finishes processing before it will publish. Facebook was done after it, not
  at the same time.

## 7. Facebook

- Page: https://www.facebook.com/ProvidenceFellowshipMadison/
- Post through the Meta Business connector as a Page Reel (one video file, caption
  exact), not the browser: switching into the Page in the browser errored on
  2026-12-13. The connected account needs full control of the Page in Meta Business
  settings, and each Page post asks the owner for approval in the app.
- Post the video from the Page. Facebook makes it a Reel, which the owner is content
  with. The caption is the Facebook post text exactly. Public.

## 8. The sermon website

Follow step 6 of `docs/publishing.md`: wait for the episode to appear in the podcast
feed, run `sync` so it makes the record, then add `source_file` and `published_to` to
that record, put the `youtube_id` in `data/overrides.json`, add the transcript and
summary, run `check`, and push. Open the page and play it.

The summary paragraph's style is the church's choice (see `church.toml`); everything
else the website needs from a sermon record is a hard line in the tool itself. Follow
the tool and its guides for those, and do not ask the owner about them, so tool
updates are actually used.

On 2026-12-13 the record was written by hand first, with the feed's guid copied in, and
`sync` then dropped its `youtube_id` twice. The order above avoids that.

## 9. Finish

- Write the run's log in `agent/log/`, and record the links where the sermon was posted.
- Move the original recording to a done folder. Keep it there for now, until the owner
  is comfortable the flow is very reliable; do not delete it.

## Not settled

- **Which player the sermon page shows.** The owner prefers the podcast audio first, with
  a switch to the video. The kit cannot do that yet.
