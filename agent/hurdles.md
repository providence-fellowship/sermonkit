# Hurdles

Every snag hit doing this church's work, and what to do instead. A new agent
reads this before its first run. No addresses, ids or secrets here; describe
in words. Started 2026-12-13; moved here from `agent/log/` the same day.

## Approvals

- 2026-12-13. The owner's email reply approves the *content*. It does not
  grant the agent app-level permission to write to outside services. Some
  writes ask fresh in the app every time and cannot be given a lasting
  allow (repository pushes through the built-in connector, Facebook Page
  posts, Drive file moves). The owner accepts zero such cards a week, so
  each of those steps has a small scoped tool instead, below. Solved.

## Saving to the repository

- 2026-12-13. The built-in GitHub connector asks a person to approve every
  save and cannot be told to stop. Also, its app must be installed on the
  organization with this repository selected, or saves fail with "Resource
  not accessible by integration".
- 2026-12-13. SSH deploy keys do not work from the agent's machine: outbound
  SSH is reset by the network proxy on both the standard port and the HTTPS
  port. Do not spend time on SSH.
- Works instead: a fine-grained token limited to this repository only
  (Contents read/write), kept in the agent's secure store, used by the kit's
  `send-to-github` (the church's own publish tool was retired 2026-12-15
  after a real send through the kit's worked). It sends changed files (pictures, deletions
  and renames included) onto the current remote head with
  no approval card. After pushing, pull the local clone fast-forward; remove
  an untracked local copy of a just-pushed new file first or the pull
  refuses. When pushes start failing with an authorization error, the token
  has expired and the owner must renew it. Solved.

## The recording's folder (Google Drive)

- 2026-12-13. The Drive connector is connected and readable; creating a
  folder needed no approval, but moving a file did, and Settings cannot
  grant a standing allow for moves. Copy-and-trash was rejected: the owner
  asked for move-not-delete.
- 2026-12-13. rclone was considered and rejected. With a service account it
  needs Google Cloud Console, which now requires 2-step verification on the
  church account; the owner will not enable that on a shared church account.
  With OAuth as the church account the token is broad (whole Drive) and
  setup needs the owner to run an authorize step. Do not revive rclone for
  the move; revisit only if a recording exceeds what the connector can
  download.
- Works instead: `custom-drive-mover` (`custom/tools/drive-mover/`), the weekly flow's `file` step, a small Apps Script endpoint
  in the church account that moves a named file from the upload folder to
  the done folder and refuses anything else. Deployed and authorized
  2026-12-13; a dummy file moved in 11 seconds with no card. The deployment
  address is a secret the agent stores itself in a private file on its own
  machine, with a backup in a private unshared file in the church Drive so
  a machine wipe does not lose it; copy does not work from the agent's
  browser, so never ask the owner to paste it. Putting it in the agent's
  secure vault was tried three times and the path-segment credential
  returned 404 every time, though bearer-header vault credentials work;
  do not rely on the vault for this one. Solved.

## Email and the form

- 2026-12-13. Nothing outside can call the agent. A small script bound to
  the upload form emails the agent's mailbox on each submission (fixed text,
  no answers copied in), and an hourly Sunday/Monday backstop check catches
  anything the email misses. Do not submit test responses without asking.
- 2026-12-13. Proposal emails from the agent mailbox to the church mailbox,
  including one with a slide image attached, went out with no approval card
  in testing, and a reply was read back. Unattended scheduled sends are not
  fully proven; the first real run may surface one card to grant a
  scheduled-task allowance. Guide the owner through it rather than failing
  quietly.

## Transcription

- 2026-12-13. Loading a Whisper model by name downloads it with many
  parallel connections; on this machine each spawned its own app approval
  request (15 pending), the download froze at about 75 MB, and the owner
  was flooded with cards. Do not use that route.
- Works instead: one single-connection download of the model file into the
  local cache (resumable), then load from cache with the hub offline so it
  never tries to re-download. The configured model is large-v3-turbo.
  large-v3 is also cached as a fallback but far slower (about 46 minutes
  for a 34-minute sermon, heavy memory; run nothing else heavy alongside
  it). Solved.

## YouTube

- 2026-12-13. YouTube Studio may open on a "No channel" identity that
  offers to create a channel. Never create one. Switch to the church
  channel identity first, then upload. The subtitles button is greyed
  during upload; add the subtitle file after publishing. Solved.

## Spotify

- 2026-12-13. Spotify for Creators is website only; no API. Sign in with
  "Log in with a password" using the church account; the password is saved
  for the browser. The emailed one-time code path was unreliable (the
  protected code hand-off failed twice); use it only as a fallback, and
  never resend codes unasked. Signing in with a personal Google account
  does not reach the show. Verified: show accessible, new-episode flow
  reachable. Solved.

## Facebook

- 2026-12-13. The built-in connector lists only Pages the connected profile
  has full control of. Being able to administer the Page in a browser is
  not the same thing: if the Page lives in a business portfolio, the
  connected profile needs full control in the business settings, and
  professional consent must be accepted in the app. Until then the
  connector's Page list is empty. Resolved by the owner granting full
  control; if the Page disappears from the connector again, check that
  assignment first.
- 2026-12-13. The browser route is fragile: switching into the Page profile
  repeatedly hit the site's "Sorry, something went wrong" error.
- 2026-12-13. Even when the connector works, each Page post shows an app
  approval card with no lasting allow, so weekly posting uses the fallback
  tool `custom-post-facebook-page` and the connector only
  confirms the post. The Page is not in the business portfolio (adding it
  would pull in Instagram, require agreeing to terms, and drop five
  people's access), so the token was made through the church's existing
  Meta app from the church Facebook sign-in instead of a system user. A
  "Sermon Bot" system user created along the way sits unused with no
  assets; it can be deleted. The first check call showed one network
  approval card for the Graph host, approved by the owner.
- 2026-12-13. The Reels endpoint (`video_reels`) only accepts vertical
  video of 3 to 90 seconds. A sermon is a half-hour widescreen video, so
  the tool posts to the Page videos edge instead. Facebook may still
  present the post as a Reel.

## The slide tool

- 2026-12-13. The slide scripts ship without their logo images,
  backgrounds and font; those are binary files outside the repository.
  `custom/tools/slide-church/rebuild_assets.py` rebuilds them into
  `resources/custom-slide-church/` from `branding/` and the system Liberation
  Sans. Run it on a new machine rather than redesigning. Solved.
- 2026-12-15. `git push` over HTTPS from the agent's machine fails at once
  ("could not read Username"): no credential is available to git, because
  the token lives in the secure store as a header stand-in. The API tool
  above is the way; do not ask the owner to paste the token anywhere.
- 2026-12-15. `uv run kit version` with nothing recorded prints only the
  newest changelog entry, not every entry since the church last took one
  in. Read CHANGELOG.md itself as well, or a version's main change (for
  0.4.0, `send-to-github`) is missed.
