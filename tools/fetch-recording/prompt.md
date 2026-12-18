Fetch this sermon's recording for $church from the place it is posted, into the folder
`work/` keeps for it, so the steps after this one can work on it.

What to fetch: `$want` ("audio" is the sound alone; "video" is the picture and sound,
for a step that cuts the video). Fetch it from the place `$place`, or, when that is
empty, from the first place the sermon plays at. Nothing is posted or changed there.

Hand back `recording`: `file` (where it is on this machine), `original` (the file's
name), `kind` ("audio" or "video") and `duration` (seconds).
