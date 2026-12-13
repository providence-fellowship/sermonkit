#!/usr/bin/env python3
"""Generate the Providence Fellowship sermon slide (1920x1080 PNG).

  make_slide.py --pastor "Chad Cronin" --title "Jesus, Hope of Nations" \
                --verse "Matthew 12:15-21" --out slide.png [--layout bands|stacked] [--bg NAME_OR_PATH]
"""
import argparse, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
W, H = 1920, 1080

FONT_DIRS = [os.path.join(HERE, "fonts"), "/usr/share/fonts/truetype/sand-box/custom/Selawik",
             "/usr/share/fonts/truetype/liberation"]
def find_font(*names):
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    sys.exit("font not found: %s" % (names,))
# Selawik = open-source, metric-compatible stand-in for Segoe UI (the original slide is Segoe UI Light/Semilight)
TITLE_FONT = lambda: find_font("selawksl.ttf", "selawkl.ttf", "selawk.ttf")
VERSE_FONT = lambda: find_font("selawksl.ttf", "selawkl.ttf", "selawk.ttf")
PASTOR_FONT = lambda: find_font("LiberationSans-Regular.ttf")  # Arial stand-in

BACKGROUNDS = {  # default = background of the most recent sermon video
    "green": "bg_green_hope_of_nations.jpg",   # Nov 29 2026 (latest)
    "autumn": "bg_autumn_give_thanks.jpg",     # Nov 22 2026
    "teal": "bg_teal_disagree.jpg",            # Nov 15 2026
}
DEFAULT_BG = {"bands": "green", "stacked": "teal"}

def font(path, size):
    return ImageFont.truetype(path, int(round(size)))

def fit_lines(draw, text, path, max_size, min_size, max_w, max_lines=2):
    """Largest size <= max_size whose single line fits max_w; otherwise wrap to <= max_lines lines."""
    size = max_size
    while size >= min_size:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_w:
            return f, [text]
        size -= 2
    # wrap, then shrink until the wrapped lines fit
    size = int(max_size * 0.8)
    while size >= 24:
        f = font(path, size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=f) <= max_w * 1.12 or not cur:
                cur = t
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= max_lines and all(draw.textlength(l, font=f) <= max_w * 1.12 for l in lines):
            return f, lines
        size -= 2
    return font(path, 24), [text]

def overlay(img, box, factor):
    """Darken a box like the translucent black bands in the original (factor = brightness kept)."""
    x0, y0, x1, y1 = box
    region = img.crop(box)
    dark = Image.eval(region, lambda v: int(v * factor))
    img.paste(dark, (x0, y0))

def paste_logo(img, cx, icon_top, icon_h, word_cy, word_w):
    icon = Image.open(os.path.join(ASSETS, "logo_icon.png")).convert("RGBA")
    iw = int(icon.width * icon_h / icon.height)
    icon = icon.resize((iw, icon_h), Image.LANCZOS)
    img.paste(icon, (cx - iw // 2, icon_top), icon)
    word = Image.open(os.path.join(ASSETS, "logo_wordmark.png")).convert("RGBA")
    wh = int(word.height * word_w / word.width)
    word = word.resize((word_w, wh), Image.LANCZOS)
    img.paste(word, (cx - word_w // 2, word_cy - wh // 2), word)

def draw_text_mid(draw, xy, text, f, anchor_x="l", cap_mid=None, fill=(255, 255, 255)):
    """Draw text so the vertical middle of the capital letters sits at y."""
    x, y = xy
    cap = f.getbbox("H")  # (l, t, r, b) relative to ascender origin
    mid = (cap[1] + cap[3]) / 2
    draw.text((x, y - mid), text, font=f, fill=fill, anchor=anchor_x + "a")

def layout_bands(img, a):
    d = ImageDraw.Draw(img)
    overlay(img, (0, 280, W, 660), 0.53)
    overlay(img, (0, 660, W, 860), 0.29)
    d = ImageDraw.Draw(img)
    left, max_w = 97, 880
    # title (band 1)
    tf, lines = fit_lines(d, a.title, TITLE_FONT(), 126, 84, max_w)
    lh = tf.size * 1.1
    mid_y = 472
    y = mid_y - (len(lines) - 1) * lh / 2
    for ln in lines:
        draw_text_mid(d, (left, y), ln, tf)
        y += lh
    # verse (band 2, left) and pastor (band 2, right)
    vf, vl = fit_lines(d, a.verse, VERSE_FONT(), 74, 30, 1000, max_lines=1)
    draw_text_mid(d, (left, 769), vl[0], vf)
    pf = font(PASTOR_FONT(), 39)
    draw_text_mid(d, (1832, 766), a.pastor, pf, anchor_x="r")
    paste_logo(img, 1491, 326, 218, 598, 686)

def layout_stacked(img, a):
    overlay(img, (0, 313, W, 756), 0.43)
    d = ImageDraw.Draw(img)
    left, max_w = 52, 1000
    tf, lines = fit_lines(d, a.title, TITLE_FONT(), 81, 56, max_w)
    lh = tf.size * 1.1
    y = 435 - (len(lines) - 1) * lh / 2
    for ln in lines:
        draw_text_mid(d, (left, y), ln, tf); y += lh
    vf, vl = fit_lines(d, a.verse, VERSE_FONT(), 62, 30, 1000, max_lines=1)
    draw_text_mid(d, (left, y + 8 if len(lines) > 1 else 519), vl[0], vf)
    pf = font(PASTOR_FONT(), 37)
    draw_text_mid(d, (left, 703), a.pastor, pf)
    paste_logo(img, 1462, 362, 266, 694, 819)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pastor", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--verse", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--layout", choices=["bands", "stacked"], default="bands")
    p.add_argument("--bg", help="green|autumn|teal or path to any image (cover-cropped to 1920x1080). "
                                "Image should be a CLEAN background: this script adds bands, text and logo.")
    a = p.parse_args()
    bg = a.bg or DEFAULT_BG[a.layout]
    path = os.path.join(ASSETS, BACKGROUNDS[bg]) if bg in BACKGROUNDS else bg
    img = Image.open(path).convert("RGB")
    # cover-crop to 16:9
    s = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (img.width - W) // 2, (img.height - H) // 2
    img = img.crop((l, t, l + W, t + H))
    {"bands": layout_bands, "stacked": layout_stacked}[a.layout](img, a)
    img.save(a.out)
    print("wrote", a.out)

if __name__ == "__main__":
    main()
