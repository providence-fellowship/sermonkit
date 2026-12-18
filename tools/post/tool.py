"""Post a sermon to one place, where the church's way in to that place is a program.

This is the sermon side: which place, the title and words written for it, and which
files go up. Getting it there is the provider's. Where the way in is the website or the
agent's own connection, this file is not used: the agent is given `prompt.md`.
"""

from __future__ import annotations


def run(job) -> dict:
    place = job.settings["place"]
    there = ((job.record.get("places") or {}).get(place) or {}).get("url")
    if there:
        raise SystemExit(f"This sermon is already posted to {place}: {there}. Nothing was posted.")
    wording = (job.needs.get("wording") or {}).get(place) or {}
    if not wording.get("words"):
        raise SystemExit(f"There is no wording for the place '{place}'. A step that writes the posts has to come first, with '{place}' among its places.")
    title = wording.get("title") or job.needs.get("title") or ""
    # Look first, where the way in can: a post made by hand or by an earlier try is taken, not made again.
    there = job.also("find", place=place, title=title, words=wording["words"], date=str(job.needs.get("date") or ""))
    if there:
        job.log(f"already in {place}, so it was not posted again: {there.get('url')}")
        return {"places": {place: there}}
    file = (job.needs.get("video") or job.needs.get("recording") or {}).get("file") or ""
    handed = job.through(
        place=place,
        title=title,
        words=wording["words"],
        file=file,
        picture=(job.needs.get("picture") or {}).get("file") or "",
        subtitles=(job.needs.get("subtitles") or {}).get("file") or "",
        date=str(job.needs.get("date") or ""),
    )
    return {"places": {place: handed}}
