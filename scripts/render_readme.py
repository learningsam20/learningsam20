#!/usr/bin/env python3
"""Render profile README and SVG panels from sample-apps.json."""

from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

YOUTUBE_ID = re.compile(r"(?:youtu\.be/|v=)([A-Za-z0-9_-]{6,})")

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "sample-apps.json"
ASSETS = ROOT / "assets"
APPS_DIR = ASSETS / "apps"
CARDS_DIR = ASSETS / "cards"
PLAY_PNG = ASSETS / "play.png"

# One surface for the whole page. GitHub still owns the canvas, so every
# generated panel uses this fill to avoid black / white / black banding.
DECK = {
    "bg": "#0D1117",
    "panel": "#161B22",
    "line": "#30363D",
    "signal": "#3FB950",
    "ink": "#E6EDF3",
    "muted": "#8B949E",
    "dim": "#6E7681",
}
FONT = "ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
UA = "learningsam20-profile"
CARD_W, CARD_H = 1280, 720
META_W, META_H = 1280, 200


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text())


def wrap(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if len(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def relative_time(iso: str | None) -> str:
    if not iso:
        return ""
    pushed = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    delta = datetime.now(timezone.utc) - pushed
    days = delta.days
    if days <= 0:
        return "today"
    if days == 1:
        return "1d"
    if days < 14:
        return f"{days}d"
    if days < 60:
        return f"{days // 7}w"
    return f"{days // 30}mo"


def ssl_ctx() -> ssl.SSLContext:
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def github_repo(full_name: str) -> dict | None:
    token = os.environ.get("GITHUB_TOKEN", "")
    req = urllib.request.Request(
        f"https://api.github.com/repos/{full_name}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": UA,
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15, context=ssl_ctx()) as resp:
            return json.load(resp)
    except Exception:
        return None


def live_ok(url: str | None) -> bool:
    if not url:
        return False
    ctx = ssl_ctx()
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                return 200 <= resp.status < 400
        except Exception:
            continue
    return False


def youtube_id(url: str | None) -> str | None:
    if not url:
        return None
    match = YOUTUBE_ID.search(url)
    return match.group(1) if match else None


def write_svg(path: Path, body: str, width: int, height: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">\n{body}\n</svg>\n'
    )


def ensure_play_png() -> None:
    if PLAY_PNG.exists():
        return
    svg = ASSETS / "play.svg"
    svg.write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128">
  <circle cx="64" cy="64" r="58" fill="#0D1117" fill-opacity="0.55" stroke="#E6EDF3" stroke-width="4"/>
  <polygon points="52,40 52,88 94,64" fill="#E6EDF3"/>
</svg>
"""
    )
    ql = shutil.which("qlmanage")
    if ql:
        subprocess.run(
            [ql, "-t", "-s", "128", "-o", str(ASSETS), str(svg)],
            check=False,
            capture_output=True,
        )
        produced = ASSETS / "play.svg.png"
        if produced.exists():
            produced.replace(PLAY_PNG)
            return
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run(
            [ffmpeg, "-y", "-background", "none", "-i", str(svg), str(PLAY_PNG)],
            check=False,
            capture_output=True,
        )


def process_card(app: dict) -> Path:
    """Normalize every still to 1280x720. Videos get a play control on top."""
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    dest = CARDS_DIR / f"{app['id']}.jpg"
    src = ROOT / app["visual"]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not src.exists():
        return dest if dest.exists() else src
    vf = (
        f"scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,"
        f"crop={CARD_W}:{CARD_H}"
    )
    cmd = [ffmpeg, "-y", "-i", str(src)]
    if app.get("video") and PLAY_PNG.exists():
        cmd += ["-i", str(PLAY_PNG)]
        cmd += [
            "-filter_complex",
            f"[0:v]{vf}[bg];[bg][1:v]overlay=(W-w)/2:(H-h)/2",
        ]
    else:
        cmd += ["-vf", vf]
    cmd += ["-q:v", "3", str(dest)]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0 and dest.exists() is False:
        return src
    return dest if dest.exists() else src


def render_header(profile: dict) -> str:
    lines = wrap(profile["one_liner"], 88)[:2]
    tagline = "\n".join(
        f'  <text x="48" y="{132 + i * 24}" font-family="{FONT}" font-size="18" fill="{DECK["muted"]}">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    return f"""  <rect width="1280" height="200" fill="{DECK["bg"]}"/>
  <rect x="48" y="188" width="80" height="3" rx="1.5" fill="{DECK["signal"]}"/>
  <text x="48" y="52" font-family="{MONO}" font-size="13" fill="{DECK["dim"]}">{escape(profile["handle"])}</text>
  <text x="48" y="104" font-family="{FONT}" font-size="44" font-weight="700" fill="{DECK["ink"]}">{escape(profile["name"])}</text>
{tagline}
"""


def render_work_banner() -> str:
    return f"""  <rect width="1280" height="56" fill="{DECK["bg"]}"/>
  <text x="48" y="38" font-family="{FONT}" font-size="20" font-weight="600" fill="{DECK["ink"]}">Work</text>
  <text x="1232" y="38" text-anchor="end" font-family="{FONT}" font-size="14" fill="{DECK["dim"]}">Console · demo · repo</text>
"""


def render_app_card(app: dict, *, featured: bool, updated: str, is_live: bool) -> str:
    theme = app["theme"]
    parts = [
        f'  <rect width="{META_W}" height="{META_H}" fill="{DECK["bg"]}"/>',
        f'  <rect x="0" y="0" width="{META_W}" height="{META_H}" fill="{DECK["panel"]}"/>',
        f'  <rect x="0" y="0" width="6" height="{META_H}" fill="{theme["accent"]}"/>',
    ]
    kicker = app["domain"].upper()
    if featured:
        kicker = f"{kicker}  ·  FEATURED"
    parts.append(
        f'  <text x="28" y="36" font-family="{MONO}" font-size="12" letter-spacing="1.5" fill="{theme["accent"]}">{escape(kicker)}</text>'
    )
    bits = []
    if app.get("video"):
        bits.append("Video")
    if is_live:
        bits.append("Live")
    else:
        bits.append("Repo")
    if updated:
        bits.append(updated)
    parts.append(
        f'  <text x="{META_W - 28}" y="36" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DECK["muted"]}">{escape("  ·  ".join(bits))}</text>'
    )
    parts.append(
        f'  <text x="28" y="72" font-family="{FONT}" font-size="26" font-weight="700" fill="{DECK["ink"]}">{escape(app["name"])}</text>'
    )
    blurb = wrap(app["blurb"], 88)[:2]
    while len(blurb) < 2:
        blurb.append("")
    for i, line in enumerate(blurb):
        parts.append(
            f'  <text x="28" y="{102 + i * 20}" font-family="{FONT}" font-size="14" fill="{DECK["muted"]}">{escape(line)}</text>'
        )
    px = 28
    chips = list(app["stack"][:4])
    while len(chips) < 4:
        chips.append("")
    for chip in chips:
        if not chip:
            px += 88
            continue
        pw = 18 + len(chip) * 8
        parts.append(
            f'  <rect x="{px}" y="156" width="{pw}" height="24" rx="4" fill="{DECK["bg"]}"/>'
        )
        parts.append(
            f'  <text x="{px + pw / 2}" y="173" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{DECK["ink"]}">{escape(chip)}</text>'
        )
        px += pw + 10
    return "\n".join(parts)


def render_skills(taxonomy: list[dict]) -> str:
    parts = [f'  <rect width="1280" height="280" fill="{DECK["bg"]}"/>']
    parts.append(
        f'  <text x="48" y="40" font-family="{FONT}" font-size="20" font-weight="600" fill="{DECK["ink"]}">Stack</text>'
    )
    col_w = 292
    gap = 16
    x0 = 48
    y0 = 64
    for i, col in enumerate(taxonomy):
        x = x0 + i * (col_w + gap)
        parts.append(
            f'  <rect x="{x}" y="{y0}" width="{col_w}" height="188" rx="8" fill="{DECK["panel"]}" stroke="{DECK["line"]}"/>'
        )
        parts.append(
            f'  <text x="{x + 20}" y="{y0 + 36}" font-family="{MONO}" font-size="12" letter-spacing="1.5" fill="{DECK["signal"]}">{escape(col["title"].upper())}</text>'
        )
        items = list(col["items"][:4])
        while len(items) < 4:
            items.append("")
        for n, item in enumerate(items):
            parts.append(
                f'  <text x="{x + 20}" y="{y0 + 72 + n * 28}" font-family="{FONT}" font-size="16" fill="{DECK["ink"]}">{escape(item)}</text>'
            )
    return "\n".join(parts)


def cell_html(app: dict, card: Path) -> str:
    media_href = app.get("video") or app.get("live") or f"https://github.com/{app['repo']}"
    repo_href = f"https://github.com/{app['repo']}"
    rel = card.relative_to(ROOT).as_posix()
    return f"""<td valign="top" width="50%" bgcolor="0D1117">
<a href="{media_href}"><img src="{rel}" width="100%" alt="{escape(app["name"])} — {'video' if app.get('video') else 'preview'}" /></a>
<a href="{repo_href}"><img src="assets/apps/{app['id']}.svg" width="100%" alt="{escape(app['name'])}" /></a>
</td>"""


def render_readme(data: dict, cards: dict[str, Path]) -> str:
    apps = data["apps"]
    rows = []
    for i in range(0, len(apps), 2):
        left = apps[i]
        right = apps[i + 1]
        rows.append(
            "<tr>\n"
            + cell_html(left, cards[left["id"]])
            + "\n"
            + cell_html(right, cards[right["id"]])
            + "\n</tr>"
        )
    table = (
        '<table width="100%" cellspacing="0" cellpadding="0" bgcolor="0D1117">\n'
        + "\n".join(rows)
        + "\n</table>"
    )
    return f"""<!-- Generated by scripts/render_readme.py. Edit sample-apps.json. -->
<div align="center">
  <img src="assets/header.svg" alt="Sam" width="100%" />
  <img src="assets/work.svg" alt="Work" width="100%" />
</div>

{table}

<div align="center">
  <img src="assets/skills.svg" alt="Stack" width="100%" />
</div>
"""


def main() -> None:
    data = load_data()
    apps = data["apps"]
    featured_id = apps[spotlight_choice(len(apps))]["id"]

    statuses: dict[str, dict] = {}
    for app in apps:
        meta = github_repo(app["repo"]) or {}
        statuses[app["id"]] = {
            "updated": relative_time(meta.get("pushed_at")),
            "live": live_ok(app.get("live")),
        }

    ASSETS.mkdir(parents=True, exist_ok=True)
    APPS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_play_png()

    cards: dict[str, Path] = {}
    for app in apps:
        cards[app["id"]] = process_card(app)

    write_svg(ASSETS / "header.svg", render_header(data["profile"]), 1280, 200)
    write_svg(ASSETS / "work.svg", render_work_banner(), 1280, 56)
    write_svg(ASSETS / "skills.svg", render_skills(data["taxonomy"]), 1280, 280)

    for app in apps:
        st = statuses[app["id"]]
        write_svg(
            APPS_DIR / f"{app['id']}.svg",
            render_app_card(
                app,
                featured=app["id"] == featured_id,
                updated=st["updated"],
                is_live=st["live"],
            ),
            META_W,
            META_H,
        )

    (ROOT / "README.md").write_text(render_readme(data, cards))
    print("Rendered profile")


def spotlight_choice(n: int) -> int:
    return datetime.now(timezone.utc).toordinal() // 14 % n


if __name__ == "__main__":
    main()
