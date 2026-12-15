"""Post the sermon video to the church Facebook Page (Graph API, Page videos edge).

Why this tool exists: the agent's built-in Facebook connection asks a person to
approve every Page post and cannot be told to stop; the owner accepts zero such
cards a week (approval is by email). Confirm the post afterwards with the
connection. A sermon is half-hour widescreen, so this uses the Page videos
edge, not video_reels (9:16, 3-90 seconds only); Facebook may still present it
as a Reel.

Key: on Muse, the Page token is in its secure store (custom.facebook-page) and
is swapped in as a bearer header; it is never read here. Another agent sets
FACEBOOK_PAGE_TOKEN in the environment instead. See agent/setup.md to remake it.
"""
from __future__ import annotations
import json, os, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from datetime import datetime, timezone
from pathlib import Path

GRAPH="https://graph.facebook.com/v21.0"
HOSTS=["graph.facebook.com","graph-video.facebook.com","rupload.facebook.com"]
try:
    sys.path.insert(0,"/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import add_surrogate_to_request, read_json_response
except Exception:
    add_surrogate_to_request=None
    def read_json_response(resp): return json.loads(resp.read().decode() or "{}")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused, verify the endpoint")
OPENER=urllib.request.build_opener(NoRedirect())
PAGE_ID=None
def call(req):
    if add_surrogate_to_request:
        add_surrogate_to_request(req,"custom.facebook-page",allowed_hosts=HOSTS)
    else:
        from kit.settings import secret
        req.add_header("Authorization",f"Bearer {secret('FACEBOOK_PAGE_TOKEN')}")
    try:
        with OPENER.open(req,timeout=600) as resp: return read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Graph API error {e.code}: {e.read().decode(errors='replace')}")
def graph(path,data=None,method=None):
    if data is None: return call(urllib.request.Request(f"{GRAPH}/{path}",method=method))
    body=urllib.parse.urlencode(data).encode()
    return call(urllib.request.Request(f"{GRAPH}/{path}",data=body,headers={"Content-Type":"application/x-www-form-urlencoded","Content-Length":str(len(body))},method="POST"))
def transfer(session_id,chunk,start_offset):
    b=uuid.uuid4().hex
    head=(f"--{b}\r\nContent-Disposition: form-data; name=\"upload_phase\"\r\n\r\ntransfer\r\n"
          f"--{b}\r\nContent-Disposition: form-data; name=\"upload_session_id\"\r\n\r\n{session_id}\r\n"
          f"--{b}\r\nContent-Disposition: form-data; name=\"start_offset\"\r\n\r\n{start_offset}\r\n"
          f"--{b}\r\nContent-Disposition: form-data; name=\"video_file_chunk\"; filename=\"chunk.mp4\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
    body=head+chunk+f"\r\n--{b}--\r\n".encode()
    return call(urllib.request.Request(f"{GRAPH}/{PAGE_ID}/videos",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}","Content-Length":str(len(body))},method="POST"))
def wait_ready(video_id,timeout=1800):
    deadline=time.time()+timeout
    while True:
        info=graph(f"{video_id}?fields=status,permalink_url,published,length,title")
        st=(info.get("status") or {}).get("video_status")
        if st=="ready": return info
        if st in ("error","upload_failed","expired"): raise SystemExit(f"Facebook processing failed: {json.dumps(info)}")
        if time.time()>deadline: raise SystemExit(f"timed out waiting for processing; last: {json.dumps(info)}")
        time.sleep(15)
def post_video(video,description,draft=False):
    size=os.path.getsize(video)
    start=graph(f"{PAGE_ID}/videos",{"upload_phase":"start","file_size":str(size)})
    sid=start["upload_session_id"]; vid=start.get("video_id")
    offset=int(start.get("start_offset",0)); end=int(start.get("end_offset",size))
    with open(video,"rb") as fh:
        while offset<size:
            fh.seek(offset); chunk=fh.read(min(end-offset,8*1024*1024) or 8*1024*1024)
            if not chunk: break
            r=transfer(sid,chunk,offset); offset=int(r.get("start_offset",offset+len(chunk))); end=int(r.get("end_offset",size))
    data={"upload_phase":"finish","upload_session_id":sid,"description":description}
    if draft: data.update(published="false",unpublished_content_type="DRAFT")
    fin=graph(f"{PAGE_ID}/videos",data)
    if not fin.get("success",True): raise SystemExit(f"finish failed: {fin}")
    vid=vid or fin.get("id") or fin.get("video_id")
    info=wait_ready(vid); perm=info.get("permalink_url") or ""
    link=perm if perm.startswith("http") else f"https://www.facebook.com{perm}"
    return vid,link,info
def run(job):
    global PAGE_ID; PAGE_ID=job.settings["page_id"]
    if not PAGE_ID: raise SystemExit("set page_id in config/custom-post-facebook-page.toml")
    places=(job.record.get("places") or {})
    if (places.get("facebook") or {}).get("url"):
        raise SystemExit(f"refusing: already posted to Facebook: {places['facebook']['url']}")
    # Look at the Page itself for this sermon before uploading.
    title=job.needs.get("title") or job.record.get("title") or ""
    try:
        recent=graph(f"{PAGE_ID}/videos?fields=title,description,permalink_url&limit=25")
        for v in recent.get("data",[]):
            if title and title.lower() in ((v.get("title") or "")+" "+(v.get("description") or "")).lower():
                raise SystemExit(f"refusing: a recent Page video already mentions this sermon: {v.get('permalink_url')}")
    except SystemExit: raise
    except Exception as e: job.log(f"could not list recent Page videos ({e}); relying on the record")
    wording=(job.needs.get("wording") or {}).get("facebook") or {}
    words=wording.get("words") or ""
    if not words: raise SystemExit("no facebook wording; run write-posts first")
    video=(job.needs.get("video") or {}).get("file")
    if not video: raise SystemExit("no video file; run make-video first")
    vid,link,info=post_video(video,words)
    job.log(f"posted to Facebook: {link}")
    return {"places":{"facebook":{"id":str(vid),"url":link,"at":datetime.now(timezone.utc).isoformat()}}}
if __name__=="__main__":
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument("--check",action="store_true"); ap.add_argument("--page-id",default="2171889716463928"); ap.add_argument("--delete"); a=ap.parse_args(); PAGE_ID=a.page_id
    if a.check: print(json.dumps(graph(f"{PAGE_ID}?fields=id,name,username")))
    elif a.delete: print(json.dumps(graph(a.delete,method="DELETE")))
