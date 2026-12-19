<!-- Written by `uv run kit flows write` from weekly.toml. Do not edit this page: change the .toml and run that again. -->

# The weekly sermon, from recording to everywhere

The owner hands over the raw recording through the private upload form (or by email). It is transcribed and read, slide options and post wording are prepared, the owner approves by email, and only then is it cut, levelled, made into a video and posted to YouTube, Spotify and Facebook, and onto the sermon website.

**What starts it:** The form script emails the agent on submission; an hourly Sunday/Monday backstop check catches a missed email. The agent fetches the submission with custom-fetch-submission (its prompt.md), then runs `uv run kit start weekly`. Never run `uv run kit go --start` without `--flow`: it would also run the website flow's podcast import.

```mermaid
flowchart TD
  take_in["Fetch the owner's submission"]:::agent
  transcribe["Transcribe with Whisper"]:::code
  read["Read the transcript"]:::agent
  slide["Make the church slide"]:::code
  posts["Write the posts"]:::agent
  propose["Email the proposal to the owner"]:::agent
  approve{{"Pause: The owner approves by replying to the proposal email from..."}}:::person
  cut["Cut the recording to the sermon"]:::code
  level["Level the audio"]:::code
  subtitles["Make subtitles from the transcript"]:::code
  video["Make a video from the audio and the picture"]:::code
  youtube["Post the sermon to a place"]:::agent
  podcast["Post the sermon to a place"]:::agent
  facebook["Post to the Facebook Page"]:::code
  file["Move the recording to the done folder"]:::agent
  publish["Save the church's work to its repository"]:::code
  take_in --> transcribe
  transcribe --> read
  read --> slide
  read --> posts
  slide --> propose
  posts --> propose
  propose --> approve
  approve --> cut
  cut --> level
  cut --> subtitles
  level --> video
  slide --> video
  approve --> video
  approve --> youtube
  video --> youtube
  subtitles --> youtube
  approve --> podcast
  video --> podcast
  approve --> facebook
  video --> facebook
  youtube --> file
  podcast --> file
  facebook --> file
  youtube --> publish
  podcast --> publish
  facebook --> publish
  classDef code fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef agent fill:#fef3c7,stroke:#d97706,color:#0f172a
  classDef person fill:#d1fae5,stroke:#059669,color:#0f172a
```

Blue steps are done by code. Yellow steps are done by the agent. Green steps wait for a person.

## The steps

### 1. Fetch the owner's submission

- **Tool:** `custom-fetch-submission`. The agent fetches the newest unprocessed submission from the church's private upload form (or the owner's email with the recording attached), downloads the recording, writes work/submission/submission.json with the details exactly as given, and this tool's code then begins the sermon from it. Details are the person's word and are never guessed.
- **Who:** the agent does it, following the tool's description.
- **Needs:** nothing.
- **Gives:** recording.
- **Gives when it is there to be found:** date, title, speaker, passage.
- **Set for this step:** `date_when_missing` = `last-sunday`.

Details come from the upload form or the owner's email and are the person's word: anchor verse as passage, preacher as speaker, sermon title as title. Never guess them.

### 2. Transcribe with Whisper

- **Tool:** `transcribe`. Turns the recording into a transcript of timed sentences, with the Whisper speech-to-text model running on this machine. Uses a graphics card when there is one, and the processor otherwise. Where Whisper leaves a stretch of sound without words, often a reading of Scripture, it transcribes that stretch again on its own (docs/fixing-things.md, "Words missing from a transcript").
- **Who:** code runs it.
- **Needs:** recording (and uses, when there: title, speaker, passage).
- **Gives:** transcript.
- **Comes after:** Fetch the owner's submission.

### 3. Read the transcript

