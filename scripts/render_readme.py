#!/usr/bin/env python3
"""Compose profile cards and README from sample-apps.json."""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "sample-apps.json"
CARDS_DIR = ROOT / "assets" / "cards"

CARD_W, CARD_H = 800, 680
SHOT_H = 390
RADIUS = 18
PAD = 22

PALETTES = {
    "light": {
        "page": (246, 248, 250, 255),
        "card": (255, 255, 255, 255),
        "border": (208, 215, 222, 255),
        "ink": (31, 35, 40, 255),
        "muted": (101, 109, 118, 255),
        "chip": (246, 248, 250, 255),
        "chip_ink": (31, 35, 40, 255),
        "badge": (9, 105, 218, 255),
        "badge_ink": (255, 255, 255, 255),
    },
    "dark": {
        "page": (13, 17, 23, 255),
        "card": (22, 27, 34, 255),
        "border": (48, 54, 61, 255),
        "ink": (230, 237, 243, 255),
        "muted": (139, 148, 158, 255),
        "chip": (13, 17, 23, 255),
        "chip_ink": (230, 237, 243, 255),
        "badge": (56, 139, 253, 255),
        "badge_ink": (13, 17, 23, 255),
    },
}

DOMAIN_COLOR = {
    "SRE": (124, 108, 237, 255),
    "Governance": (201, 148, 32, 255),
    "Retail": (219, 97, 116, 255),
    "Logistics": (31, 167, 157, 255),
}


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text())


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    bold = weight == "bold"
    names = [
        ROOT / "assets" / "fonts" / ("Inter-SemiBold.ttf" if bold else "Inter-Regular.ttf"),
        Path(
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
            if bold
            else "/System/Library/Fonts/Supplemental/Arial.ttf"
        ),
        Path(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        ),
    ]
    for path in names:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def cover(path: Path, w: int, h: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    scale = max(w / im.width, h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - w) // 2)
    top = max(0, (nh - h) // 2)
    return im.crop((left, top, left + w, top + h))


def card_canvas(palette: dict) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (CARD_W, CARD_H), palette["page"])
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (1, 1, CARD_W - 2, CARD_H - 2),
        radius=RADIUS,
        fill=palette["card"],
        outline=palette["border"],
        width=2,
    )
    return img, draw


def draw_chips(draw: ImageDraw.ImageDraw, chips: list[str], x: int, y: int, palette: dict) -> None:
    fnt = font("regular", 16)
    for chip in chips[:4]:
        tw = int(draw.textlength(chip, font=fnt))
        pw, ph = tw + 20, 30
        draw.rounded_rectangle((x, y, x + pw, y + ph), radius=8, fill=palette["chip"])
        draw.text((x + 10, y + 6), chip, font=fnt, fill=palette["chip_ink"])
        x += pw + 8


def render_app_card(app: dict, mode: str) -> Image.Image:
    pal = PALETTES[mode]
    img, draw = card_canvas(pal)
    shot_w = CARD_W - PAD * 2
    shot = cover(ROOT / app["visual"], shot_w, SHOT_H)
    shot_x, shot_y = PAD, PAD
    mask = Image.new("L", (shot_w, SHOT_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot_w - 1, SHOT_H - 1), radius=10, fill=255)
    img.paste(shot, (shot_x, shot_y), mask)

    if app.get("video"):
        bf, label = font("bold", 13), "VIDEO"
        tw = int(draw.textlength(label, font=bf))
        bx = shot_x + shot_w - tw - 28
        by = shot_y + 12
        draw.rounded_rectangle((bx, by, bx + tw + 18, by + 26), radius=6, fill=pal["badge"])
        draw.text((bx + 9, by + 5), label, font=bf, fill=pal["badge_ink"])

    y = shot_y + SHOT_H + 18
    dot = DOMAIN_COLOR.get(app["domain"], pal["badge"])
    draw.ellipse((PAD, y + 4, PAD + 10, y + 14), fill=dot)
    draw.text((PAD + 18, y), app["domain"].upper(), font=font("bold", 13), fill=pal["muted"])
    y += 28
    draw.text((PAD, y), app["name"], font=font("bold", 30), fill=pal["ink"])
    y += 42
    desc_font = font("regular", 17)
    for line in wrap(draw, app["blurb"], desc_font, CARD_W - PAD * 2)[:2]:
        draw.text((PAD, y), line, font=desc_font, fill=pal["muted"])
        y += 24
    y += 10
    draw_chips(draw, app["stack"], PAD, y, pal)
    return img.convert("RGB")


