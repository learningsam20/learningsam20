#!/usr/bin/env python3
"""Render a GitHub-native portfolio. All editorial content lives in sample-apps.json."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "sample-apps.json"
CARDS_DIR = ROOT / "assets" / "cards"
MODES = {
    "light": {"bg": "#F6F8FA", "card": "#FFFFFF", "ink": "#172B3A",
              "muted": "#536774", "line": "#D8E2E8", "accent": "#087F78"},
    "dark": {"bg": "#0D1117", "card": "#161D27", "ink": "#ECF3F6",
             "muted": "#A8B9C6", "line": "#303F50", "accent": "#69D9C5"},
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu") / filename,
        Path("/System/Library/Fonts/Supplemental") / ("Arial Bold.ttf" if bold else "Arial.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError("Install DejaVu Sans (fonts-dejavu-core) before rendering.")


def save(image: Image.Image, name: str) -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    image.save(CARDS_DIR / name, optimize=True)


def hero(mode: str, profile: dict) -> Image.Image:
    image = Image.new("RGB", (1600, 460))
    # A deliberately dark masthead works in either GitHub theme.
    for y in range(460):
        t = y / 459
        color = tuple(int(a + (b - a) * t) for a, b in zip((13, 24, 36), (22, 43, 56)))
        ImageDraw.Draw(image).line((0, y, 1600, y), fill=color)
    draw = ImageDraw.Draw(image)
    draw.text((64, 45), profile["areas"].upper().replace(" · ", "   /   "),
              font=font(20, True), fill="#7EE6CC")
    draw.text((57, 107), "Solve the issue -", font=font(82, True), fill="#F2F6F8")
    draw.text((57, 210), "tech or otherwise.", font=font(82, True), fill="#F2F6F8")
    draw.line((64, 341, 164, 341), fill="#7EE6CC", width=5)
    draw.text((64, 377), "Start with the problem. Stay open to the answer.",
              font=font(27), fill="#B4C4CF")
    # Abstract connected capabilities: no fabricated metrics or experience claims.
    for x in range(1180, 1550, 30):
        for y in range(60, 410, 30):
            draw.ellipse((x, y, x + 2, y + 2), fill="#34515E")
    nodes = [(1240, 134), (1460, 220), (1260, 340), (1350, 230)]
    for a, b in [(0, 3), (1, 3), (2, 3), (0, 1), (1, 2)]:
        draw.line((*nodes[a], *nodes[b]), fill="#416F7C", width=2)
    for i, (x, y) in enumerate(nodes):
        draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill="#102C37", outline="#7EE6CC", width=3)
        if i == 3:
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#7EE6CC")
    return image


def approach_panel(steps: list[dict], mode: str) -> Image.Image:
    """Four visual principles, with a full text alternative in the README."""
    pal = MODES[mode]
    image = Image.new("RGB", (1600, 330), pal["card"])
    draw = ImageDraw.Draw(image)
    accents = ["#087F78", "#2868B0", "#7759B0", "#9B6428"] if mode == "light" else [
        "#7EE6CC", "#8BBBF2", "#C0A7F0", "#F0C17B"]
    for i, step in enumerate(steps):
        x, y, w = 4 + i * 402, 5, 385
        accent = accents[i]
        draw.rounded_rectangle((x, y, x + w, 319), 20,
                               fill=pal["bg"], outline=pal["line"], width=2)
        draw.rounded_rectangle((x + 24, 28, x + 86, 90), 18, fill=pal["card"],
                               outline=accent, width=2)
        draw.text((x + 37, 43), f"{i+1:02}", font=font(25, True), fill=accent)
        draw.line((x + 107, 59, x + w - 28, 59), fill=pal["line"], width=2)
        draw.text((x + 24, 124), step["title"], font=font(28, True), fill=pal["ink"])
        line, lines = "", []
        for word in step["body"].split():
            trial = (line + " " + word).strip()
            if draw.textlength(trial, font=font(25)) > w - 48 and line:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        for index, text in enumerate(lines):
            draw.text((x + 24, 181 + index * 37), text, font=font(25), fill=pal["muted"])
    return image


def app_image(app: dict, mode: str) -> Image.Image:
    pal = MODES[mode]
    image = Image.new("RGB", (1000, 580), pal["card"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 998, 578), 20, outline=pal["line"], width=2)
    draw.text((28, 22), app["domain"].upper(), font=font(18, True), fill=pal["accent"])
    draw.text((28, 53), app["hook"], font=font(27, True), fill=pal["ink"])
    if app.get("visual"):
        # Contain, never crop: workflow edges and approval controls must remain visible.
        with Image.open(ROOT / app["visual"]) as source:
            source.load()
            shot = ImageOps.contain(source.convert("RGB"), (944, 450),
                                    Image.Resampling.LANCZOS)
        draw.rounded_rectangle((27, 103, 973, 554), 10, fill=pal["bg"])
        image.paste(shot, (28 + (944 - shot.width) // 2, 104 + (450 - shot.height) // 2))
    else:
        # CloudServe is a service, so show its real pipeline rather than inventing a UI.
        stages = [("01", "CLASSIFY", "Rules + ML"),
                  ("02", "RETRIEVE", "Hybrid evidence"),
                  ("03", "ROUTE", "Code decides"),
                  ("04", "GUARD", "Validate + log")]
        draw.text((36, 136), "Support triage, with explicit decisions.",
                  font=font(27, True), fill=pal["ink"])
        for i, (number, title, body) in enumerate(stages):
            x = 34 + i * 240
            draw.rounded_rectangle((x, 220, x + 212, 382), 16,
                                   fill=pal["bg"], outline=pal["line"], width=2)
            draw.text((x + 18, 237), number, font=font(20, True), fill=pal["accent"])
            draw.text((x + 18, 282), title, font=font(22, True), fill=pal["ink"])
            draw.text((x + 18, 331), body, font=font(17), fill=pal["muted"])
            if i < 3:
                draw.text((x + 216, 282), "›", font=font(28), fill=pal["accent"])
        draw.rounded_rectangle((34, 430, 966, 524), 14, fill=pal["bg"])
        draw.text((56, 448), "AUTO-RESPOND OR ESCALATE", font=font(19, True), fill=pal["ink"])
        draw.text((56, 483), "Evaluation harness · decision audit · observability",
                  font=font(20), fill=pal["muted"])
    return image


def feature_capsules(app: dict, mode: str) -> Image.Image:
    pal = MODES[mode]
    image = Image.new("RGBA", (1000, 150), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for index, label in enumerate(app["features"]):
        x, y = 4 + (index % 2) * 500, 4 + (index // 2) * 74
        draw.rounded_rectangle((x, y, x + 482, y + 60), 30,
                               fill=pal["bg"], outline=pal["line"], width=2)
        draw.ellipse((x + 22, y + 25, x + 32, y + 35), fill=pal["accent"])
        draw.text((x + 48, y + 15), label, font=font(24), fill=pal["ink"])
    return image


def render_icon(kind: str) -> Image.Image:
    image = Image.new("RGB", (64, 64), "#132B39")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 62, 62), 12, outline="#417A7D", width=2)
    if kind == "video":
        draw.polygon(((26, 19), (26, 45), (46, 32)), fill="#8AE8CF")
    elif kind == "code":
        draw.line((22, 22, 12, 32, 22, 42), fill="#8AE8CF", width=3)
        draw.line((42, 22, 52, 32, 42, 42), fill="#8AE8CF", width=3)
        draw.line((36, 17, 28, 47), fill="#8AE8CF", width=3)
    else:
        draw.line((19, 45, 19, 19), fill="#8AE8CF", width=3)
        draw.line((19, 45, 48, 45), fill="#8AE8CF", width=3)
        draw.line((24, 36, 32, 28, 39, 32, 48, 19), fill="#8AE8CF", width=3)
    return image


def picture(stem: str, alt: str, width: str = "100%") -> str:
    label = escape(alt, quote=True)
    return (
        "<picture>"
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/cards/{stem}-dark.png">'
        f'<source media="(prefers-color-scheme: light)" srcset="assets/cards/{stem}-light.png">'
        f'<img src="assets/cards/{stem}-light.png" alt="{label}" width="{width}">'
        "</picture>"
    )


def project_title(app: dict) -> str:
    repo = f'https://github.com/{app["repo"]}'
    icons = [f'<a href="{repo}" title="View source code"><img src="assets/cards/icon-code.png" alt="Source code" width="26" height="26"></a>']
    if app.get("video"):
        icons.append(f'<a href="{escape(app["video"], quote=True)}" title="Watch demo"><img src="assets/cards/icon-video.png" alt="Watch demo" width="26" height="26"></a>')
    if app.get("evidence"):
        icons.append(f'<a href="{escape(app["evidence"], quote=True)}" title="View evaluation"><img src="assets/cards/icon-evaluation.png" alt="Evaluation" width="26" height="26"></a>')
    return f'<h3>{escape(app["name"])} &nbsp; {" ".join(icons)}</h3>'


def project_pair(apps: list[dict]) -> str:
    """One continuous cell per project, with no internal table dividers.

    Equal media and feature heights align these elements. Variable-height native
    story text comes last, so it cannot shift a neighboring feature grid.
    """
    cells = []
    for app in apps:
        target = app.get("video") or f'https://github.com/{app["repo"]}'
        content = (
            project_title(app)
            + f'\n<p><a href="{target}">{picture(app["id"], app["alt"])}</a></p>'
            + '\n<p><strong>Prominent tech features</strong><br>'
            + picture(f'{app["id"]}-features', "; ".join(app["features"])) + "</p>"
            + f'\n<p>{escape(app["blurb"])}</p>'
        )
        cells.append(f'<td width="50%" valign="top">\n{content}\n</td>')
    return "<table>\n<tr>\n" + "\n".join(cells) + "\n</tr>\n</table>"


def render_readme(data: dict) -> str:
    profile = data["profile"]
    rows = []
    for index in range(0, len(data["apps"]), 2):
        rows.append(project_pair(data["apps"][index:index + 2]))
    approach = picture("approach", " → ".join(
        f'{index+1}. {step["title"]}: {step["body"]}'
        for index, step in enumerate(data["approach"])))
    stack = "\n".join(f'| **{p["title"]}** | {" · ".join(p["items"])} |' for p in data["taxonomy"])
    more = "\n".join(f'- **[{p["name"]}](https://github.com/{p["repo"]})** — {p["blurb"]}' for p in data["more"])
    result = f"""<!-- Generated by scripts/render_readme.py. Edit sample-apps.json, then run the renderer. -->
{picture("hero", profile["areas"] + ". " + profile["tagline"] + ". Start with the problem. Stay open to the answer.")}