- **Tool:** `read-transcript`. Reads the sermon's transcript and writes a short summary, tags it with topics from the church's list, marks the stretches that teach on a topic, names the passage it is preached from, and tidies the title. For a recording of a whole service it also finds where the sermon starts and stops. Everything comes from the transcript; nothing is guessed.
- **Who:** the agent does it, following the tool's description.
- **Needs:** transcript (and uses, when there: title, speaker, passage, length, picture).
- **Gives:** summary.
- **Gives when it is there to be found:** topics, sections, passage, topical, title, where the sermon is.
- **Set for this step:** `whole_service` = `True`.
- **Comes after:** Transcribe with Whisper.

The recording starts with noise and an opening prayer, so the reader also finds where the sermon starts (the Amen) and ends. The title is the owner's and is never reworded.

### 4. Make the church slide

- **Tool:** `custom-slide-church`. Draws the sermon's picture in the church's bands layout (title top band, passage bottom left, speaker bottom right, logo right) over a gradient background. Renders the options named in settings; the first choice becomes the sermon's picture and the rest are left in the step folder to attach to the approval email.
- **Who:** code runs it.
- **Needs:** title (and uses, when there: passage, speaker, date).
- **Gives:** picture.
- **Comes after:** Read the transcript.

Renders a few options; the first choice becomes the sermon's picture and the others are attached to the approval email. If the owner picks another, set it with `uv run kit set SERMON picture ...` before the video is made.

### 5. Write the posts

- **Tool:** `write-posts`. Writes the title and the words to post with the sermon in each place the church posts to, from the sermon's summary and details. The words are kept with the sermon, under each place. A sermon with no speaker is posted naming no one.
- **Who:** the agent does it, following the tool's description.
- **Needs:** title (and uses, when there: summary, transcript, speaker, passage, sections).
- **Gives:** wording.
- **Set for this step:** `places` = `['youtube', 'spotify', 'facebook']`.
- **Comes after:** Read the transcript.

### 6. Email the proposal to the owner

- **Tool:** `custom-send-proposal`. The agent emails one proposal from its own mailbox to the church mailbox: the trim point with the sentences around it, the slide options attached, the summary, every post's wording, and any uncertain words. The owner approves by replying in that thread; no reply means nothing is posted and one reminder goes the next morning.
- **Who:** the agent does it, following the tool's description.
- **Needs:** title, wording, picture (and uses, when there: date, speaker, passage, summary, where the sermon is).
- **Gives:** proposal sent.
- **Comes after:** Make the church slide, Write the posts.

One proposal email to the church mailbox, slide options attached. No reply means nothing is posted; one reminder the next morning.

### 7. Pause: The owner approves by replying to the proposal email from...

The owner approves by replying to the proposal email from the church mailbox: the trim point with the sentences around it, the slide options, the summary, every post's wording, and any uncertain words. No reply means nothing is posted; send one reminder the next morning.

- **Who:** a person. Nothing after this step happens until someone records that it is done.
- **Comes after:** Email the proposal to the owner.

### 8. Cut the recording to the sermon

- **Tool:** `cut-recording`. Trims a recording of a whole service down to the sermon, using the start and stop that were found in the transcript. The transcript and the topic sections are moved to match, so nothing has to be transcribed again, and each place that still holds the whole service is given the offset that keeps the website's times right there.
- **Who:** code runs it.
- **Needs:** recording, where the sermon is (and uses, when there: transcript, sections, places).
- **Changes:** recording, transcript, where the sermon is, sections, places.
- **Comes after:** Pause: The owner approves by replying to the proposal email from....

### 9. Level the audio

- **Tool:** `level-audio`. Brings the recording's loudness to a steady, standard level, so quiet and loud sermons play alike. Measures first, then corrects in a second pass. A video keeps its picture untouched.
- **Who:** code runs it.
- **Needs:** recording.
- **Gives:** loudness.
- **Changes:** recording.
- **Comes after:** Cut the recording to the sermon.

### 10. Make subtitles from the transcript

