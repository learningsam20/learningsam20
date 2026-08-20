#!/usr/bin/env python3
"""Render Signal Deck profile assets from sample-apps.json."""

from __future__ import annotations

import json
import os
import re
import ssl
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
DECK = {
    "bg": "#070B14",
    "panel": "#0F172A",
    "line": "#1E293B",
    "signal": "#2EE6A6",
    "ink": "#E8EEF7",
    "muted": "#8B9BB4",
    "dim": "#5A6A82",
}
FONT = "ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
UA = "learningsam20-signal-deck"


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text())


def spotlight_index(n: int, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    return (now.toordinal() // 14) % n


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
        return "n/a"
    pushed = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    delta = datetime.now(timezone.utc) - pushed
    days = delta.days
    if days <= 0:
        hours = max(1, int(delta.total_seconds() // 3600))
        return f"{hours}h ago"
    if days == 1:
        return "1d ago"
    if days < 14:
        return f"{days}d ago"
    if days < 60:
        return f"{days // 7}w ago"
    return f"{days // 30}mo ago"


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
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.load(resp)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def live_ok(url: str | None) -> bool:
    if not url:
        return False
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
            return 200 <= resp.status < 400
    except Exception:
        try:
            req = urllib.request.Request(url, method="GET", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                return 200 <= resp.status < 400
        except Exception:
            return False


def youtube_id(url: str | None) -> str | None:
    if not url:
        return None
    match = YOUTUBE_ID.search(url)
    return match.group(1) if match else None


def download(url: str, dest: Path) -> bool:
    if not url.startswith(("http://", "https://")):
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            payload = resp.read()
        if len(payload) < 800:
            return False
        dest.write_bytes(payload)
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def ensure_visual(app: dict) -> None:
    dest = ROOT / app["visual"]
    if dest.exists() and dest.stat().st_size > 800:
        return
    video_id = youtube_id(app.get("video"))
    if video_id:
        for quality in ("maxresdefault", "sddefault", "hqdefault"):
            if download(f"https://img.youtube.com/vi/{video_id}/{quality}.jpg", dest):
                return
    source = app.get("visual_src")
    if source:
        download(source, dest)


def write_svg(path: Path, body: str, width: int, height: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">\n{body}\n</svg>\n'
    )


def render_header(profile: dict, spotlight: dict, refreshed: str) -> str:
    theme = spotlight["theme"]
    accent = theme["accent"]
    return f"""  <rect width="1280" height="220" fill="{DECK["bg"]}"/>
  <rect width="8" height="220" fill="{accent}"/>
  <rect x="1180" y="-40" width="180" height="180" rx="90" fill="{theme["bg"]}" opacity="0.9"/>
  <circle cx="1248" cy="168" r="70" fill="{DECK["panel"]}"/>
  <circle cx="1248" cy="168" r="28" fill="none" stroke="{accent}" stroke-width="3"/>
  <circle cx="1248" cy="168" r="6" fill="{DECK["signal"]}"/>
  <text x="40" y="48" font-family="{MONO}" font-size="13" letter-spacing="4" fill="{DECK["signal"]}">SIGNAL DECK</text>
  <text x="40" y="104" font-family="{FONT}" font-size="48" font-weight="700" fill="{DECK["ink"]}">{escape(profile["name"])}</text>
{chr(10).join(f'  <text x="40" y="{140 + i * 22}" font-family="{FONT}" font-size="17" fill="{DECK["muted"]}">{escape(line)}</text>' for i, line in enumerate(wrap(profile["one_liner"], 78)[:2]))}
  <text x="40" y="196" font-family="{MONO}" font-size="13" fill="{accent}">FORTNIGHT THEME · {escape(theme["name"].upper())} · {escape(spotlight["name"].upper())}</text>
  <text x="1260" y="36" text-anchor="end" font-family="{MONO}" font-size="11" fill="{DECK["dim"]}">{escape(refreshed)}</text>
"""


def render_languages(languages: list[dict]) -> str:
    total = sum(item["bytes"] for item in languages) or 1
    parts = ['  <rect width="1280" height="300" fill="#070B14"/>']
    parts.append(
        f'  <text x="32" y="42" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{DECK["signal"]}">LANGUAGES · FEATURED APPS</text>'
    )
    y = 72
    bar_x, bar_w = 200, 980
    for item in languages:
        share = item["bytes"] / total
        w = max(12, int(bar_w * share))
        pct = f"{share * 100:.0f}%"
        parts.append(
            f'  <text x="32" y="{y + 16}" font-family="{FONT}" font-size="15" fill="{DECK["ink"]}">{escape(item["name"])}</text>'
        )
        parts.append(
            f'  <rect x="{bar_x}" y="{y}" width="{bar_w}" height="18" rx="9" fill="{DECK["panel"]}"/>'
        )
        parts.append(
            f'  <rect x="{bar_x}" y="{y}" width="{w}" height="18" rx="9" fill="{item["color"]}"/>'
        )
        parts.append(
            f'  <text x="{bar_x + bar_w + 12}" y="{y + 15}" font-family="{MONO}" font-size="13" fill="{DECK["muted"]}">{pct}</text>'
        )
        y += 34
    # OPA is real but tiny by byte count — show it as a presence chip, not a 0% bar.
    extras = [("OPA / Rego", "#7D9199"), ("Dockerfile", "#2496ED"), ("SQLite", "#003B57")]
    parts.append(
        f'  <text x="32" y="268" font-family="{MONO}" font-size="12" fill="{DECK["dim"]}">ALSO IN THE RACK</text>'
    )
    px = 180
    for name, color in extras:
        pw = 20 + len(name) * 8
        parts.append(
            f'  <rect x="{px}" y="250" width="{pw}" height="26" rx="13" fill="{DECK["panel"]}" stroke="{color}"/>'
        )
        parts.append(
            f'  <text x="{px + pw / 2}" y="268" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{DECK["ink"]}">{escape(name)}</text>'
        )
        px += pw + 12
    return "\n".join(parts)


def skill_icon(kind: int, x: int, y: int, accent: str) -> str:
    if kind == 0:
        return f"""  <circle cx="{x}" cy="{y}" r="6" fill="{accent}"/>
  <circle cx="{x + 22}" cy="{y - 10}" r="6" fill="{accent}" opacity="0.8"/>
  <circle cx="{x + 22}" cy="{y + 10}" r="6" fill="{accent}" opacity="0.8"/>
  <line x1="{x + 6}" y1="{y}" x2="{x + 16}" y2="{y - 8}" stroke="{accent}" stroke-width="2"/>
  <line x1="{x + 6}" y1="{y}" x2="{x + 16}" y2="{y + 8}" stroke="{accent}" stroke-width="2"/>"""
    if kind == 1:
        return f"""  <path d="M{x} {y - 14} L{x + 18} {y - 10} L{x + 18} {y + 6} C{x + 18} {y + 14} {x + 9} {y + 20} {x} {y + 22} C{x - 9} {y + 20} {x - 18} {y + 14} {x - 18} {y + 6} L{x - 18} {y - 10} Z" fill="none" stroke="{accent}" stroke-width="2.5"/>
  <path d="M{x - 6} {y + 2} L{x - 1} {y + 7} L{x + 8} {y - 5}" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linecap="round"/>"""
    if kind == 2:
        return f"""  <circle cx="{x}" cy="{y}" r="16" fill="none" stroke="{accent}" stroke-width="2"/>
  <circle cx="{x}" cy="{y}" r="8" fill="none" stroke="{accent}" stroke-width="2" opacity="0.6"/>
  <line x1="{x}" y1="{y}" x2="{x + 14}" y2="{y - 10}" stroke="{accent}" stroke-width="2"/>
  <circle cx="{x}" cy="{y}" r="3" fill="{accent}"/>"""
    return f"""  <rect x="{x - 12}" y="{y - 10}" width="24" height="20" rx="3" fill="none" stroke="{accent}" stroke-width="2"/>
  <line x1="{x - 6}" y1="{y - 4}" x2="{x + 6}" y2="{y - 4}" stroke="{accent}" stroke-width="2"/>
  <line x1="{x - 6}" y1="{y + 4}" x2="{x + 6}" y2="{y + 4}" stroke="{accent}" stroke-width="2"/>"""


def render_skills(skills: list[dict]) -> str:
    parts = ['  <rect width="1280" height="360" fill="#070B14"/>']
    parts.append(
        f'  <text x="32" y="42" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{DECK["signal"]}">SKILLS · HOW THE APPS ARE BUILT</text>'
    )
    positions = [(24, 64), (652, 64), (24, 208), (652, 208)]
    accents = ["#2EE6A6", "#E0B44A", "#8B7CFF", "#FB7185"]
    for i, skill in enumerate(skills):
        x, y = positions[i]
        accent = accents[i]
        parts.append(
            f'  <rect x="{x}" y="{y}" width="604" height="128" rx="16" fill="{DECK["panel"]}" stroke="{DECK["line"]}"/>'
        )
        parts.append(f'  <rect x="{x}" y="{y}" width="6" height="128" rx="3" fill="{accent}"/>')
        parts.append(skill_icon(i, x + 42, y + 36, accent))
        parts.append(
            f'  <text x="{x + 72}" y="{y + 32}" font-family="{FONT}" font-size="20" font-weight="700" fill="{DECK["ink"]}">{escape(skill["title"])}</text>'
        )
        parts.append(
            f'  <text x="{x + 72}" y="{y + 58}" font-family="{FONT}" font-size="14" fill="{DECK["muted"]}">{escape(skill["blurb"])}</text>'
        )
        px = x + 72
        for pill in skill["pills"]:
            pw = 18 + len(pill) * 8
            parts.append(
                f'  <rect x="{px}" y="{y + 78}" width="{pw}" height="26" rx="13" fill="{DECK["bg"]}" stroke="{accent}" stroke-opacity="0.5"/>'
            )
            parts.append(
                f'  <text x="{px + pw / 2}" y="{y + 96}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{accent}">{escape(pill)}</text>'
            )
            px += pw + 10
    return "\n".join(parts)


def render_app_card(app: dict, *, spotlight: bool, updated: str, is_live: bool) -> str:
    theme = app["theme"]
    w, h = 620, 196
    parts = [f'  <rect width="{w}" height="{h}" rx="18" fill="{theme["bg"]}"/>']
    parts.append(f'  <rect width="8" height="{h}" rx="4" fill="{theme["accent"]}"/>')
    label = "SPOTLIGHT" if spotlight else "SAMPLE"
    parts.append(
        f'  <text x="28" y="32" font-family="{MONO}" font-size="12" letter-spacing="2" fill="{theme["accent"]}">{escape(theme["name"].upper())} · {label}</text>'
    )
    status = "LIVE" if is_live else "REPO"
    status_color = DECK["signal"] if is_live else theme["muted"]
    demo = "▶ DEMO  " if app.get("video") else ""
    parts.append(
        f'  <text x="{w - 20}" y="32" text-anchor="end" font-family="{MONO}" font-size="11" fill="{status_color}">{demo}{status} · {escape(updated)}</text>'
    )
    parts.append(
        f'  <text x="28" y="68" font-family="{FONT}" font-size="26" font-weight="700" fill="{theme["ink"]}">{escape(app["name"])}</text>'
    )
    parts.append(
        f'  <text x="28" y="92" font-family="{FONT}" font-size="13" fill="{theme["muted"]}">{escape(app["domain"])}</text>'
    )
    for i, line in enumerate(wrap(app["blurb"], 62)[:2]):
        parts.append(
            f'  <text x="28" y="{118 + i * 18}" font-family="{FONT}" font-size="13" fill="{theme["ink"]}" opacity="0.9">{escape(line)}</text>'
        )
    px = 28
    for chip in app["stack"][:4]:
        pw = round(16 + len(chip) * 7.2)
        parts.append(
            f'  <rect x="{px}" y="{h - 44}" width="{pw}" height="22" rx="11" fill="#000000" fill-opacity="0.28"/>'
        )
        parts.append(
            f'  <text x="{px + pw / 2}" y="{h - 28}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{theme["ink"]}">{escape(chip)}</text>'
        )
        px += pw + 8
    return "\n".join(parts)


def app_rows(apps: list[dict]) -> list[tuple[dict, dict | None]]:
    rows = []
    for i in range(0, len(apps), 2):
        left = apps[i]
        right = apps[i + 1] if i + 1 < len(apps) else None
        rows.append((left, right))
    return rows


def cell_html(app: dict) -> str:
    media_href = app.get("video") or app.get("live") or f"https://github.com/{app['repo']}"
    repo_href = f"https://github.com/{app['repo']}"
    visual = app["visual"]
    return f"""<td valign="top" width="50%">
<a href="{media_href}"><img src="{visual}" alt="{escape(app["name"])} demo" /></a>
<br />
<a href="{repo_href}"><img src="assets/apps/{app["id"]}.svg" alt="{escape(app["name"])}" /></a>
</td>"""


def render_readme(
    data: dict,
    ordered: list[dict],
    spotlight: dict,
    refreshed: str,
) -> str:
    profile = data["profile"]
    platforms = ",".join(data["platforms"])
    table_rows = []
    for left, right in app_rows(ordered):
        right_html = cell_html(right) if right else "<td></td>"
        table_rows.append(f"<tr>\n{cell_html(left)}\n{right_html}\n</tr>")
    table = "<table>\n" + "\n".join(table_rows) + "\n</table>"
    extra = "[SMB advisor](https://github.com/learningsam20/smb_advisor) · [sales assistant](https://github.com/learningsam20/sales_assistant) · [smart invoice](https://github.com/learningsam20/smart_invoice) · [Superset hardening](https://github.com/learningsam20/superset-custom)"
    return f"""<!-- Generated by scripts/render_readme.py. Edit sample-apps.json, then re-run the script. -->
<div align="center">
  <img src="assets/header.svg" alt="{escape(profile["deck"])} — {escape(profile["name"])}" width="100%" />
</div>

<p align="center">
  <em>{escape(profile["tagline"])}</em>
</p>

<p align="center">
  <a href="https://github.com/{spotlight["repo"]}"><strong>Fortnight spotlight:</strong> {escape(spotlight["name"])} · {escape(spotlight["theme"]["name"])}</a>
</p>

### Sample apps

Themed, shipped end-to-end. Each card is a working console — screenshot or demo video, then the stack. Spotlight and live badges refresh on the 1st and 15th.

{table}

### Languages

Mix from the four featured apps only — not the old coursework repos. OPA / Rego is a first-class language in Control Plane; it sits on the rack below because byte-count bars would hide it.

<div align="center">
  <img src="assets/languages.svg" alt="Languages used in featured apps" width="100%" />
</div>

### Skills

<div align="center">
  <img src="assets/skills.svg" alt="Skills as Signal Deck modules" width="100%" />
</div>

<p align="center">
  <img src="https://skillicons.dev/icons?i={platforms}" alt="Platforms" />
</p>

### Also in the lab

{extra}

<p align="center"><sub>Signal Deck · last rendered {escape(refreshed)} UTC · <a href="https://github.com/{profile["handle"]}/{profile["handle"]}/actions">refresh workflow</a></sub></p>
"""


def main() -> None:
    data = load_data()
    apps = data["apps"]
    idx = spotlight_index(len(apps))
    spotlight = apps[idx]
    ordered = [spotlight] + [app for i, app in enumerate(apps) if i != idx]
    refreshed = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

    statuses: dict[str, dict] = {}
    for app in apps:
        meta = github_repo(app["repo"]) or {}
        statuses[app["id"]] = {
            "updated": relative_time(meta.get("pushed_at")),
            "live": live_ok(app.get("live")),
        }

    ASSETS.mkdir(parents=True, exist_ok=True)
    APPS_DIR.mkdir(parents=True, exist_ok=True)
    for app in apps:
        ensure_visual(app)
    write_svg(ASSETS / "header.svg", render_header(data["profile"], spotlight, refreshed), 1280, 220)
    write_svg(ASSETS / "languages.svg", render_languages(data["languages"]), 1280, 300)
    write_svg(ASSETS / "skills.svg", render_skills(data["skills"]), 1280, 360)

    for app in apps:
        st = statuses[app["id"]]
        write_svg(
            APPS_DIR / f"{app['id']}.svg",
            render_app_card(
                app,
                spotlight=app["id"] == spotlight["id"],
                updated=st["updated"],
                is_live=st["live"],
            ),
            620,
            196,
        )

    (ROOT / "README.md").write_text(
        render_readme(data, ordered, spotlight, refreshed)
    )
    print(f"Rendered Signal Deck · spotlight={spotlight['name']} · {refreshed} UTC")


if __name__ == "__main__":
    main()