def render_board(title: str, columns: list[dict], mode: str, *, kind: str) -> Image.Image:
    pal = PALETTES[mode]
    width, height = 1600, 300 if kind == "stack" else 248
    img = Image.new("RGBA", (width, height), pal["page"])
    draw = ImageDraw.Draw(img)
    draw.text((8, 8), title, font=font("bold", 22), fill=pal["ink"])
    n = len(columns)
    gap = 16
    top = 52
    col_w = (width - gap * (n - 1)) // n
    col_h = height - top - 8
    for i, col in enumerate(columns):
        x = i * (col_w + gap)
        accent = list(DOMAIN_COLOR.values())[i % len(DOMAIN_COLOR)]
        draw.rounded_rectangle(
            (x, top, x + col_w, top + col_h),
            radius=16,
            fill=pal["card"],
            outline=pal["border"],
            width=2,
        )
        draw.rectangle((x + 2, top + 2, x + 8, top + col_h - 2), fill=accent)
        draw.text((x + 24, top + 20), col["title"].upper(), font=font("bold", 13), fill=pal["muted"])
        if kind == "stack":
            yy = top + 54
            for item in col["items"][:4]:
                draw.ellipse((x + 26, yy + 8, x + 34, yy + 16), fill=accent)
                draw.text((x + 44, yy), item, font=font("bold", 20), fill=pal["ink"])
                yy += 38
        else:
            body_font = font("regular", 16)
            yy = top + 52
            for line in wrap(draw, col["body"], body_font, col_w - 52)[:4]:
                draw.text((x + 24, yy), line, font=body_font, fill=pal["muted"])
                yy += 22
    return img.convert("RGB")


def save(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def pair(light: str, dark: str, alt: str) -> str:
    return (
        f'<img src="{light}#gh-light-mode-only" alt="{escape(alt)}" />'
        f'<img src="{dark}#gh-dark-mode-only" alt="{escape(alt)}" />'
    )


def cell_html(app: dict) -> str:
    media = app.get("video") or app.get("live") or f"https://github.com/{app['repo']}"
    links = [f'<a href="https://github.com/{app["repo"]}">Code</a>']
    if app.get("video"):
        links.insert(0, f'<a href="{escape(app["video"])}">Video</a>')
    if app.get("live"):
        links.insert(1 if app.get("video") else 0, f'<a href="{escape(app["live"])}">Live</a>')
    lid, did = f"assets/cards/{app['id']}-light.png", f"assets/cards/{app['id']}-dark.png"
    return f"""<td width="50%" valign="top">
<a href="{escape(media)}">{pair(lid, did, app["name"])}</a>
<p>{' · '.join(links)}</p>
</td>"""


def render_readme(data: dict) -> str:
    apps = data["apps"]
    profile = data["profile"]
    table = (
        "<table>\n<tr>\n"
        + cell_html(apps[0])
        + "\n"
        + cell_html(apps[1])
        + "\n</tr>\n<tr>\n"
        + cell_html(apps[2])
        + "\n"
        + cell_html(apps[3])
        + "\n</tr>\n</table>"
    )
    return f"""<!-- Generated by scripts/render_readme.py. Edit sample-apps.json. -->
# {escape(profile["name"])}

{escape(profile["one_liner"])}

*{escape(profile["tagline"])}*

## Work

{table}

## How I build

<div align="center">
{pair("assets/cards/approach-light.png", "assets/cards/approach-dark.png", "How I build")}
</div>

## Stack

<div align="center">
{pair("assets/cards/stack-light.png", "assets/cards/stack-dark.png", "Stack")}
</div>
"""


def main() -> None:
    data = load_data()
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    for app in data["apps"]:
        for mode in ("light", "dark"):
            save(render_app_card(app, mode), CARDS_DIR / f"{app['id']}-{mode}.png")
    for mode in ("light", "dark"):
        save(
            render_board("How I build", data["approach"], mode, kind="approach"),
            CARDS_DIR / f"approach-{mode}.png",
        )
        save(
            render_board("Stack", data["taxonomy"], mode, kind="stack"),
            CARDS_DIR / f"stack-{mode}.png",
        )
    (ROOT / "README.md").write_text(render_readme(data))
    print("Rendered profile cards")


if __name__ == "__main__":
    main()
