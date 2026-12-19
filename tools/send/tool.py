"""Save the church's work to its repository, through the repository's provider.

This is the sermon side: nothing private goes out, the step is marked done in what is
sent, and the note says which sermon it was. Getting it there is the provider's.
"""

from __future__ import annotations

from kit import ROOT
from kit.check import PUBLIC_FOLDERS, Report, check_private


def run_all(job) -> dict:
    report = Report()
    for name in PUBLIC_FOLDERS:
        check_private(ROOT / name, report)
    if report.errors:
        raise SystemExit("Nothing was sent, because something private is written where the public can read it:\n  " + "\n  ".join(report.errors))
    sermons = job.batch
    one = sermons[0] if len(sermons) == 1 else {}
    title = one.get("title") or one.get("id") or f"{len(sermons)} sermons"
    from kit import runner

    for line in runner.only_here():  # what another machine would not have
        job.log(f"note: {line}")
    job.mark_done()  # so that what is sent already says this step is done
    try:
        job.through(message=job.settings["message"].format(title=title, id=one.get("id", "")))
    except BaseException:
        job.unmark()
        raise
    return {}