- **Tool:** `make-subtitles`. Writes a subtitle file from the transcript's timed sentences, with long sentences split into captions short enough to read.
- **Who:** code runs it.
- **Needs:** transcript.
- **Gives:** subtitles.
- **Comes after:** Cut the recording to the sermon.

### 11. Make a video from the audio and the picture

- **Tool:** `make-video`. Makes a video that shows the sermon's picture for the length of its audio, for places that only take video. The audio recording is kept as it is. A recording that is already a video becomes the sermon's video as it stands.
- **Who:** code runs it.
- **Needs:** recording, picture.
- **Gives:** video.
- **Comes after:** Level the audio, Make the church slide, Pause: The owner approves by replying to the proposal email from....

One still-slide video file for YouTube, Spotify and Facebook: 30 frames a second, a keyframe every 10 seconds.

### 12. Post the sermon to a place

- **Tool:** `post`. Puts the sermon up in one place with the title and words written for that place, and brings back the link. A flow uses it once for each place: YouTube, Spotify, Facebook, or any other the church has a provider for. How the place is reached is the provider's, by the way in the church chose.
- **Who:** the agent does it, following the tool's description.
- **Needs:** recording, wording (and uses, when there: video, picture, subtitles, title, date, altered or ai-made).
- **Gives:** places.
- **Set for this step:** `place` = `youtube`.
- **Comes after:** Pause: The owner approves by replying to the proposal email from..., Make a video from the audio and the picture, Make subtitles from the transcript.

### 13. Post the sermon to a place

- **Tool:** `post`. Puts the sermon up in one place with the title and words written for that place, and brings back the link. A flow uses it once for each place: YouTube, Spotify, Facebook, or any other the church has a provider for. How the place is reached is the provider's, by the way in the church chose.
- **Who:** the agent does it, following the tool's description.
- **Needs:** recording, wording (and uses, when there: video, picture, subtitles, title, date, altered or ai-made).
- **Gives:** places.
- **Set for this step:** `place` = `spotify`.
- **Comes after:** Pause: The owner approves by replying to the proposal email from..., Make a video from the audio and the picture.

Spotify takes the video file, not audio alone.

### 14. Post to the Facebook Page

- **Tool:** `custom-post-facebook-page`. Posts the sermon video to the church Facebook Page through the Meta Graph API (Page videos edge, chunked upload), waits for processing, and brings back the link. Refuses if the sermon is already on Facebook. The caption is the facebook wording exactly; public.
- **Who:** code runs it.
- **Needs:** recording, wording (and uses, when there: video, picture, subtitles, title, date, altered or ai-made).
- **Gives:** places.
- **Comes after:** Pause: The owner approves by replying to the proposal email from..., Make a video from the audio and the picture.

### 15. Move the recording to the done folder

- **Tool:** `custom-drive-mover`. The agent asks the church's own Apps Script endpoint to move the original recording from the upload folder to the done folder in the church's Drive. The endpoint can move a file between those two folders and do nothing else. README.md in this folder says why it exists and how to rebuild it.
- **Who:** the agent does it, following the tool's description.
- **Needs:** title (and uses, when there: recording, places).
- **Gives:** filed.
- **Comes after:** Post the sermon to a place, Post the sermon to a place, Post to the Facebook Page.

The original recording is moved from the upload folder to the done folder, never deleted. Do this before `publish`, so that the note of it is sent with the rest. If the move fails, publish anyway; this step is tried again on the next run.

### 16. Save the church's work to its repository

- **Tool:** `send`. Sends what has changed in the church's folder (the sermon data, flows, settings, resources, branding, the agent's notes and everything in custom/) to the church's repository, as one saved change. The website is then rebuilt from it. How it gets there is the repository provider's: by `git push`, by a token, or by the agent's own connection.
- **Who:** code runs it.
- **Needs:** nothing (and uses, when there: title).
- **Comes after:** Post the sermon to a place, Post the sermon to a place, Post to the Facebook Page.

After this step the agent opens the sermon's page and checks it plays, and writes the run log.
