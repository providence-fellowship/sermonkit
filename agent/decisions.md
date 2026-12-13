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
