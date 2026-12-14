# 2026-12-13 Review fixes and rehearsal

- Agent: Muse (Providence Bot)
- Flow: `agent/flow.md`
- Started: 2026-12-13 19:48 (church's time)
- Finished: 2026-12-13 evening
- Result: finished; nothing posted publicly

## Handed over

The kit changed upstream and the owner asked for the Facebook poster to be
fixed and proven unpublished, the notes made to agree, slide assets made
rebuildable, the week rehearsed (start.md stage 9), and guide feedback
written.

## Steps

| Step | Tool or command | Result | Time taken |
| --- | --- | --- | --- |
| Pull and re-read AGENTS.md, agent/README.md, docs/start.md, docs/publishing.md | git | at f0f8c36 | 1 min |
| Facebook duplicate guard | post_reel.py with last sermon's id | refused, naming its existing Facebook link | seconds |
| Facebook draft proof | post_reel.py --draft, 31-minute 1920x1080 file | uploaded, processed, unpublished, link printed | about 7 min |
| Delete the draft | post_reel.py --delete | success | seconds |
| Slide assets | rebuild_assets.py, then make_slide.py | rebuilt; slide matched the one in use | under 1 min |
| Rehearsal checks | Drive/Gmail reads, schedule list, model load offline, ffmpeg | all reachable | minutes |
| Sermon check | sermons.check | 0 errors | seconds |

## Decisions

- Facebook posting uses the Page videos edge, not video_reels: the Reels
  API only accepts vertical video of 3 to 90 seconds.
- Hurdles live in `agent/hurdles.md` from now on, grouped by the thing
  concerned; the old log copy was deleted.

## Posted

None. The Facebook test was a draft and was deleted.

## Problems

- Rendering a 31-minute test video frame by frame was too slow on this
  machine; a 60-second segment concatenated 31 times gave the same length,
  size class and encoding for the upload test.
- The push helper could not delete files; it was extended locally so the
  old hurdles log could be removed.

## Not done

- A real published Facebook post through the tool (first live sermon).
- An unattended scheduled proposal email (first live run may surface one
  allowance card).
- Downloading a full-size recording through the Drive connector.
