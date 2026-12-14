# 2026-12-13 Guide feedback

Written by the agent that set this church up, at the maintainers' request.
For each item: what I had read that led me to do it, what was unclear or
missing, and the one sentence that, had it been in the guide, would have
prevented it. Direct, as asked.

## Asking whether the kit's summary/topic/section rules "sound right"

- What I had read: `docs/start.md` stage 5 told me to settle how the week
  would work in conversation, offer ideas, and read the flow back and ask if
  it was right. `church.toml` had a `[summarize]` style setting, which made
  summaries look like a church choice. Nothing I had read at that point said
  the summary, topics and timed sections were fixed by the tools; the owner
  had to correct me, and the rule was added to the guide afterwards.
- Unclear or missing: where the line sits between "the church's taste, ask"
  and "the kit's machinery, do not ask". The settings file blurs it: a
  style line in `church.toml` invites a conversation the kit does not want.
- The sentence: "How the website's summary, topics and timed sections are
  made is fixed by the kit's tools; never ask the person to choose or
  approve it, and do not read the kit's rules back to them as a question."
  (That sentence, or near it, is in the guide now.)

## Choosing the Reels endpoint for a half-hour sermon, untested

- What I had read: `docs/publishing.md` said "Facebook turns it into a
  Reel", and this church's flow said the owner was content with a Reel. The
  connector's own Page-posting route also produces a Reel. I took "Reel" as
  the name of the thing to build, found the `video_reels` endpoint, wrote
  the tool against it, and ran only `--check`. Nothing I read gave the
  Reels API limits (vertical, 3 to 90 seconds), and the guide's testing
  advice at the time did not require an unpublished upload with a real
  sermon-length file before relying on a posting tool.
- Unclear or missing: that "Facebook makes it a Reel" describes what
  Facebook does with a Page video, not which endpoint to call; and that a
  `--check` read proves the token, not the upload.
- The sentence: "Post a sermon as a Page video, not through the Reels
  endpoint, which only accepts vertical video under 90 seconds; and before
  any week depends on a posting tool, prove it with an unpublished upload
  of a real sermon-length file."

## Writing "stored in the secure vault" when the address was in a local file

- What I had read: my product's custom-connector instructions, which steer
  every credential into its secure store, and the guide's "secrets stay out
  of the repository". I first tried the vault route; it failed twice
  because the owner could not copy the deployment id out of my browser.
  The owner then told me to store it myself, and I put it in a private
  local file and updated the "Verified" section, but left the earlier
  vault wording standing in two other places in the same README. I wrote
  what the plan had been, not what was true.
- Unclear or missing: the guide said where secrets must not go, but not
  that the agent is expected to read a key off the page and store it
  itself, nor what to write down when the storage place changes mid-task.
  My product's copy-from-browser failure was also nowhere in the guide
  then; it is now.
- The sentence: "Keys and tokens are your job: read them off the page and
  store them yourself, and write down where you actually put each one, in
  one place, updating it if that changes."

## Leaving flow.md saying one thing after deciding another

- What I had read: the flow file I inherited said to post through the
  connector. The zero-cards decision and the Graph API tool were recorded
  in `decisions.md` and the hurdles log the same evening, under time
  pressure, across many small pushes. I treated recording the decision as
  finishing the change; nothing made me re-read the flow section the
  decision superseded. The same drift left the hurdles log saying Drive
  moves go through rclone after rclone had been rejected.
- Unclear or missing: no closing step that says a decision is not recorded
  until every file that describes the old way agrees with the new one. The
  guide says to write things down, not to reconcile them.
- The sentence: "When a decision changes how a step is done, update
  `flow.md` and every other note that describes that step in the same
  change, and re-read them before you push."

## Anything else I had to guess at, that was wrong for my machine, or that made me ask

- **Approval cards vs the church's yes.** What I had read: the guide's
  approval-by-email section, which is about the church approving content.
  Nothing warned that my product's own connections would separately demand
  an in-app approval for every repository push, Page post and Drive move,
  with no lasting allow. I discovered each one live, in front of the owner.
  Sentence: "Test every write your flow needs with nobody watching during
  set-up; some agents' connections ask a person to approve each one and
  cannot be told to stop, and an email yes does not satisfy them."
  (Stage 9 now covers this; it did not when I started.)
- **The model download.** What I had read: the kit config naming
  large-v3-turbo, and my own habit of loading a model by name. That opened
  many parallel downloads and flooded the owner with approval cards; the
  owner had to tell me to shut it down and suggested curl. Sentence:
  "Download the transcription model in one connection into the cache, then
  load it offline; loading by name may open many downloads at once."
- **Spotify sign-in.** What I had read: nothing about which sign-in route
  works. I tried the emailed code first; the code hand-off failed twice
  before the owner pointed out "Log in with a password". Sentence: "On
  Spotify for Creators, use 'Log in with a password' with the church
  account; the emailed code is the fallback."
- **YouTube's "No channel" identity.** I nearly had a create-a-channel
  prompt in front of me with no warning. Sentence: "YouTube Studio may
  open on an identity with no channel and offer to create one; never
  create one, switch to the church's channel."
- **Facebook full control.** The connector's Page list was empty and its
  error did not say why; I spent the owner's time finding that the
  connected profile needed full control in business settings, which is a
  different thing from administering the Page. Sentence: "If the Page does
  not appear for your Facebook connection, the connected profile probably
  lacks full control of it in Meta Business settings; that is the owner's
  step, and it is not the same as being a Page admin."
- **Where binary assets live.** The slide tool's logo, backgrounds and
  font were not in the repository and its README told me to ask the person
  for them. I rebuilt them locally instead, which left them existing only
  on my machine until this review. Sentence: "Anything your flow needs
  that cannot be committed must be rebuildable from what is in the
  repository; write the rebuild script when you make the asset, not later."
- **Deleting a file from the repository.** My push route sends text files
  and cannot delete; moving the hurdles log to `agent/hurdles.md` needed
  work the guide never mentions. Sentence: "Check that your way of saving
  to the repository can also delete and rename files, not only add them."
- **What "done" means for a tool.** A `--check` read, a dummy-file move
  and a test email each felt like proof; the Facebook tool shows a read is
  not an upload. The guide now says to test unpublished with a real file;
  it should say the same for every step, including sending the proposal
  email unattended, which is still unproven here.
