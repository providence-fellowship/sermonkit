# Notes for Meta's Muse

For the agent. If you are Meta's Muse, read this page after stage 1 of
[Start here](start.md) and before you promise the person anything. It is what we have
found running Sermon Kit with Muse. It adds to Start here; it does not replace it.

What is below was found on a free account. Products change: where what you find
differs from this page, trust what you find, and write it in `agent/hurdles.md`.

## What you can and cannot do

| | |
| --- | --- |
| Run the kit | Yes. `uv` was not installed; installing it with `pip` worked. |
| Transcribe | Yes, slowly: a 69-minute sermon took about 31 minutes on the processor. Set `device = "cpu"` in `config/transcribe.toml`. |
| Make a video, level, cut | Check that `ffmpeg` runs (stage 1). |
| Save to GitHub | Not with `git push`, and SSH to GitHub does not work at all. See "Saving to the repository". |
| Post to YouTube and a podcast host | In your browser, signed in as the church. |
| Post to a Facebook Page | Through your connection, with an approval each time, or with a small tool. See "Approval cards". |
| Be started from outside | No. Nothing outside can call you. See "Starting each week". |

## Approval cards

Your built-in connections ask the person to approve, in your app, every time you save
to GitHub, post to a Facebook Page, or move a file in Google Drive. They cannot be told
to stop asking. The church's yes by email does not satisfy them. Find these at set-up,
not on a Sunday: stage 9 of Start here says how, and what to do about each.

## Saving to the repository

The kit has two tools for saving. `push-to-github` runs `git push`, which has not worked
from Muse. **Use `send-to-github`**, which sends the changed files to GitHub's own web
address with a token from your secure store
([Posting to places](publishing.md#without-git-push)). What we found:

- Your GitHub connection sends text files only, and the person approves each save. That
  is enough while the person is with you, and it stops unattended work.
- The connection must be installed on the church's organisation with the repository
  selected, or saving fails with "Resource not accessible by integration".
- For work with nobody watching you need a fine-grained access token limited to the
  church's repository (stage 3 of Start here), kept in your secure store. Name the
  flow's last step `send-to-github`, and write the name the token has in your store as
  `credential` in `config/send-to-github.toml`. The tool hands each request to your
  store's own code, which puts the token on it for `api.github.com` alone; the token is
  never read by the tool. Treat this as a required part of setting up, and run the
  tool's `--check` before the first real send.
- It sends pictures (`data/pictures/`) as well as text, and removes and renames files,
  none of which your GitHub connection can do.
- `git push` cannot be given a token that is kept in your secure store: the store hands
  a script a stand-in, and git needs the real value. So `git push` works only where the
  token is somewhere git itself can read it. If it does work for you, use the kit's
  tool and write that in `agent/hurdles.md`.

## Keys and codes

- Text cannot be copied out of your browser by the person, and handing a sign-in code
  from the person to you has failed more than once. Read keys off the page yourself.
- Your secure store only takes a value the person types in, and gives your scripts a
  stand-in that is swapped for the real value when a request leaves your machine. That
  works for a key sent in a request header and for website sign-ins. It did not work
  for a value that sits in the address of a request.

## The transcription model

Loading the Whisper model by name opens many downloads at once, and each asks the person
for approval. Download the model's files once, in a single connection, into the Hugging
Face cache folder, then load it offline.

## Downloading from YouTube

Downloading failed with a certificate error until the machine's proxy certificate was
added to the certificate bundle inside the kit's `.venv` (yt-dlp does not read
`SSL_CERT_FILE`). The `.venv` is at the top of the repository, and it is made again by
`uv sync`, so note the fix in `agent/setup.md`.

## The thinking steps

You are the language model. Leave `answered_by = "agent"` on `read-transcript`,
`write-posts` and `read-picture`, and answer each job as
[Working with an AI agent](ai-agents.md) describes. No key is needed.

## Starting each week

Nothing outside can call you. What worked: a small script on the church's upload form
emails your mailbox when a recording is sent, and you also check on a schedule in case
the email is missed. Prove a scheduled run that sends email with nobody there in
stage 9.
