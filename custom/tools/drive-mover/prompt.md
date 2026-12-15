Move this sermon's original recording out of the upload folder into the done folder in
the Drive of $church.

1. Find the recording's Drive file id: the file in the upload folder that this sermon was
   taken in from (the material below gives the name it arrived with).
2. Send that file id to the church's Apps Script endpoint, as README.md beside this
   prompt describes (on Muse, through the agent's own drive-mover helper, which
   reads the address from the private file). The endpoint's address is a secret. Read it from your private
   file; never write it in this repository, in a log or in your answer.
3. Confirm the move by reading the file's parent folder afterwards.

Rules:

- Move, never delete, and never copy.
- Do this only once the sermon is posted everywhere the flow posts it.
- If the endpoint refuses or fails, hand back `null` for `custom-filed`. The original
  stays in the upload folder, which blocks nothing; the step is tried again on the next
  run. Note the failure in the run log.

Hand back `custom-filed` with `at`, the time the move was confirmed, with its zone
(like `2026-12-20T14:05:00-06:00`).
