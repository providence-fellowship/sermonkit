"""Send what changed in the church folder to its GitHub repository, without git push.

Why: git push and SSH do not work from Muse's machine, and its GitHub
connection asks a person to approve every save. This sends changed files
(text and pictures) through GitHub's Git Data API with a fine-grained token
limited to this repository: on Muse the token is in its secure store
(custom.github-sermonkit) and swapped in as a bearer header, never read here;
another agent sets SERMONS_TOKEN in its environment. See agent/setup.md.
Every push rebuilds the live website: run `uv run kit check` before sending.
"""
from __future__ import annotations
import base64, json, subprocess, sys, urllib.error, urllib.request
from pathlib import Path
try:
    from kit import ROOT
except Exception:
    ROOT=Path(__file__).resolve().parents[3]
OWNER="providence-fellowship"; REPO="sermonkit"; BRANCH="main"
BASE=f"https://api.github.com/repos/{OWNER}/{REPO}"
try:
    sys.path.insert(0,"/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import add_surrogate_to_request, read_json_response
except Exception:
    add_surrogate_to_request=None
    def read_json_response(resp): return json.loads(resp.read().decode() or "{}")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused, verify the endpoint")
def call(method,path,payload=None):
    data=json.dumps(payload).encode() if payload is not None else None
    req=urllib.request.Request(BASE+path,data=data,method=method)
    req.add_header("Accept","application/vnd.github+json"); req.add_header("X-GitHub-Api-Version","2022-11-28")
    if data: req.add_header("Content-Type","application/json")
    if add_surrogate_to_request:
        add_surrogate_to_request(req,"custom.github-sermonkit",allowed_hosts=["api.github.com"])
    else:
        from kit.settings import secret
        req.add_header("Authorization",f"Bearer {secret('SERMONS_TOKEN')}")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=120) as r: return read_json_response(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"GitHub API error {e.code}: {e.read().decode(errors='replace')[:500]}")
def changed(paths):
    out=subprocess.run(["git","status","--porcelain","--",*paths],cwd=ROOT,capture_output=True,text=True)
    if out.returncode: raise SystemExit(f"git status failed: {out.stderr.strip()}")
    files=[]; deletes=[]
    for line in out.stdout.splitlines():
        status,path=line[:2],line[3:]
        if " -> " in path:  # rename: delete old, add new
            old,new=path.split(" -> ",1); deletes.append(old); files.append(new); continue
        if "D" in status: deletes.append(path)
        else: files.append(path)
    # expand untracked directories
    expanded=[]
    for f in files:
        p=ROOT/f
        if p.is_dir(): expanded += [str(x.relative_to(ROOT)) for x in sorted(p.rglob("*")) if x.is_file()]
        elif p.is_file(): expanded.append(f)
    return expanded,deletes
def send(paths,message,log=print):
    files,deletes=changed(paths)
    if not files and not deletes: log("nothing has changed since the last push"); return None
    ref=call("GET",f"/git/ref/heads/{BRANCH}"); head=ref["object"]["sha"]
    local=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True).stdout.strip()
    if local and local!=head:
        raise SystemExit(f"repository has moved on (remote {head[:7]}, local {local[:7]}); pull and reconcile first")
    tree_sha=call("GET",f"/git/commits/{head}")["tree"]["sha"]
    entries=[]
    for rel in files:
        data=(ROOT/rel).read_bytes()
        blob=call("POST","/git/blobs",{"content":base64.b64encode(data).decode(),"encoding":"base64"})
        entries.append({"path":rel,"mode":"100644","type":"blob","sha":blob["sha"]})
    for rel in deletes: entries.append({"path":rel,"mode":"100644","type":"blob","sha":None})
    tree=call("POST","/git/trees",{"base_tree":tree_sha,"tree":entries})
    commit=call("POST","/git/commits",{"message":message,"tree":tree["sha"],"parents":[head]})
    call("PATCH",f"/git/refs/heads/{BRANCH}",{"sha":commit["sha"]})
    log(f"sent {len(files)} file(s), deleted {len(deletes)}: {commit['sha'][:7]}")
    return commit
def run_all(job):
    from kit.check import PUBLIC_FOLDERS, Report, check_private
    report=Report()
    for name in PUBLIC_FOLDERS: check_private(ROOT/name,report)
    if report.errors:
        raise SystemExit("Nothing was sent, because something private is written where the public can read it:\n  "+"\n  ".join(report.errors))
    sermons=job.batch; one=sermons[0] if len(sermons)==1 else {}
    title=one.get("title") or one.get("id") or f"{len(sermons)} sermons"
    job.mark_done()
    try:
        send(job.settings["paths"],job.settings["message"].format(title=title,id=one.get("id","")),log=job.log)
    except BaseException:
        job.unmark(); raise
    job.log("sent; GitHub rebuilds the website in a few minutes")
    return {}
if __name__=="__main__":
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument("--check",action="store_true"); ap.add_argument("--message"); ap.add_argument("paths",nargs="*"); a=ap.parse_args()
    if a.check:
        ref=call("GET",f"/git/ref/heads/{BRANCH}"); repo=call("GET","")
        print(json.dumps({"repo":repo["full_name"],"private":repo["private"],"branch":BRANCH,"head":ref["object"]["sha"]}))
    elif a.message:
        send(a.paths or ["data","flows","config","resources","agent","branding","custom","church.toml"],a.message)
    else: ap.error("give --check or --message")
