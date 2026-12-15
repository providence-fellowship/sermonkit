# Drive mover

Filing the original recording is a step of the weekly flow. The kit has no task for
moving a file, so the church has one of its own, `custom-file-the-recording`
(`custom/tasks/file-the-recording.json`), and this tool, `custom-drive-mover`, does it:
the agent calls the endpoint described here and hands back when the move was confirmed.
See `prompt.md` beside this file, and agent/setup.md.

## The problem

The weekly flow ends by moving the original recording from the upload folder
to a done folder in the church Drive. The agent platform's built-in Drive
connector shows an approval card for every file move, and Settings cannot
grant a standing allow for moves. The owner rule is zero approval cards a
week: approval happens once, by email, before anything is posted.

## Routes considered and rejected

- **Accept the card.** Rejected by the owner.
- **Copy to done, trash the original.** Can proceed without a card, but the
  owner asked for move-not-delete.
- **rclone with a Google service account.** rclone itself is installed on the
  agent machine. Creating the service account needs Google Cloud Console,
  which now requires 2-step verification on the church account. The owner
  will not enable that: it makes sign-in painful and a shared church account
  hard to manage. Do not push this route again.
- **rclone with OAuth as the church account.** Works, but the token is broad
  (whole Drive), tied to the shared account, and setup needs the owner to run
  an authorize step on their own machine.
- **Service account in the owner's personal project.** Works, but church
  infrastructure would live in a personal project.

## The workaround in use

A small Apps Script web endpoint in the church account does the move.

- It lives in the same script project as the form submission notifier, so
  there is one script to maintain, owned by the church account.
- The endpoint accepts a file id, checks the file is currently in the upload
  folder, and moves it to the done folder. It refuses anything else. It
  cannot read, share, delete, or move files from anywhere else.
- It is deployed as a web app executing as the church account, reachable by
  anyone who has the deployment address. That address is therefore treated
  as a secret: the agent stores it itself in a private file on its own
  machine, with a backup in a private unshared file in the church Drive
  so a machine wipe does not lose it. Never in this repository or logs.
  The agent's secure vault was tried and its path-segment credential
  returned 404 repeatedly, so it is not used for this.
- The agent calls it once per sermon, after posting is complete and the run
  log is written. A failed call leaves the original in the upload folder,
  which blocks nothing; retry on the next run and note it in the log.

## Rebuilding it from scratch

1. In the church account, open the script project bound to the upload form.
2. Add the `doPost` function from `Code.gs` in this folder, filling in the
   upload and done folder ids (kept out of this repository on purpose; get
   them from the Drive folder URLs in the church account).
3. Deploy as a web app: execute as the church account, access for anyone.
   Authorize the Drive permission Google asks for.
4. The agent reads the deployment address off the deployment page and
   stores it itself in a private file on its own machine. Do not ask the
   owner to copy or paste it, and never commit it.
5. Test with a dummy file in the upload folder. Confirm it lands in done
   and that a file outside the upload folder is refused.

## Limits

- This solves the move only. Downloading the recording still uses the Drive
  connector. If a recording ever exceeds what the connector can download,
  revisit rclone then; the hurdles log has the details.
- If the deployment address ever leaks, redeploy the web app to get a new
  address and update the agent's private file. The old address stops
  working.

## Verified

- Deployed and authorized 2026-12-13 evening from the script project bound
  to the upload form. The owner approved the Google phone prompt.
- An earlier attempt that asked the owner to paste the deployment id into
  a secure-entry form failed twice with a wrong id, because copy does not
  work from the agent's browser. The agent then read the id off the page
  and stored it itself, as above.
- Test 2026-12-13 19:34 CST: a dummy file in the upload folder moved to the
  done folder in 11 seconds, no approval card, confirmed by reading its
  parent folder afterwards. The dummy was then trashed.
