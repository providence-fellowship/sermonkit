"""Draw a sermon's slide from its details."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFont, ImageStat

# Contrast between words and what is behind them, as the web's accessibility guidance
# measures it: 4.5 for the small words, 3 for the large title and the passage.
READABLE = 4.5
READABLE_LARGE = 3.0


def _font(job, name: str, size: int):
    if name:
        path = job.resources / name
        if not path.exists():
            raise SystemExit(f"config/slide-plain.toml names the font {name!r}, which is not in {job.resources}.")
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


def wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and draw.textlength(trial, font=font) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + [current] if current else lines


def fitted(draw, job, text: str, name: str, width: int, sizes: range, most_lines: int):
    """The largest size at which the text fits the width in at most `most_lines` lines."""
    for size in sizes:
        font = _font(job, name, size)
        lines = wrap(draw, text, font, width)
        if len(lines) <= most_lines and all(draw.textlength(line, font=font) <= width for line in lines):
            return font, lines
    return font, lines[:most_lines]


def long_date(iso: str) -> str:
    day = date.fromisoformat(iso)
    return f"{day:%B} {day.day}, {day.year}"


def luminance(colour) -> float:
    """How light a colour is, from 0 (black) to 1 (white), as WCAG reckons it."""
    rgb = ImageColor.getrgb(colour)[:3] if isinstance(colour, str) else colour[:3]

    def channel(value: float) -> float:
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(v) for v in rgb)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one, other) -> float:
    """The contrast ratio of two colours, from 1 (the same) to 21 (black on white)."""
    light, dark = sorted((luminance(one), luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def readable(behind, wanted: list[str], least: float) -> str:
    """The first colour in `wanted` that can be read on `behind`, or else black or white,
    whichever stands out more."""
    for colour in wanted:
        if colour and contrast(colour, behind) >= least:
            return colour
    return "#000000" if contrast("#000000", behind) >= contrast("#ffffff", behind) else "#ffffff"


def colours(settings: dict, colors: dict, behind) -> dict:
    """The colours of the words, chosen so they can always be read on the background.
    `behind` is the background colour, or a picture's average colour. A colour the church
    set is kept when it can be read; the church's own band colours come next; black or
    white last."""
    dark = colors.get("dark") or {}
    text = readable(behind, [settings["text"], colors.get("band-text"), dark.get("band-text")], READABLE)
    accents = [settings["accent"], colors.get("accent"), dark.get("accent")]
    passage = readable(behind, [*accents, text], READABLE_LARGE)
    rule = readable(behind, [*accents, "#56b4f2"], READABLE_LARGE)
    return {"text": text, "passage": passage, "rule": rule}


def draw_slide(job) -> Image.Image:
    settings, needs = job.settings, job.needs
    colors = job.church.get("branding", {}).get("colors", {})
    width, height = int(settings["width"]), int(settings["height"])
    unit = height / 1080
    slide = Image.new("RGB", (width, height), settings["background"] or colors.get("band") or "#0a0a0b")
    if settings["background_picture"]:
        path = job.resources / settings["background_picture"]
        if not path.exists():
            raise SystemExit(f"config/slide-plain.toml names the picture {settings['background_picture']!r}, which is not in {job.resources}.")
        with Image.open(path) as behind:
            behind = behind.convert("RGB")
            scale = max(width / behind.width, height / behind.height)
            behind = behind.resize((round(behind.width * scale) + 1, round(behind.height * scale) + 1))
            left, top = (behind.width - width) // 2, (behind.height - height) // 2
            behind = behind.crop((left, top, left + width, top + height))
            slide = ImageEnhance.Brightness(behind).enhance(1 - float(settings["darken"]))
    behind = tuple(round(v) for v in ImageStat.Stat(slide).mean[:3])
    chosen = colours(settings, colors, behind)
    draw = ImageDraw.Draw(slide)
    margin = round(140 * unit)
    room = width - 2 * margin
    text = chosen["text"]

    title_font, title_lines = fitted(draw, job, needs["title"], settings["font_bold"] or settings["font"], room,
                                     range(round(132 * unit), round(56 * unit), -4), 4)
    under = []
    for part in settings["show"]:
        value = needs.get(part)
        if value:
            under.append((part, long_date(value) if part == "date" else str(value)))
    small = _font(job, settings["font"], round(46 * unit))
    passage_font = _font(job, settings["font"], round(58 * unit))

    line_height = lambda font: round(font.size * 1.18)
    block = len(title_lines) * line_height(title_font) + round(70 * unit)
    block += sum(line_height(passage_font if part == "passage" else small) for part, _ in under)
    y = (height - block) // 2
    for line in title_lines:
        draw.text((margin, y), line, font=title_font, fill=text)
        y += line_height(title_font)
    y += round(22 * unit)
    draw.rectangle((margin, y, margin + round(160 * unit), y + round(8 * unit)), fill=chosen["rule"])
    y += round(48 * unit)
    for part, value in under:
        font = passage_font if part == "passage" else small
        draw.text((margin, y), value, font=font, fill=chosen["passage"] if part == "passage" else text)
        y += line_height(font)

    if settings["logo"]:
        path = job.resources / settings["logo"]
        if not path.exists():
            raise SystemExit(f"config/slide-plain.toml names the logo {settings['logo']!r}, which is not in {job.resources}.")
        with Image.open(path) as logo:
            logo = logo.convert("RGBA")
            tall = round(90 * unit)
            logo = logo.resize((max(round(logo.width * tall / logo.height), 1), tall))
            slide.paste(logo, (width - margin - logo.width, height - round(80 * unit) - tall), logo)
    return slide


def run(job) -> dict:
    target = job.folder / "slide.png"
    draw_slide(job).save(target)
    return {"picture": {"file": str(target)}}
