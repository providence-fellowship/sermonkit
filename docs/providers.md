# The providers

A provider is one outside system the church's work reaches: where its files are kept, where its sermons are posted, how its people are told things. It says what the system can be asked to do, and every way of getting in to it. [Providers](providers-and-ways-in.md) explains how they work and how a church chooses a way in.

This page is written from the files in `providers/`. `uv run kit providers` prints the same list with the way in this church chose, and `uv run kit provider NAME` everything about one. A church can make providers of its own in `custom/providers/`, called with `custom-` in front of their names: [make your own](custom.md).

## By what they give

Each provider offers one or more **services**, and a service is the same thing whichever provider gives it: a tool asks for the service, and the church's settings say which provider that is.

### Answering

`answering`. Doing a thinking step's job in the agent's place: the same instructions and material the agent would be given, sent to a language model, and its answer checked the same way. Its actions: `answer`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [gemini](#gemini) | Google Gemini | `answering.answer` |

### Importing

`importing`. Bringing in sermons that are already posted somewhere: the list of what is there, and each one's recording. Its actions: `fetch`, `list`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [podcast](#podcast) | A podcast's feed | `importing.list`, `importing.fetch` |
| [youtube](#youtube) | YouTube | `importing.list`, `importing.fetch` |

### Notifying

`notify`. Telling the church something, asking it something and waiting for the answer, and taking requests from its people. Its actions: `ask`, `requests`, `tell`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [chat](#chat) | The agent's own chat | `notify.tell`, `notify.ask`, `notify.requests` |
| [email](#email) | Email | `notify.tell`, `notify.ask`, `notify.requests` |

### Publishing

`posting`. Putting a sermon up where people watch or listen, or finding one put up already, and bringing back its link. Its actions: `find`, `post`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [facebook](#facebook) | Facebook | `posting.post`, `posting.find` |
| [spotify](#spotify) | Spotify | `posting.post`, `posting.find` |
| [youtube](#youtube) | YouTube | `posting.post`, `posting.find` |

### Repository

`repository`. The church's own copy of its files, kept where others can read it and where its history is held. Its actions: `send`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [github](#github) | GitHub | `repository.send` |

### Storage

`storage`. Folders of the church's own where recordings are kept: one they arrive in, and one they are moved to when the work on them is done. Its actions: `fetch`, `file`.

| Provider | What it is | Its actions here |
| --- | --- | --- |
| [drive](#drive) | Google Drive | `storage.fetch`, `storage.file` |

## Each provider

### <a id="chat"></a>The agent's own chat

`chat`. The conversation the church already has with its agent. The simplest way to tell the church something or to ask it something, and the one every agent has. It only reaches a person when they next open the chat.

- **`notify.tell`:** Tell the church something. No answer is needed.
- **`notify.ask`:** Ask the church something and wait for the answer of the person who may give it. Hands back: What was answered, who answered, and when.
- **`notify.requests`:** Take what the church's people ask for.

Ways in, in the order they are preferred:

- **`chat`** (instructions for the agent, in `providers/chat/chat.md`). The agent writes in its chat with the church, and reads the answer there. *Needs:* Nothing to set up. It is slow when nobody is looking at the chat.

### <a id="drive"></a>Google Drive

`drive`. The church's Google Drive, where recordings are dropped into a folder to be taken in, and moved to another folder once the sermon is done.

- **`storage.fetch`:** Get the newest recording in the folder recordings arrive in, leaving out any the church has already taken in, and download it to this machine. Hands back: `file` (where it was downloaded to on this machine) and `original` (its name in the folder), or nothing when there is no recording waiting.
- **`storage.file`:** Move a recording, by its name, from the folder recordings arrive in to the folder for those that are done. It is moved, never copied or deleted. Hands back: `at`: when the move was confirmed, as an ISO time with its zone.

Ways in, in the order they are preferred:

- **`built-in`** (instructions for the agent, in `providers/drive/built-in.md`). The agent finds, downloads and moves the files through a connection to Google Drive that its own product gives it. *Needs:* An agent whose product has a connection to the church's Drive that can download a full-length recording and move a file. Some ask a person to approve every move; try the check before choosing it.
  - Set-up: The agent has fetched a recording and filed one through its built-in connection, and the church has seen the file land in the done folder. Follow "Check" in providers/drive/built-in.md with a person watching, then write what you learned in resources/drive/notes.md.
- **`website`** (instructions for the agent, in `providers/drive/website.md`). The agent works in a browser, at drive.google.com, signed in to the church's Google account. *Needs:* A browser the agent can use that stays signed in to the church's Google account, and that can save a downloaded file where the kit can read it.
  - Set-up: The agent has fetched a recording and filed one in the browser, and the church has seen the file land in the done folder. Follow "Check" in providers/drive/website.md with a person watching, then write what you learned in resources/drive/notes.md.
- **`apps-script`** (a program). A small script in the church's own Google account lists, downloads and moves recordings, and the kit asks it over the web. It can touch the two folders and nothing else. Nobody makes a key in Google Cloud: the script's address is the only key. *Needs:* The script in providers/drive/apps-script.gs, put in the church's Google account and deployed as a web app (the agent can do this in a browser), and its address kept as DRIVE_SCRIPT_URL in .env or the machine's environment.
  - Set-up: The script's address is available to this machine as DRIVE_SCRIPT_URL. Deploy the script as docs/from-drive.md says, and put its address in .env as DRIVE_SCRIPT_URL. Never write it in the repository.
  - Set-up: The script answers, and has moved a test file from the arrivals folder to the done folder. Run the script's testMove once from the script editor with a file named kit-test.txt in the arrivals folder, and see it land in the done folder (docs/from-drive.md). Then run `uv run kit provider drive --check`, which asks the deployed script which folders it knows and changes nothing.

Settings, in `config/drive.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `inbox` | The folder recordings arrive in, by its name as the church sees it in Drive ("Sermon uploads"). Never its address or id: those are private. | `""` |
| `done` | The folder recordings are moved to once the sermon is done, by its name ("Sermon uploads/Done"). Never its address or id. | `""` |
| `kinds` | What counts as a recording in the arrivals folder: the endings of the files' names. Anything else there is left alone. | `["mp3", "m4a", "wav", "aac", "flac", "ogg", "mp4", "mov", "m4v", "mkv", "webm"]` |

### <a id="email"></a>Email

`email`. Email between the agent and the church's people. It reaches a person wherever they are, and the thread is a record of what was asked and what was answered. An email's sender can be faked, so who may ask for what is the church's rule, not the email's word.

- **`notify.tell`:** Tell the church something. No answer is needed.
- **`notify.ask`:** Ask the church something and wait for the answer of the person who may give it. Hands back: What was answered, who answered, and when.
- **`notify.requests`:** Take what the church's people ask for by email.

Ways in, in the order they are preferred:

- **`built-in`** (instructions for the agent, in `providers/email/built-in.md`). The agent sends and reads email through a mailbox or a connection its own product gives it. *Needs:* An agent that can send email and read the replies. The addresses are kept in the agent's own settings, never in the repository.
  - Set-up: The agent has sent the church an email and read its reply. Send the person a short test, have them reply, and read the reply back to them in the chat.

Settings, in `config/email.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `to` | Who is written to, in words and by role: "the pastor", "the church mailbox". Never an address: the repository is public. | `""` |
| `answers_from` | Whose reply counts as the church's answer, in words and by role. Never an address. | `""` |
| `subject` | How the subject line begins, so the church can find these emails. | `"Sermons"` |

### <a id="facebook"></a>Facebook

`facebook`. The church's Facebook Page, where a sermon's video is put up as a post.

- **`posting.post`:** Put the sermon's video up on the church's Page with its title, words, cover and captions. Hands back: Under the place's name: `id` (the post's id), `url` (its address) and `at` (when it went up).
- **`posting.find`:** Look in the place for this sermon's post, made by hand or by an earlier try, and bring back its link. Nothing is put up. Hands back: Under the place's name: `id`, `url` and `at` of the post found, or nothing when it is not there.

Ways in, in the order they are preferred:

- **`built-in`** (instructions for the agent, in `providers/facebook/built-in.md`). The agent posts through a connection to Facebook that its own product gives it. *Needs:* An agent whose product has a connection to the church's Page that can post a full-length video. Some can post only a short Reel with little text, which will not do for a sermon; try the check before choosing it.
  - Set-up: The agent has posted to the Page once as a trial by its built-in connection, and the church has seen it. Post one sermon as a trial, show the church, and write what you learned in resources/facebook/notes.md.
- **`website`** (instructions for the agent, in `providers/facebook/website.md`). The agent posts in a browser, on the Page itself or in Meta Business Suite, signed in as someone who manages the Page. *Needs:* A browser the agent can use that stays signed in to an account that manages the church's Page, and that can choose a file to upload.
  - Set-up: The agent has posted to the Page once as a trial in the browser, and the church has seen it. Post one sermon as a trial, show the church, and write what you learned in resources/facebook/notes.md.
- **`token`** (a program). A program sends the video to Facebook's own web address with a token for the Page, waits while Facebook processes it, and brings back the link. Nobody is asked to approve each post. *Needs:* A Page token that can post to the church's Page (docs/publishing.md, "Facebook with a Page token"), and the Page's id. For a church whose agent's own connection asks a person to approve every post, or cuts a sermon down to a Reel.
  - Set-up: The token reads the church's Page. Make the token, keep it as docs/publishing.md says, write page_id in config/facebook.toml, and run `uv run kit provider facebook --check`. It reads the Page back and changes nothing.
  - Set-up: A sermon has been posted to the Page once as a trial with the token, and the church has seen it. Post one sermon as a trial and show the church. Look at the post signed out as well: a post only its makers can see means the Meta app is not yet live.

Settings, in `config/facebook.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `page` | The church's Page, by its name, so the agent can tell it is posting as the Page and not as a person. | `""` |
| `page_id` | For the way "token": the Page's id, the long number in the Page's own address or under About, then Page transparency. It is public. | `""` |
| `credential` | For the way "token", on an agent that keeps the token in a secure store of its own: the name the token has there. On Muse it is written like custom.facebook-page, and Muse puts the token on each request itself. Left empty, the token is read from FACEBOOK_PAGE_TOKEN in the machine's environment. | `""` |
| `captions_locale` | For the way "token": the language the sermon's subtitle file is in, as Facebook names languages. | `"en_US"` |

### <a id="gemini"></a>Google Gemini

`gemini`. A language model from Google that a program can ask. It answers the thinking steps (reading a transcript, reading a picture, writing the posts) in the agent's place, for a church with no agent or one that wants to save its agent's effort. Its free tier is enough for a church's week.

- **`answering.answer`:** Send a step's instructions and material, and a picture when the step has one, and bring back the model's reply. Hands back: `text` (the model's reply) and `model` (the model that wrote it, saved with the answer).

Ways in, in the order they are preferred:

- **`key`** (a program). The kit sends the job to Gemini's own web address with a key. Nobody needs to be signed in, and nothing is asked of the agent. *Needs:* A free Gemini key, made at aistudio.google.com with a Google account. On a machine of its own it goes in .env or the environment as GEMINI_API_KEY; on an agent that keeps keys in a secure store of its own, it is named there instead.
  - Set-up: A Gemini key is available to this machine. Make a free key at aistudio.google.com and put it in .env as GEMINI_API_KEY, or in the machine's environment. On an agent with a secure store of its own, keep it there and write its name as 'credential' in config/gemini.toml. Then run `uv run kit provider gemini --check`.

Settings, in `config/gemini.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `model` | The Gemini model to ask. A thinking tool's own `model` setting, when it has one, is asked instead. | `"gemini-4-hydrogen"` |
| `credential` | On an agent that keeps the key in a secure store of its own: the name the key has there. On Muse it is written like custom.gemini, and Muse puts the key on each request itself. Left empty, the key is read from GEMINI_API_KEY in the machine's environment or .env. | `""` |

### <a id="github"></a>GitHub

`github`. Where the church's repository is kept: its sermon data, flows, settings and the agent's notes. Sending a change there is what saves the church's work, and GitHub then rebuilds the website.

- **`repository.send`:** Send what has changed in the church's folder as one saved change. Hands back: The name of the saved change (the commit), or nothing when nothing had changed.

Ways in, in the order they are preferred:

- **`git-push`** (a program). git itself commits what changed and pushes it. *Needs:* A machine where `git push` to the church's repository works: a person's own computer signed in to GitHub, or a machine that has been given the church's token for git.
  - Set-up: git is installed. Install git from git-scm.com.
  - Set-up: `git push` to the church's repository works from this machine. Run `uv run kit provider github --check`. It asks GitHub whether a push would be accepted, and pushes nothing.
- **`token`** (a program). The changed files go to GitHub's own web address with a token, as one saved change: text, pictures, removals and renames. git is used only on the machine itself, to see what has changed. *Needs:* A fine-grained token for the church's repository alone, with Contents set to read and write. For a machine where git cannot be given the token, such as an agent that keeps it in a secure store of its own.
  - Set-up: git is installed (it is only used to see what has changed). Install git from git-scm.com.
  - Set-up: The token can write to the church's repository. Make the token, keep it as docs/saving.md says, and run `uv run kit provider github --check`. It reads the repository back and changes nothing.
- **`built-in`** (instructions for the agent, in `providers/github/built-in.md`). The agent sends the changed files through a connection to GitHub that its own product gives it. *Needs:* An agent whose built-in connection to GitHub can send every changed file, pictures and removals included. Many cannot; try the check before choosing it.
  - Set-up: The agent has sent a change through its built-in connection, pictures and a removal included, and the repository shows it. Follow "Check" in providers/github/built-in.md with a person watching.

Settings, in `config/github.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `paths` | The folders and files that are sent. | `["data", "flows", "config", "resources", "agent", "branding", "custom", "church.toml"]` |
| `repository` | The church's repository on GitHub, as owner/name. Left empty, it is read from the folder's own `origin`. | `""` |
| `branch` | The branch the website is built from. | `"main"` |
| `credential` | For the way "token", on an agent that keeps the token in a secure store of its own: the name the token has there. On Muse it is written like custom.github-sermons, and Muse puts the token on each request itself. Left empty, the token is read from GITHUB_TOKEN in the machine's environment. | `""` |

### <a id="podcast"></a>A podcast's feed

`podcast`. Any podcast, read through its feed: the public address every podcast host publishes, which lists each episode with its audio file. It is how sermons that are already posted to a podcast are brought in, whichever host the church uses. Nothing can be posted through a feed; posting is the host's own provider (Spotify has one).

- **`importing.list`:** Fetch the feed (`feed`) as it stands now. Hands back: The feed itself, for a tool to read the episodes from.
- **`importing.fetch`:** Download one episode's audio file to this machine. Hands back: The path of the downloaded file.

Ways in, in the order they are preferred:

- **`feed`** (a program). The kit fetches the feed's address, and an episode's audio file from the address the feed gives. Both are public, so there is nothing to sign in to. *Needs:* The feed's address, for listing. A podcast host shows it in the show's settings, as the RSS feed.

Settings, in `config/podcast.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `feed` | The address of the podcast's feed. A podcast host shows it in the show's settings, as the RSS feed. Spotify's `also_feed` reads the same address. | `""` |

### <a id="spotify"></a>Spotify

`spotify`. Spotify for Creators, where the church's podcast is hosted and each sermon is put up as an episode. Spotify also publishes the podcast's feed, which other podcast apps read.

- **`posting.post`:** Put the sermon up as an episode of the church's show, with its title, words and art. Hands back: Under the place's name: `id` (the episode's id), `url` (the episode's page) and `at` (when it went up). With `also_feed`, an entry under `podcast` as well, once the feed shows the episode.
- **`posting.find`:** Look in the place for this sermon's post, made by hand or by an earlier try, and bring back its link. Nothing is put up. Hands back: Under the place's name: `id`, `url` and `at` of the post found, or nothing when it is not there.

Ways in, in the order they are preferred:

- **`website`** (instructions for the agent, in `providers/spotify/website.md`). The agent uploads in a browser, at Spotify for Creators, signed in to the church's account. Spotify offers a program no way to upload an episode, so this is the way in. *Needs:* A browser the agent can use that stays signed in to the church's Spotify account, and that can choose a file to upload.
  - Set-up: The agent has posted an episode once as a trial, and the church has seen it. Post one sermon as a trial, show the church, and write what you learned in resources/spotify/notes.md.

Settings, in `config/spotify.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `show` | The church's show, by its name, so the agent can tell it is in the right one. | `""` |
| `send` | What goes up as the episode: "audio" (the recording's sound) or "video" (Spotify shows video where it can and plays the sound elsewhere). | `"audio"` |
| `also_feed` | After posting, also read the show's own feed and bring back the episode's entry there (the address of its audio file), filed under the place `podcast`. The website plays a sermon's sound from that address. The feed's address is the `podcast` provider's setting `feed`, in config/podcast.toml. | `true` |

### <a id="youtube"></a>YouTube

`youtube`. The church's YouTube channel, where a sermon's video is put up.

- **`posting.post`:** Put the sermon's video up on the church's channel with its title, words, picture and captions. Hands back: Under the place's name: `id` (the video's id), `url` (its address) and `at` (when it went up).
- **`posting.find`:** Look in the place for this sermon's post, made by hand or by an earlier try, and bring back its link. Nothing is put up. Hands back: Under the place's name: `id`, `url` and `at` of the post found, or nothing when it is not there.
- **`importing.list`:** List the videos in the playlist or channel the church imports from (`import_from`), with the details of each one not already known: its title, when it went up, its description, length and thumbnail. Private, deleted, members-only, upcoming and live videos are counted and left out. Hands back: `listed` (the id of every video there), `videos` (for each new one: `id`, `title`, `url`, `published` or only its `day`, `description`, `duration` in seconds, `picture`), `skipped` (how many, by reason), `left` (new videos not asked about because YouTube refused) and `held` (left for later by a limit).
- **`importing.fetch`:** Download one video to this machine: its sound alone, or its picture and sound. Hands back: The path of the downloaded file.

Ways in, in the order they are preferred:

- **`built-in`** (instructions for the agent, in `providers/youtube/built-in.md`; for publishing only). The agent uploads through a connection to YouTube that its own product gives it. *Needs:* An agent whose product has a connection to YouTube that can upload a video and set its title, description, thumbnail, captions and who can see it. Few do.
  - Set-up: The agent has posted to YouTube once as a trial by its built-in connection, and the church has seen it. Post one sermon as a trial, set so that only people with the link can see it, show the church, and write what you learned in resources/youtube/notes.md.
- **`website`** (instructions for the agent, in `providers/youtube/website.md`; for publishing only). The agent uploads in a browser, in YouTube Studio, signed in to the church's channel. *Needs:* A browser the agent can use that stays signed in to the church's Google account, and that can choose a file to upload. Nothing else to set up.
  - Set-up: The agent has posted to YouTube once as a trial in the browser, and the church has seen it. Post one sermon as a trial, set so that only people with the link can see it, show the church, and write what you learned in resources/youtube/notes.md.
- **`yt-dlp`** (a program; for importing only). The kit reads YouTube with yt-dlp, a free program. There is no account and nothing to sign in to: it sees only what anyone could see. It is the way in for bringing sermons in, and needs no choosing. *Needs:* yt-dlp, installed with `uv sync --extra youtube`, and a home or office connection: YouTube refuses requests for a video's details, and downloads, from GitHub and other hosted servers. Listing a playlist works anywhere.
  - Set-up: The program that reads YouTube (yt-dlp) is installed. Run `uv sync --extra youtube` in the church's folder.

Settings, in `config/youtube.toml` beside `way` and `fallback`:

| Setting | What it is | Unless the church says otherwise |
| --- | --- | --- |
| `import_from` | For importing: the playlist or channel sermons are brought in from, by its address (a playlist's id will do). A channel's address brings in its videos and its past live streams. This is not `playlist`, the playlist a posted video is added to. | `""` |
| `pause` | For importing: seconds to wait between requests for videos' details, so YouTube does not refuse them. | `2.0` |
| `channel` | The church's channel, in words or by its public address, so the agent can tell it is in the right one. | `""` |
| `visibility` | Who can see the video once it is up: "public", "unlisted" or "private". | `"public"` |
| `playlist` | A playlist to add the video to, by its address. Leave empty for none. | `""` |
| `made_for_kids` | What to answer when YouTube asks whether the video is made for children. A sermon is not. | `false` |
| `altered` | What to answer when YouTube asks whether the video is altered or synthetic content, for every sermon the church posts: true for a church whose recordings are all AI-generated or altered, such as test sermons with a made-up voice. Leave it false for real sermons; a single sermon is marked with `uv run kit set SERMON altered true`. | `false` |
| `altered_note` | The line added at the end of the description of a video marked as altered or synthetic, so viewers are told too. | `"This video contains AI-generated or altered content."` |
