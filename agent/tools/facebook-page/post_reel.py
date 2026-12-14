#!/usr/bin/env python3
"""Post a sermon video to the Providence Fellowship Facebook Page.

Fallback tool, used only because the built-in Facebook connector shows an
approval card for every Page post and cannot be told to stop, and nobody is
there to press it each week (owner rule: zero cards; approval is by email).
Confirm the published post afterwards with the built-in connector.

Uses the Page access token in the registered connection custom.facebook-page
(surrogate exchange; the token is never read here). The token was made from
the church Facebook sign-in; see "What this depends on" in agent/flow.md.

A sermon is a half-hour widescreen video, so this posts to the Page videos
edge, NOT video_reels: the Reels API only accepts 9:16 video of 3 to 90
seconds. Facebook may still present the post as a Reel; that is its choice.

Refuses to post a sermon already posted to Facebook: it takes the sermon's
id and checks that sermon's record (published_to) and the run logs first.
Waits for Facebook to finish processing, then prints the post link as JSON.

Usage:
  post_reel.py --check
  post_reel.py --sermon-id 2026-12-20-example --video sermon.mp4 \
      --description "post wording"
  post_reel.py --sermon-id test --video sermon.mp4 --description "x" --draft
  post_reel.py --delete <video-id>
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

GRAPH = "https://graph.facebook.com/v21.0"
PAGE_ID = "2171889716463928"
HOSTS = ["graph.facebook.com", "graph-video.facebook.com", "rupload.facebook.com"]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


OPENER = urllib.request.build_opener(NoRedirect())


def call(req):
    add_surrogate_to_request(req, "custom.facebook-page", allowed_hosts=HOSTS)
    try:
        with OPENER.open(req, timeout=600) as resp:
            return read_json_response(resp)
    except urllib.error.HTTPError as e:
        sys.exit(f"Graph API error {e.code}: {e.read().decode(errors='replace')}")


def graph(path, data=None, method=None):
    if data is None:
        return call(urllib.request.Request(f"{GRAPH}/{path}", method=method))
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(
        f"{GRAPH}/{path}",
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    return call(req)


def check():
    print(json.dumps(graph(f"{PAGE_ID}?fields=id,name,username")))


def refuse_if_already_posted(sermon_id):
    record = os.path.join(REPO, "data", "sermons", f"{sermon_id}.json")
    if os.path.exists(record):
        with open(record) as fh:
            published = json.load(fh).get("published_to") or {}
        if published.get("facebook"):
            sys.exit(
                f"refusing: {sermon_id} already has a Facebook link "
                f"in its record: {published['facebook']}"
            )
    log_dir = os.path.join(REPO, "agent", "log")
    if os.path.isdir(log_dir):
        for name in sorted(os.listdir(log_dir)):
            if not name.endswith(".md"):
                continue
            with open(os.path.join(log_dir, name), errors="replace") as fh:
                text = fh.read()
            if sermon_id in text and "facebook.com" in text.lower():
                sys.exit(
                    f"refusing: agent/log/{name} already mentions "
                    f"{sermon_id} with a Facebook link"
                )


def transfer_chunk(session_id, chunk, start_offset):
    boundary = uuid.uuid4().hex
    head = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="upload_phase"\r\n\r\n'
        "transfer\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="upload_session_id"\r\n\r\n'
        f"{session_id}\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="start_offset"\r\n\r\n'
        f"{start_offset}\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="video_file_chunk"; '
        'filename="chunk.mp4"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    tail = f"\r\n--{boundary}--\r\n".encode()
    body = head + chunk + tail
    req = urllib.request.Request(
        f"{GRAPH}/{PAGE_ID}/videos",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    return call(req)


def wait_until_ready(video_id, timeout=1800):
    deadline = time.time() + timeout
    while True:
        info = graph(
            f"{video_id}?fields=status,permalink_url,published,length,title"
        )
        status = (info.get("status") or {}).get("video_status")
        if status == "ready":
            return info
        if status in ("error", "upload_failed", "expired"):
            sys.exit(f"Facebook processing failed: {json.dumps(info)}")
        if time.time() > deadline:
            sys.exit(f"timed out waiting for processing; last: {json.dumps(info)}")
        time.sleep(15)


def post_video(sermon_id, video, description, draft):
    refuse_if_already_posted(sermon_id)
    size = os.path.getsize(video)
    start = graph(
        f"{PAGE_ID}/videos",
        {"upload_phase": "start", "file_size": str(size)},
    )
    session_id = start["upload_session_id"]
    video_id = start.get("video_id")
    offset = int(start.get("start_offset", 0))
    end = int(start.get("end_offset", size))
    with open(video, "rb") as fh:
        while offset < size:
            fh.seek(offset)
            chunk = fh.read(min(end - offset, 8 * 1024 * 1024) or 8 * 1024 * 1024)
            if not chunk:
                break
            result = transfer_chunk(session_id, chunk, offset)
            offset = int(result.get("start_offset", offset + len(chunk)))
            end = int(result.get("end_offset", size))
    finish_data = {
        "upload_phase": "finish",
        "upload_session_id": session_id,
        "description": description,
    }
    if draft:
        finish_data["published"] = "false"
        finish_data["unpublished_content_type"] = "DRAFT"
    finish = graph(f"{PAGE_ID}/videos", finish_data)
    if not finish.get("success", True):
        sys.exit(f"finish failed: {finish}")
    if not video_id:
        video_id = finish.get("id") or finish.get("video_id")
    info = wait_until_ready(video_id)
    permalink = info.get("permalink_url") or ""
    link = (
        permalink
        if permalink.startswith("http")
        else f"https://www.facebook.com{permalink}"
    )
    print(
        json.dumps(
            {
                "sermon_id": sermon_id,
                "video_id": video_id,
                "draft": draft,
                "published": info.get("published"),
                "length": info.get("length"),
                "link": link,
            }
        )
    )


def delete(video_id):
    print(json.dumps(graph(video_id, method="DELETE")))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sermon-id")
    ap.add_argument("--video")
    ap.add_argument("--description", default="")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--delete")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.delete:
        delete(args.delete)
    elif args.video and args.sermon_id:
        post_video(args.sermon_id, args.video, args.description, args.draft)
    else:
        ap.error("give --check, --delete, or --sermon-id with --video")
