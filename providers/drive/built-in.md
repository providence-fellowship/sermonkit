Use the connection to Google Drive that your own product gives you. Recordings arrive in
the church's folder "$inbox", and are moved to "$done" once the sermon is done. Make
sure the connection is acting for the church's Google account, or for one the folders
are shared with, and not for a person's own Drive.

Know what your connection does before you rely on it. Some cannot download a file as
large as a full recording, and some ask a person to approve every move. If yours asks
for approval each time, tell the church: the way "apps-script" moves a file with no
approval (`uv run kit provider drive`).

Never write a file's id, a folder's address or a sharing link in the church's
repository, in a log or in your answer. Name them in words.

## storage.fetch

1. List the files in "$inbox". A recording is a file whose name ends in one of:
   $kinds. Leave anything else alone.
2. Leave out any recording whose name is among those this church has already taken in
   (listed below). Of the rest, take the newest by when it was last changed.
3. Download it, under its own name, to the folder named below. Do not rename it,
   convert it or cut it.

If no recording is waiting, say so and hand back that there is none.

## storage.file

Move the file named below from "$inbox" to "$done". Move it: never copy it, and never
delete it or put it in the bin. Then read the file's folder again and confirm it is in
"$done".

If there is no such file in "$inbox", look in "$done": if it is already there, it was
filed earlier, and that counts. If it is in neither, stop and say so.

## Check

List the files in "$inbox" and in "$done" through the connection, and confirm they are
the church's folders. Then, with a person watching, put a small test file in "$inbox",
move it to "$done", confirm it landed, and put the test file in the bin. Write what you
learned in resources/drive/notes.md.
