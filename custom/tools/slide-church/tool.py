"""Make the church slide: bands layout, options rendered, first choice returned."""
from __future__ import annotations
import os
from pathlib import Path
from types import SimpleNamespace
from PIL import Image, ImageDraw, ImageFont

W,H=1920,1080
RES=None
def _fontfile(*names):
    for d in [RES, Path("/usr/share/fonts/truetype/liberation")]:
        if d:
            for n in names:
                p=Path(d)/n
                if p.exists(): return str(p)
    raise SystemExit(f"font not found: {names}; run rebuild_assets.py in this tool folder")
def TITLE_FONT(): return _fontfile("selawksl.ttf","LiberationSans-Regular.ttf")
def PASTOR_FONT(): return _fontfile("LiberationSans-Regular.ttf")
def font(path,size): return ImageFont.truetype(path,int(round(size)))
def fit_lines(draw,text,path,max_size,min_size,max_w,max_lines=2):
    size=max_size
    while size>=min_size:
        f=font(path,size)
        if draw.textlength(text,font=f)<=max_w: return f,[text]
        size-=2
    size=int(max_size*0.8)
    while size>=24:
        f=font(path,size); words,lines,cur=text.split(),[],""
        for wd in words:
            t=(cur+" "+wd).strip()
            if draw.textlength(t,font=f)<=max_w*1.12 or not cur: cur=t
            else: lines.append(cur); cur=wd
        lines.append(cur)
        if len(lines)<=max_lines and all(draw.textlength(l,font=f)<=max_w*1.12 for l in lines): return f,lines
        size-=2
    return font(path,24),[text]
def overlay(img,box,factor):
    region=img.crop(box); img.paste(Image.eval(region,lambda v:int(v*factor)),(box[0],box[1]))
def paste_logo(img,cx,icon_top,icon_h,word_cy,word_w):
    icon=Image.open(Path(RES)/"logo_icon.png").convert("RGBA")
    iw=int(icon.width*icon_h/icon.height); icon=icon.resize((iw,icon_h),Image.LANCZOS)
    img.paste(icon,(cx-iw//2,icon_top),icon)
    word=Image.open(Path(RES)/"logo_wordmark.png").convert("RGBA")
    wh=int(word.height*word_w/word.width); word=word.resize((word_w,wh),Image.LANCZOS)
    img.paste(word,(cx-word_w//2,word_cy-wh//2),word)
def draw_text_mid(draw,xy,text,f,anchor_x="l",fill=(255,255,255)):
    x,y=xy; cap=f.getbbox("H"); mid=(cap[1]+cap[3])/2
    draw.text((x,y-mid),text,font=f,fill=fill,anchor=anchor_x+"a")
def layout_bands(img,a):
    overlay(img,(0,280,W,660),0.53); overlay(img,(0,660,W,860),0.29)
    d=ImageDraw.Draw(img); left,max_w=97,880
    tf,lines=fit_lines(d,a.title,TITLE_FONT(),126,84,max_w); lh=tf.size*1.1; mid_y=472
    y=mid_y-(len(lines)-1)*lh/2
    for ln in lines: draw_text_mid(d,(left,y),ln,tf); y+=lh
    vf,vl=fit_lines(d,a.verse,TITLE_FONT(),74,30,1000,max_lines=1)
    draw_text_mid(d,(left,769),vl[0],vf)
    pf=font(PASTOR_FONT(),39); draw_text_mid(d,(1832,766),a.pastor,pf,anchor_x="r")
    paste_logo(img,1491,326,218,598,686)
def layout_stacked(img,a):
    overlay(img,(0,313,W,756),0.43); d=ImageDraw.Draw(img); left,max_w=52,1000
    tf,lines=fit_lines(d,a.title,TITLE_FONT(),81,56,max_w); lh=tf.size*1.1; y=435-(len(lines)-1)*lh/2
    for ln in lines: draw_text_mid(d,(left,y),ln,tf); y+=lh
    vf,vl=fit_lines(d,a.verse,TITLE_FONT(),62,30,1000,max_lines=1)
    draw_text_mid(d,(left,y+8 if len(lines)>1 else 519),vl[0],vf)
    pf=font(PASTOR_FONT(),37); draw_text_mid(d,(left,703),a.pastor,pf)
    paste_logo(img,1462,362,266,694,819)
BACKGROUNDS={"green":"bg_green_hope_of_nations.jpg","autumn":"bg_autumn_give_thanks.jpg","teal":"bg_teal_disagree.jpg","navy":"bg_navy_gold.jpg"}
def render(a,bg,out):
    path=Path(RES)/BACKGROUNDS[bg] if bg in BACKGROUNDS else Path(bg)
    if not path.exists(): raise SystemExit(f"slide background missing: {path}; run rebuild_assets.py in this tool folder")
    img=Image.open(path).convert("RGB"); s=max(W/img.width,H/img.height)
    img=img.resize((round(img.width*s),round(img.height*s)),Image.LANCZOS)
    l,t=(img.width-W)//2,(img.height-H)//2; img=img.crop((l,t,l+W,t+H))
    {"bands":layout_bands,"stacked":layout_stacked}[a.layout](img,a); img.save(out)
def run(job):
    global RES; RES=Path(job.resources)
    a=SimpleNamespace(title=job.needs.get("title") or "",verse=job.needs.get("passage") or "",pastor=job.needs.get("speaker") or "",layout=job.settings["layout"])
    options=job.settings["options"] or ["navy"]
    outdir=Path(job.folder); outdir.mkdir(parents=True,exist_ok=True); made=[]
    for i,bg in enumerate(options,1):
        out=outdir/f"slide-option-{i}-{bg}.png"; render(a,bg,out); made.append(out); job.log(f"slide option {i}: {out}")
    job.log("first choice is the sermon picture; attach the others to the approval email")
    return {"picture":{"file":str(made[0])}}
