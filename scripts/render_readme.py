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
    image.convert("RGB").save(CARDS_DIR / name, optimize=True)


def hero(mode: str, profile: dict) -> Image.Image:
    pal = MODES[mode]
    image = Image.new("RGB", (1600, 420), pal["card"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 1598, 418), 24, outline=pal["line"], width=2)
    draw.rounded_rectangle((52, 54, 58, 364), 3, fill=pal["accent"])
    draw.text((88, 49), f'{profile["name"].upper()}  /  AGENT SYSTEMS & APPLIED AI',
              font=font(20, True), fill=pal["muted"])
    draw.text((84, 110), "Reliable agents.", font=font(66, True), fill=pal["ink"])
    draw.text((84, 195), "Deliberate engineering.", font=font(56, True), fill=pal["ink"])
    draw.text((88, 301), "Durable state. Clear boundaries. Human judgment.",
              font=font(24), fill=pal["muted"])
    # A small workflow motif, not a screenshot or an unsupported performance claim.
    for y in range(60, 370, 24):
        for x in range(1110, 1540, 24):
            draw.ellipse((x, y, x + 2, y + 2), fill=pal["line"])
    labels = [("PLAN", 92), ("POLICY + HUMAN", 178), ("ACT + TRACE", 264)]
    draw.line((1320, 115, 1320, 308), fill=pal["accent"], width=3)
    for label, y in labels:
        draw.rounded_rectangle((1150, y, 1490, y + 58), 14,
                               fill=pal["bg"], outline=pal["line"], width=2)
        draw.ellipse((1170, y + 23, 1182, y + 35), fill=pal["accent"])
        draw.text((1200, y + 17), label, font=font(18, True), fill=pal["ink"])
    return image


def app_image(app: dict, mode: str) -> Image.Image:
    pal = MODES[mode]
    image = Image.new("RGB", (1000, 580), pal["card"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 998, 578), 20, outline=pal["line"], width=2)
    draw.text((28, 22), app["domain"].upper(), font=font(18, True), fill=pal["accent"])
    draw.text((28, 53), app["name"], font=font(26, True), fill=pal["ink"])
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


def picture(stem: str, alt: str, width: str = "100%") -> str:
    label = escape(alt, quote=True)
    return (
        "<picture>"
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/cards/{stem}-dark.png">'
        f'<source media="(prefers-color-scheme: light)" srcset="assets/cards/{stem}-light.png">'
        f'<img src="assets/cards/{stem}-light.png" alt="{label}" width="{width}">'
        "</picture>"
    )


def app_cell(app: dict) -> str:
    repo = f'https://github.com/{app["repo"]}'
    primary = app.get("video") or repo
    links = [f'<a href="{repo}">Source code</a>']
    if app.get("video"):
        links.insert(0, f'<a href="{escape(app["video"], quote=True)}">Watch demo ↗</a>')
    if app.get("evidence"):
        links.append(f'<a href="{escape(app["evidence"], quote=True)}">Evaluation ↗</a>')
    return f"""<td width="50%" valign="top">
<a href="{primary}">{picture(app["id"], app["alt"])}</a>
<h3><a href="{repo}">{escape(app["name"])}</a></h3>
<p>{escape(app["blurb"])}</p>
<p><strong>Engineering focus:</strong> {escape(app["focus"])}</p>
<p><sub>{escape(" · ".join(app["stack"]))}</sub></p>
<p>{' &nbsp;·&nbsp; '.join(links)}</p>
</td>"""


def render_readme(data: dict) -> str:
    profile = data["profile"]
    rows = []
    for index in range(0, len(data["apps"]), 2):
        rows.append("<tr>\n" + "\n".join(app_cell(app) for app in data["apps"][index:index + 2]) + "\n</tr>")
    approach = "\n".join(f'- **{p["title"]}.** {p["body"]}' for p in data["approach"])
    stack = "\n".join(f'| **{p["title"]}** | {" · ".join(p["items"])} |' for p in data["taxonomy"])
    more = "\n".join(f'- **[{p["name"]}](https://github.com/{p["repo"]})** — {p["blurb"]}' for p in data["more"])
    return f"""<!-- Generated by scripts/render_readme.py. Edit sample-apps.json, then run the renderer. -->
{picture("hero", "Sam — Reliable agents. Deliberate engineering. Durable state, clear boundaries, human judgment.")}

# Hi, I'm {escape(profile["name"])}.

{profile["one_liner"]}

*{profile["tagline"]}*

[Selected work](#selected-work) &nbsp;·&nbsp; [Engineering principles](#engineering-principles) &nbsp;·&nbsp; [Tools I work with](#tools-i-work-with) &nbsp;·&nbsp; [All repositories](https://github.com/{profile["handle"]}?tab=repositories)

---

## Selected work

Six projects spanning agent reliability, governance, cloud orchestration, and applied AI.
Start with **IncidentTwin** for durable execution or **Agent Control Plane** for policy and auditability.

<table>
{chr(10).join(rows)}
</table>

These are engineering projects and demonstrations; repository documentation covers setup, operating modes, and limitations. Videos and source are the primary entry points, not availability promises for hosted demos.

## Engineering principles

{approach}

## Tools I work with

| Area | Technologies |
| :--- | :--- |
{stack}

<details>
<summary><strong>More work — logistics, retrieval, and cloud-native agents</strong></summary>

{more}

</details>

---

**Interested in the engineering?** Each featured repository includes its own architecture and setup documentation.
"""


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for mode in MODES:
        save(hero(mode, data["profile"]), f"hero-{mode}.png")
        for app in data["apps"]:
            save(app_image(app, mode), f'{app["id"]}-{mode}.png')
    (ROOT / "README.md").write_text(render_readme(data), encoding="utf-8")
    print(f'Rendered {len(data["apps"])} showcases in light and dark themes.')


if __name__ == "__main__":
    main()
