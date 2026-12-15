#!/usr/bin/env python3
"""Rebuild the sermon-slide assets and fonts from branding/ and system fonts.

The slide scripts need logo images, backgrounds and a font that are binary
files and do not live in the repository. Run this once on a new machine:

  python3 custom/tools/slide-church/rebuild_assets.py

It writes resources/custom-slide-church/logo_icon.png (drawn from branding/mark.svg),
resources/custom-slide-church/logo_wordmark.png (the church name from church.toml),
resources/custom-slide-church/bg_*.jpg (the four gradient backgrounds in use), and
resources/custom-slide-church/selawksl.ttf (Liberation Sans standing in for Selawik Semilight,
which is not freely redistributable; Liberation Sans is metric-compatible
enough at slide sizes and is what the current slides were rendered with).
Needs Pillow and a Liberation Sans install (fonts-liberation on Debian).
"""
import os
import re
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(REPO, "resources", "custom-slide-church")
FONTS = ASSETS
FONT_SEARCH = [
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/liberation2",
    "/usr/share/fonts/TTF",
    "/usr/local/share/fonts",
]


def find_font(name):
    for d in FONT_SEARCH:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    sys.exit(
        f"{name} not found; install Liberation Sans "
        "(fonts-liberation) and run again"
    )


def church_name():
    with open(os.path.join(REPO, "church.toml")) as fh:
        m = re.search(r'^name\s*=\s*"([^"]+)"', fh.read(), re.M)
    return m.group(1) if m else "Providence Fellowship"


def logo_icon():
    """Draw branding/mark.svg (100x100, white stroke) at 800x800.

    The mark is a near-circle arc plus straight strokes; the coordinates
    below are read from the SVG path so a changed mark is followed.
    """
    with open(os.path.join(REPO, "branding", "mark.svg")) as fh:
        svg = fh.read()
    paths = re.findall(r'd="([^"]+)"', svg)
    scale = 8
    img = Image.new("RGBA", (100 * scale, 100 * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    width = int(5.5 * scale)
    for d in paths:
        tokens = re.findall(r"[MAHV]|-?\d+(?:\.\d+)?", d)
        i, x, y = 0, 0.0, 0.0
        while i < len(tokens):
            cmd = tokens[i]
            i += 1
            if cmd == "M":
                x, y = float(tokens[i]), float(tokens[i + 1])
                i += 2
            elif cmd == "H":
                nx = float(tokens[i])
                i += 1
                draw.line(
                    [x * scale, y * scale, nx * scale, y * scale],
                    fill=(255, 255, 255, 255),
                    width=width,
                )
                x = nx
            elif cmd == "V":
                ny = float(tokens[i])
                i += 1
                draw.line(
                    [x * scale, y * scale, x * scale, ny * scale],
                    fill=(255, 255, 255, 255),
                    width=width,
                )
                y = ny
            elif cmd == "A":
                rx, ry = float(tokens[i]), float(tokens[i + 1])
                large, sweep = int(tokens[i + 3]), int(tokens[i + 4])
                nx, ny = float(tokens[i + 5]), float(tokens[i + 6])
                i += 7
                # The mark's arc is a near-full circle centred at 50,50.
                box = [
                    (50 - rx) * scale,
                    (50 - ry) * scale,
                    (50 + rx) * scale,
                    (50 + ry) * scale,
                ]
                import math

                start = math.degrees(math.atan2(y - 50, x - 50))
                end = math.degrees(math.atan2(ny - 50, nx - 50))
                if sweep and end < start:
                    end += 360
                if not sweep and end > start:
                    end -= 360
                draw.arc(box, start, end, fill=(255, 255, 255, 255), width=width)
                x, y = nx, ny
    img.save(os.path.join(ASSETS, "logo_icon.png"))


def logo_wordmark():
    """Church name, first word bold, rest regular, letterspaced, white."""
    name = church_name().upper()
    first, _, rest = name.partition(" ")
    bold = ImageFont.truetype(find_font("LiberationSans-Bold.ttf"), 64)
    regular = ImageFont.truetype(find_font("LiberationSans-Regular.ttf"), 64)
    tracking = 14
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def width(text, font):
        return sum(probe.textlength(c, font=font) + tracking for c in text)

    total = width(first + " ", bold) + width(rest, regular) - tracking
    img = Image.new("RGBA", (int(total) + 8, 78), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    x = 4
    for text, font in ((first + " ", bold), (rest, regular)):
        for c in text:
            draw.text((x, 4), c, font=font, fill=(255, 255, 255, 255))
            x += probe.textlength(c, font=font) + tracking
    img.save(os.path.join(ASSETS, "logo_wordmark.png"))


BACKGROUNDS = {
    # name: (top-left colour, bottom-right colour), sampled from the
    # backgrounds the recent sermon videos use.
    "bg_navy_gold.jpg": ((17, 28, 58), (57, 43, 17)),
    "bg_green_hope_of_nations.jpg": ((17, 51, 37), (7, 26, 20)),
    "bg_autumn_give_thanks.jpg": ((74, 40, 15), (36, 18, 8)),
    "bg_teal_disagree.jpg": ((9, 58, 65), (5, 28, 36)),
}


def backgrounds():
    w, h = 1920, 1080
    for name, (a, b) in BACKGROUNDS.items():
        img = Image.new("RGB", (w, h))
        px = img.load()
        for yy in range(h):
            for xx in range(0, w, 4):
                t = (xx / w + yy / h) / 2
                colour = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
                for dx in range(4):
                    if xx + dx < w:
                        px[xx + dx, yy] = colour
        img.save(os.path.join(ASSETS, name), quality=90)


def fonts():
    shutil.copyfile(
        find_font("LiberationSans-Regular.ttf"),
        os.path.join(FONTS, "selawksl.ttf"),
    )
    shutil.copyfile(
        find_font("LiberationSans-Regular.ttf"),
        os.path.join(FONTS, "LiberationSans-Regular.ttf"),
    )


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(FONTS, exist_ok=True)
    logo_icon()
    logo_wordmark()
    backgrounds()
    fonts()
    print("rebuilt:", ", ".join(sorted(os.listdir(ASSETS))))
    print("fonts:", ", ".join(sorted(os.listdir(FONTS))))
