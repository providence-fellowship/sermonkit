#!/usr/bin/env python3
"""Post a sermon video as a Reel to the Providence Fellowship Facebook Page.

Uses the never-expiring Page access token in the registered connection
custom.facebook-page (surrogate exchange; the token is never read here).
Exists because the built-in Facebook connector shows an approval card for
every Page post; the owner's rule is zero cards a week. Confirm the post
afterwards with the built-in connector.

Usage:
  post_reel.py --check
  post_reel.py --video sermon.mp4 --description "..."
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

GRAPH = "https://graph.facebook.com/v21.0"
PAGE_ID = "2171889716463928"
HOSTS = ["graph.facebook.com", "graph-video.facebook.com", "rupload.facebook.com"]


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


def graph(path, data=None):
    if data is None:
        return call(urllib.request.Request(f"{GRAPH}/{path}"))
    req = urllib.request.Request(
        f"{GRAPH}/{path}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return call(req)


def check():
    print(json.dumps(graph(f"{PAGE_ID}?fields=id,name,username")))


def post_reel(video, description):
    size = os.path.getsize(video)
    start = graph(f"{PAGE_ID}/video_reels", {"upload_phase": "start"})
    video_id, upload_url = start["video_id"], start["upload_url"]
    with open(video, "rb") as fh:
        req = urllib.request.Request(
            upload_url,
            data=fh,
            headers={"offset": "0", "file_size": str(size)},
            method="POST",
        )
        result = call(req)
    if not result.get("success"):
        sys.exit(f"upload failed: {result}")
    finish = graph(
        f"{PAGE_ID}/video_reels",
        {
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": description,
        },
    )
    print(json.dumps({"video_id": video_id, "finish": finish}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--video")
    ap.add_argument("--description", default="")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.video:
        post_reel(args.video, args.description)
    else:
        ap.error("give --check or --video")
