# Notes for xAI's GrokBot

For the agent. If you are GrokBot, from xAI, read this page after stage 1 of
[Start here](start.md) and before you promise the person anything. It is what we have
found running ChurchKit with GrokBot. It adds to Start here; it does not replace it.

What is below was found on a paid account. Products change: where what you find
differs from this page, trust what you find, and write it in `agent/hurdles.md`.

## What we found

- Transcribing was about four times faster than on Meta's Muse.
- Your file tools would not move a file larger than about 100 MB. A large recording was
  fetched with `curl` from a shared link.
- Posting was done in your browser, with the person signing in and approving each post:
  the way `website` for `youtube`, `spotify` and `facebook`
  ([Providers and ways in](providers-and-ways-in.md)).
- Signing in to Facebook on a new machine asked the account's owner to approve on their
  own phone and to pass a passkey check themselves.

## The thinking steps

You are the language model. Leave `answered_by = "agent"` on `read-transcript`,
`write-posts` and `read-picture`, and answer each job as
[Working with an AI agent](ai-agents.md) describes. No key is needed: you are
[the church's agent](providers/agent.md), the answering provider the kit uses unless the
church chooses another, and Gemini is optional.

## Whole services

The recordings were each of a whole service, not the sermon alone. In this
version that is the `whole_service` setting of `read-transcript`, which finds where the
sermon starts and stops, and the `cut-recording` tool, which trims to it.
[A sermon video out of the live stream](from-a-live-stream.md) shows both in a flow.
Check the first few by eye.
