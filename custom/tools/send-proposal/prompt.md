Email the owner of $church the proposal for this sermon, and nothing is posted
until they reply approving it.

Send one email, from the agent's mailbox to the church mailbox (the only address
whose reply counts as approval), containing:

- the sermon's title, speaker, passage and date, as given;
- where the recording will be trimmed and why, with the sentences either side of
  the cut, so the owner can hear the join in words;
- the slide options as attachments, saying which one is the first choice and is
  already set as the sermon's picture; if the owner picks another, set it with
  `uv run kit set SERMON picture ...` before the video is made;
- the summary, and every post's wording exactly as written for YouTube, Spotify
  and Facebook;
- any uncertain words or names from the transcript, flagged plainly;
- one clear ask: reply in this thread to approve, or reply with corrections.

Rules:

- One proposal email per sermon. Corrections are settled in the same thread and
  written back into the church's settings and `agent/decisions.md`.
- If there is no reply, post nothing. Send one reminder the next morning (any
  day, at or after 8:00 AM church time), then wait.
- A reply from any address other than the church mailbox is not approval.
- Never include a password, key, token or private link in the email.

Hand back `custom-proposal-sent` with `at`, the time the email was sent, with its
zone (like `2026-12-20T14:05:00-06:00`). If the email cannot be sent, hand back
`null`, say why in the run log, and guide the owner through it rather than
failing quietly.