{profile["one_liner"]}

[Projects](#projects-in-practice) &nbsp;·&nbsp; [How I work](#how-i-work) &nbsp;·&nbsp; [Toolkit](#toolkit) &nbsp;·&nbsp; [All repositories ↗](https://github.com/{profile["handle"]}?tab=repositories)

---

## Projects in practice

{chr(10).join(rows)}

<sub>⌁ Code, demo, and evaluation icons sit beside each title. Sahyog uses synthetic/public data and is not a medical device.</sub>

## How I work

{approach}

## Toolkit

| Area | Technologies |
| :--- | :--- |
{stack}

<details>
<summary><strong>More work — logistics, retrieval, and cloud-native agents</strong></summary>

{more}

</details>

"""
    return result.rstrip() + "\n"


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for mode in MODES:
        save(hero(mode, data["profile"]), f"hero-{mode}.png")
        save(approach_panel(data["approach"], mode), f"approach-{mode}.png")
        for app in data["apps"]:
            save(app_image(app, mode), f'{app["id"]}-{mode}.png')
            save(feature_capsules(app, mode), f'{app["id"]}-features-{mode}.png')
    for kind in ("code", "video", "evaluation"):
        save(render_icon(kind), f"icon-{kind}.png")
    (ROOT / "README.md").write_text(render_readme(data), encoding="utf-8")
    print(f'Rendered {len(data["apps"])} showcases in light and dark themes.')


if __name__ == "__main__":
    main()
