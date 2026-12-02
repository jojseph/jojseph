#!/usr/bin/env python3
"""Generate animated GitHub profile SVG cards into profile/cards/."""

from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
CARDS_DIR = ROOT / "cards"
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"

STATIC = os.environ.get("STATIC", "0") == "1"

# Palette — strictly charcoal, cream, tangerine, butter, sage, blush (no purple/cyan neon)
BG = "#0F1012"
SURFACE = "#16181D"
BORDER = "#26292E"
TEXT = "#F3EEE6"
MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]

FONT_FILES = {
    "bricolage-500": ("Bricolage Grotesque", 500, "bricolage-grotesque-latin-500-normal.woff"),
    "bricolage-700": ("Bricolage Grotesque", 700, "bricolage-grotesque-latin-700-normal.woff"),
    "bricolage-800": ("Bricolage Grotesque", 800, "bricolage-grotesque-latin-800-normal.woff"),
    "mono-400": ("Fragment Mono", 400, "fragment-mono-latin-400-normal.woff"),
}

PROFILE: dict[str, Any] = {
    "username": os.environ.get("GITHUB_USERNAME", "jojseph"),
    "name": "Joseph Novabos",
    "full_name": "Joseph Victor Novabos",
    "location": "Cebu, Philippines",
    "website": "jojseph.dev",
    "email": "josephvictornovabos@gmail.com",
    "linkedin": "https://linkedin.com/in/joseph-novabos",
    "status": "Open to Internships",
    "roles": [
        "Software Developer · Polyglot Builder",
        "Language Designer · Building LEXOR",
        "Android & Kotlin App Developer",
        "AI/ML & Systems Tinkerer",
    ],
    "building_line": "Building LEXOR — a programming language & interpreter in C#",
    "learning_line": "Learning: Compilers, Kotlin Android & Neural Nets from scratch",
    "header_orbit_icons": [
        "java", "csharp", "python", "typescript",
        "kotlin", "dart", "springboot", "flutter",
    ],
    "tech_rings": [
        {
            "title": "LANGUAGES",
            "color": BUTTER,
            "dir": 1,
            "tilt": -12.0,
            "dur": 20.0,
            "tools": [
                "java", "csharp", "python", "typescript", "kotlin",
                "dart", "html5", "css3", "javascript",
            ],
        },
        {
            "title": "FRAMEWORKS & MOBILE",
            "color": TANGERINE,
            "dir": -1,
            "tilt": 10.0,
            "dur": 17.0,
            "tools": ["springboot", "flutter", "android", "dotnet", "nodejs"],
        },
        {
            "title": "TOOLS & PLATFORMS",
            "color": SAGE,
            "dir": 1,
            "tilt": -10.0,
            "dur": 22.0,
            "tools": [
                "git", "github", "vscode", "visualstudio",
                "intellijidea", "androidstudio", "linux",
            ],
        },
    ],
    "about_chat": [
        ("Hey Joseph! What are you building right now?", False),
        ("LEXOR — a programming language & interpreter in C# (lexer -> AST -> runtime).", True),
        ("What's your core stack look like?", False),
        ("Polyglot by choice: Java, C#, Python, Kotlin, TypeScript & Dart across mobile and web.", True),
        ("How do you like to learn new systems?", False),
        ("Build it from first principles — from back-prop neural nets (BPNN) to custom parsers.", True),
        ("Open to internships or collaborations?", False),
        ("Always! Reach me at josephvictornovabos@gmail.com or jojseph.dev.", True),
    ],
    "projects": [
        {
            "name": "LEXOR",
            "repo": "LEXOR-Programming-Language---Interpreter",
            "url": "https://github.com/jojseph/LEXOR-Programming-Language---Interpreter",
            "desc": "A programming language & interpreter built from scratch — full pipeline from lexer, parser, and AST to runtime.",
            "lang": "C#",
            "tech": ["csharp", "dotnet"],
            "bg": TANGERINE,
            "watermark": "csharp",
        },
        {
            "name": "Wodify",
            "repo": "Wodify",
            "url": "https://github.com/jojseph/Wodify",
            "desc": "Kotlin-based Android app built with clean mobile architecture, responsive UI, and persistent session tracking.",
            "lang": "Kotlin",
            "tech": ["kotlin", "android"],
            "bg": BLUSH,
            "watermark": "kotlin",
        },
        {
            "name": "Market Intelligence Pro",
            "repo": "Market-Intelligence-Pro",
            "url": "https://github.com/jojseph/Market-Intelligence-Pro",
            "desc": "Python data pipeline for parsing, structuring, and surfacing actionable market intelligence signals at speed.",
            "lang": "Python",
            "tech": ["python", "git"],
            "bg": SAGE,
            "watermark": "python",
        },
        {
            "name": "BPNN",
            "repo": "BPNN",
            "url": "https://github.com/jojseph/BPNN",
            "desc": "Back-propagation neural network implemented from first principles in C# with zero external ML frameworks.",
            "lang": "C#",
            "tech": ["csharp", "dotnet"],
            "bg": BUTTER,
            "watermark": "dotnet",
        },
    ],
    # Kept empty per user request (no competitive programming platforms)
    "coding_platforms": [],
    "links": [
        {
            "id": "portfolio",
            "label": "Portfolio",
            "sub": "jojseph.dev",
            "url": "https://jojseph.dev",
            "icon": "portfolio",
            "accent": TANGERINE,
        },
        {
            "id": "github",
            "label": "GitHub",
            "sub": "@jojseph",
            "url": "https://github.com/jojseph",
            "icon": "github",
            "accent": BUTTER,
        },
        {
            "id": "linkedin",
            "label": "LinkedIn",
            "sub": "joseph-novabos",
            "url": "https://linkedin.com/in/joseph-novabos",
            "icon": "linkedin",
            "accent": SAGE,
        },
        {
            "id": "email",
            "label": "Email",
            "sub": "Get in touch",
            "url": "mailto:josephvictornovabos@gmail.com",
            "icon": "gmail",
            "accent": BLUSH,
        },
    ],
}


def esc(val: Any) -> str:
    """XML-escape text and attributes, ensuring every & is escaped."""
    return html.escape(str(val), quote=True)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02X}{g:02X}{b:02X}"


def darken_for_cream(hx: str, max_luma: float = 0.56) -> str:
    """Darken very light brand colors so icons stay crisp on cream 3D balls."""
    r, g, b = hex_to_rgb(hx)
    luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if luma <= max_luma:
        return f"#{hx.lstrip('#').upper()}"
    scale = max_luma / max(luma, 1e-6) * 0.86
    return rgb_to_hex(int(r * scale), int(g * scale), int(b * scale))


def sanitize_text(text: str, cmap: dict[int, str] | None = None) -> str:
    """Replace characters missing from the subset latin font with safe equivalents."""
    text = text.replace("→", "->")
    if cmap is None:
        return text
    out = []
    for ch in text:
        if ord(ch) in cmap or ch in ("\n", "\r", "\t"):
            out.append(ch)
        else:
            out.append("-")
    return "".join(out)


class FontManager:
    """Measures text widths from hmtx and subsets WOFF fonts per card."""

    def __init__(self) -> None:
        self.raw: dict[str, bytes] = {}
        self.meta: dict[str, tuple[str, int]] = {}
        self.cmaps: dict[str, dict[int, str]] = {}
        self.hmtx: dict[str, Any] = {}
        self.upm: dict[str, int] = {}

        for key, (family, weight, filename) in FONT_FILES.items():
            raw = (FONTS_DIR / filename).read_bytes()
            tt = TTFont(io.BytesIO(raw))
            self.raw[key] = raw
            self.meta[key] = (family, weight)
            self.cmaps[key] = tt.getBestCmap()
            self.hmtx[key] = tt["hmtx"]
            self.upm[key] = tt["head"].unitsPerEm

    def measure(self, text: str, font_key: str, size: float) -> float:
        cmap = self.cmaps[font_key]
        hmtx = self.hmtx[font_key]
        upm = self.upm[font_key]
        total = 0.0
        for ch in sanitize_text(text, cmap):
            gname = cmap.get(ord(ch)) or cmap.get(ord(" "))
            if gname and gname in hmtx.metrics:
                total += hmtx.metrics[gname][0]
            else:
                total += upm * 0.55
        return (total / upm) * size

    def wrap_text(self, text: str, font_key: str, size: float, max_width: float) -> list[str]:
        words = text.split()
        lines: list[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            if not cur or self.measure(cand, font_key, size) <= max_width:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def subset_css(self, usage: dict[str, set[str]]) -> str:
        rules: list[str] = []
        for font_key, chars in usage.items():
            if not chars:
                continue
            chars_clean = "".join(sorted(chars | {" "}))
            tt = TTFont(io.BytesIO(self.raw[font_key]))
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "liga"]
            sub = subset.Subsetter(options=opts)
            sub.populate(text=chars_clean)
            sub.subset(tt)
            buf = io.BytesIO()
            tt.flavor = "woff"
            tt.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            family, weight = self.meta[font_key]
            rules.append(
                f"@font-face {{\n"
                f"  font-family: '{family}';\n"
                f"  font-style: normal;\n"
                f"  font-weight: {weight};\n"
                f"  src: url('data:font/woff;base64,{b64}') format('woff');\n"
                f"}}"
            )
        return "\n".join(rules)


class CardBuilder:
    """Tracks character usage per card and builds valid escaped SVG documents."""

    def __init__(self, fonts: FontManager, width: int, height: int, title: str) -> None:
        self.fonts = fonts
        self.width = width
        self.height = height
        self.title = title
        self.usage: dict[str, set[str]] = {k: set() for k in FONT_FILES}
        self.defs: list[str] = []
        self.css: list[str] = []
        self.body: list[str] = []

    def text(
        self,
        x: float,
        y: float,
        content: str,
        font_key: str,
        size: float,
        fill: str = TEXT,
        anchor: str = "start",
        extra: str = "",
    ) -> str:
        clean = sanitize_text(content, self.fonts.cmaps[font_key])
        self.usage[font_key].update(clean)
        family, weight = self.fonts.meta[font_key]
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" '
            f'font-family="\'{family}\', sans-serif" font-weight="{weight}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>'
            f"{esc(clean)}</text>"
        )

    def register_chars(self, font_key: str, content: str) -> str:
        clean = sanitize_text(content, self.fonts.cmaps[font_key])
        self.usage[font_key].update(clean)
        return clean

    def build(self, include_frame: bool = True) -> str:
        font_css = self.fonts.subset_css(self.usage)
        reduced_css = (
            ".reduced-layer { display: none; opacity: 0; }\n"
            "@media (prefers-reduced-motion: reduce) {\n"
            "  *, *::before, *::after { animation: none !important; transition: none !important; }\n"
            "  .anim-layer { display: none !important; }\n"
            "  .reduced-layer { display: inline !important; opacity: 1 !important; }\n"
            "  .reveal-item { opacity: 1 !important; transform: none !important; }\n"
            "  .typing-dot-group { display: none !important; }\n"
            "}"
        )
        style_parts = [font_css]
        if not STATIC:
            style_parts.extend(self.css)
            style_parts.append(reduced_css)
        style_block = "<style>\n" + "\n".join(p for p in style_parts if p) + "\n</style>"
        defs_block = "<defs>\n" + "\n".join(self.defs) + "\n</defs>" if self.defs else ""
        frame = ""
        if include_frame:
            frame = (
                f'<rect x="0.75" y="0.75" width="{self.width - 1.5:.2f}" '
                f'height="{self.height - 1.5:.2f}" rx="18" fill="{BG}" '
                f'stroke="{BORDER}" stroke-width="1.5"/>'
            )
        svg = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" role="img" '
            f'aria-label="{esc(self.title)}">\n'
            f"{style_block}\n"
            f"{defs_block}\n"
            f"{frame}\n"
            + "\n".join(self.body)
            + "\n</svg>\n"
        )
        # Validate well-formed XML (catches unescaped '&' immediately)
        ET.fromstring(svg.encode("utf-8"))
        return svg


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
    req_headers = {"User-Agent": "jojseph-profile-renderer/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def http_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "jojseph-profile-renderer/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data and not data.get("data"):
        raise RuntimeError(str(data["errors"]))
    return data["data"]


def scrape_achievements(username: str) -> list[dict[str, Any]]:
    url = f"https://github.com/{username}?tab=achievements"
    html_text = http_get(url).decode("utf-8", "ignore")
    slugs = []
    seen = set()
    for m in re.finditer(r"achievement=([a-z0-9-]+)", html_text):
        slug = m.group(1)
        if slug in seen:
            continue
        seen.add(slug)
        snippet = html_text[m.start() : m.start() + 700]
        tm = re.search(r"achievement-tier-label[^>]*>\s*([^<\s]+)", snippet)
        tier = tm.group(1).strip() if tm else "x1"
        slugs.append({"slug": slug, "tier": tier})
    return slugs


def scrape_contributions_html(username: str) -> tuple[int, list[dict[str, Any]]]:
    url = f"https://github.com/users/{username}/contributions"
    html_text = http_get(url).decode("utf-8", "ignore")
    total_m = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", html_text)
    total = int(total_m.group(1).replace(",", "")) if total_m else 0

    tip_counts: dict[str, int] = {}
    for tm in re.finditer(
        r'<tool-tip[^>]+for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)</tool-tip>',
        html_text,
    ):
        cid, msg = tm.groups()
        cm = re.match(r"^\s*(\d+)\s+contribution", msg)
        tip_counts[cid] = int(cm.group(1)) if cm else 0

    days: list[dict[str, Any]] = []
    for dm in re.finditer(
        r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"[^>]*data-level="(\d)"',
        html_text,
    ):
        d_str, cid, lvl = dm.groups()
        cnt = tip_counts.get(cid, int(lvl) * 2)
        days.append({"date": d_str, "count": cnt, "level": int(lvl)})

    days.sort(key=lambda x: x["date"])
    if not total and days:
        total = sum(d["count"] for d in days)
    return total, days


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    if not days:
        return {
            "total": 0,
            "total_range": "No data",
            "current": 0,
            "current_range": "No active streak",
            "longest": 0,
            "longest_range": "No streak",
        }

    def fmt_date(s: str) -> str:
        d = dt.date.fromisoformat(s)
        return d.strftime("%b %d, %Y")

    def fmt_short(s: str) -> str:
        d = dt.date.fromisoformat(s)
        return d.strftime("%b %d")

    total = sum(d["count"] for d in days)
    total_range = f"{fmt_date(days[0]['date'])} - {fmt_date(days[-1]['date'])}"

    longest = 0
    longest_start = longest_end = days[0]["date"]
    cur = 0
    cur_start = days[0]["date"]
    for d in days:
        if d["count"] > 0:
            if cur == 0:
                cur_start = d["date"]
            cur += 1
            if cur > longest:
                longest = cur
                longest_start, longest_end = cur_start, d["date"]
        else:
            cur = 0

    # Current streak: walk backwards from today (allowing today=0 if yesterday>0)
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    curr_len = 0
    curr_end = days[idx]["date"] if idx >= 0 else days[-1]["date"]
    curr_start = curr_end
    while idx >= 0 and days[idx]["count"] > 0:
        curr_len += 1
        curr_start = days[idx]["date"]
        idx -= 1

    return {
        "total": total,
        "total_range": total_range,
        "current": curr_len,
        "current_range": (
            f"{fmt_short(curr_start)} - {fmt_short(curr_end)}" if curr_len > 0 else "Start today"
        ),
        "longest": longest,
        "longest_range": (
            f"{fmt_short(longest_start)} - {fmt_short(longest_end)}" if longest > 0 else "-"
        ),
    }


def make_avatar_assets(username: str) -> tuple[str, list[tuple[int, int, str]]]:
    """Fetch avatar PNG, make circular 184x184 PNG data URI and ~450 sampled tiles."""
    size = 184
    raw_img: Image.Image | None = None
    try:
        raw_bytes = http_get(f"https://avatars.githubusercontent.com/{username}?s=240")
        raw_img = Image.open(io.BytesIO(raw_bytes)).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    except Exception:
        # Procedural warm portrait gradient fallback if completely offline
        raw_img = Image.new("RGB", (size, size), (22, 24, 29))
        draw = ImageDraw.Draw(raw_img)
        for y in range(size):
            r = int(40 + 180 * (y / size))
            g = int(50 + 90 * math.sin(y / 30))
            b = int(60 + 40 * (1 - y / size))
            draw.line([(0, y), (size, y)], fill=(r, g, b))
        draw.ellipse([54, 42, 130, 118], fill=(255, 138, 61))
        draw.pieslice([32, 116, 152, 210], 180, 360, fill=(255, 212, 92))

    # Build circular RGBA PNG
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    rgba = raw_img.convert("RGBA")
    rgba.putalpha(mask)
    buf = io.BytesIO()
    rgba.save(buf, format="PNG", optimize=True)
    avatar_b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    # Sample ~450 tiles on a 24x24 grid masked to circle
    grid = 24
    step = size / grid
    tiles: list[tuple[int, int, str]] = []
    cx = cy = size / 2.0
    rad = size / 2.0 - 2.0
    for gy in range(grid):
        for gx in range(grid):
            px = (gx + 0.5) * step
            py = (gy + 0.5) * step
            if (px - cx) ** 2 + (py - cy) ** 2 <= rad ** 2:
                r, g, b = raw_img.getpixel((int(clamp(px, 0, size - 1)), int(clamp(py, 0, size - 1))))
                tiles.append((gx, gy, rgb_to_hex(r, g, b)))
    return avatar_b64, tiles


def build_sample_data(username: str) -> dict[str, Any]:
    today = dt.date.today()
    start = today - dt.timedelta(days=370)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    rng = random.Random(42)
    days = []
    cur = start
    while cur <= today:
        lvl = 0 if rng.random() < 0.48 else rng.choices([1, 2, 3, 4], weights=[40, 30, 20, 10])[0]
        cnt = {0: 0, 1: 2, 2: 5, 3: 9, 4: 14}[lvl]
        days.append({"date": cur.isoformat(), "count": cnt, "level": lvl})
        cur += dt.timedelta(days=1)

    return {
        "source": "sample",
        "username": username,
        "followers": 17,
        "repos": 15,
        "stars": 5,
        "commits": 380,
        "prs": 18,
        "issues": 12,
        "contributed_to": 4,
        "years": 2,
        "created_at": "2024-09-01T04:19:44Z",
        "total_contributions": sum(d["count"] for d in days),
        "days": days,
        "languages": [
            ("C#", 420000),
            ("Python", 295000),
            ("Kotlin", 210000),
            ("TypeScript", 165000),
            ("Java", 120000),
            ("Dart", 68000),
        ],
        "achievements": [
            {"slug": "pull-shark", "tier": "x2"},
            {"slug": "quickdraw", "tier": "x1"},
            {"slug": "yolo", "tier": "x1"},
        ],
    }


def fetch_github_data(username: str) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        try:
            query = """
            query($login: String!) {
              user(login: $login) {
                createdAt
                followers { totalCount }
                repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
                  totalCount
                  nodes {
                    stargazerCount
                    languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                      edges { size node { name } }
                    }
                  }
                }
                repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST]) {
                  totalCount
                }
                pullRequests { totalCount }
                issues { totalCount }
                contributionsCollection {
                  totalCommitContributions
                  restrictedContributionsCount
                  contributionCalendar {
                    totalContributions
                    weeks {
                      contributionDays {
                        date
                        contributionCount
                        contributionLevel
                      }
                    }
                  }
                }
              }
            }
            """
            gdata = http_graphql(query, {"login": username}, token)["user"]
            lang_bytes: dict[str, int] = {}
            stars = 0
            for repo in gdata["repositories"]["nodes"]:
                stars += repo["stargazerCount"]
                for edge in repo["languages"]["edges"]:
                    lname = edge["node"]["name"]
                    lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]

            lvl_map = {
                "NONE": 0,
                "FIRST_QUARTILE": 1,
                "SECOND_QUARTILE": 2,
                "THIRD_QUARTILE": 3,
                "FOURTH_QUARTILE": 4,
            }
            days = []
            for wk in gdata["contributionsCollection"]["contributionCalendar"]["weeks"]:
                for d in wk["contributionDays"]:
                    days.append({
                        "date": d["date"],
                        "count": d["contributionCount"],
                        "level": lvl_map.get(d["contributionLevel"], 0),
                    })

            created = dt.datetime.fromisoformat(gdata["createdAt"].replace("Z", "+00:00"))
            years = max(1, round((dt.datetime.now(dt.timezone.utc) - created).days / 365.25))
            cc = gdata["contributionsCollection"]
            commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
            try:
                achievements = scrape_achievements(username)
            except Exception:
                achievements = []

            return {
                "source": "graphql",
                "username": username,
                "followers": gdata["followers"]["totalCount"],
                "repos": gdata["repositories"]["totalCount"],
                "stars": stars,
                "commits": commits,
                "prs": gdata["pullRequests"]["totalCount"],
                "issues": gdata["issues"]["totalCount"],
                "contributed_to": gdata["repositoriesContributedTo"]["totalCount"],
                "years": years,
                "created_at": gdata["createdAt"],
                "total_contributions": cc["contributionCalendar"]["totalContributions"],
                "days": days,
                "languages": sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:6],
                "achievements": achievements,
            }
        except Exception as exc:
            print(f"[warn] GraphQL failed ({exc}); falling back to public REST/HTML.")

    # Public REST + HTML fallback (works locally without GITHUB_TOKEN)
    try:
        user = json.loads(http_get(f"https://api.github.com/users/{username}").decode("utf-8"))
        repos = json.loads(http_get(f"https://api.github.com/users/{username}/repos?per_page=100").decode("utf-8"))
        total_contribs, days = scrape_contributions_html(username)
        achievements = scrape_achievements(username)

        lang_bytes: dict[str, int] = {}
        for r in repos:
            if r.get("fork"):
                continue
            try:
                langs = json.loads(http_get(r["languages_url"]).decode("utf-8"))
                for lname, b in langs.items():
                    lang_bytes[lname] = lang_bytes.get(lname, 0) + b
            except Exception:
                lname = r.get("language")
                if lname:
                    lang_bytes[lname] = lang_bytes.get(lname, 0) + max(1000, r.get("size", 10) * 100)

        prs = 0
        issues = 0
        try:
            prs = json.loads(
                http_get(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=1").decode("utf-8")
            ).get("total_count", 0)
            issues = json.loads(
                http_get(f"https://api.github.com/search/issues?q=author:{username}+type:issue&per_page=1").decode("utf-8")
            ).get("total_count", 0)
        except Exception:
            pass

        created = dt.datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))
        years = max(1, round((dt.datetime.now(dt.timezone.utc) - created).days / 365.25))
        stars = sum(r.get("stargazers_count", 0) for r in repos)
        commits_est = max(0, total_contribs - prs - issues)

        return {
            "source": "public-rest",
            "username": username,
            "followers": user.get("followers", 0),
            "repos": user.get("public_repos", len(repos)),
            "stars": stars,
            "commits": commits_est,
            "prs": prs,
            "issues": issues,
            "contributed_to": max(1, len([r for r in repos if r.get("fork")])),
            "years": years,
            "created_at": user["created_at"],
            "total_contributions": total_contribs,
            "days": days,
            "languages": sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:6],
            "achievements": achievements,
        }
    except Exception as exc:
        print(f"[warn] Public fetch failed ({exc}); using sample data.")
        return build_sample_data(username)


def icon_path_el(icons: dict[str, Any], slug: str, size: float, fill: str, x: float = 0, y: float = 0, opacity: float = 1.0) -> str:
    ic = icons[slug]
    s = size / 24.0
    op = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
    return (
        f'<g transform="translate({x:.2f},{y:.2f}) scale({s:.4f})"{op}>'
        f'<path d="{esc(ic["path"])}" fill="{fill}"/></g>'
    )


def build_weeks_53x7(days: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Arrange days into 53 Sunday..Saturday columns."""
    by_date = {d["date"]: d for d in days}
    end_date = dt.date.fromisoformat(days[-1]["date"]) if days else dt.date.today()
    # Sunday of the last column's week
    last_sun = end_date - dt.timedelta(days=(end_date.weekday() + 1) % 7)
    first_sun = last_sun - dt.timedelta(weeks=52)

    max_count = max((d["count"] for d in days), default=1) or 1
    weeks: list[list[dict[str, Any]]] = []
    for w in range(53):
        col: list[dict[str, Any]] = []
        for dow in range(7):
            d = first_sun + dt.timedelta(weeks=w, days=dow)
            ds = d.isoformat()
            info = by_date.get(ds)
            cnt = info["count"] if info else 0
            lvl = info["level"] if info else 0
            if cnt > 0 and cnt >= max(6, int(max_count * 0.78)):
                heat_idx = 5
            else:
                heat_idx = min(4, lvl)
            col.append({
                "date": ds,
                "count": cnt,
                "level": lvl,
                "heat_idx": heat_idx,
                "is_future": d > end_date,
                "is_today": d == end_date,
            })
        weeks.append(col)
    return weeks


# ---------------------------------------------------------------------------
# Card 1: Header (1280 x 430)
# ---------------------------------------------------------------------------
def render_header(
    fonts: FontManager,
    icons: dict[str, Any],
    data: dict[str, Any],
    avatar_b64: str,
    tiles: list[tuple[int, int, str]],
) -> str:
    w, h = 1280, 430
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} GitHub Header")
    cx, cy = 220, 215

    # Subtle ambient radial glow behind avatar
    cb.defs.append(
        '<radialGradient id="hdrGlow" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#FF8A3D" stop-opacity="0.18"/>'
        '<stop offset="60%" stop-color="#FFD45C" stop-opacity="0.06"/>'
        '<stop offset="100%" stop-color="#0F1012" stop-opacity="0"/>'
        "</radialGradient>"
        '<linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{TANGERINE}"/>'
        f'<stop offset="50%" stop-color="{BUTTER}"/>'
        f'<stop offset="100%" stop-color="{SAGE}"/>'
        "</linearGradient>"
        f'<clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="90"/></clipPath>'
        f'<clipPath id="scanClip"><circle cx="{cx}" cy="{cy}" r="90"/></clipPath>'
    )

    cb.body.append(f'<circle cx="{cx}" cy="{cy}" r="195" fill="url(#hdrGlow)"/>')

    # 52 weekly radial bars
    weeks = build_weeks_53x7(data["days"])[-52:]
    week_sums = [sum(cell["count"] for cell in col) for col in weeks]
    max_wk = max(week_sums) or 1
    bars_svg = []
    for i, wk_sum in enumerate(week_sums):
        angle_deg = (i / 52.0) * 360.0 - 90.0
        ang = math.radians(angle_deg)
        ratio = wk_sum / max_wk
        length = 9.0 + ratio * 26.0
        r0 = 113.0
        r1 = r0 + length
        x0, y0 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        if wk_sum == 0:
            col = HEAT[0]
        elif ratio < 0.25:
            col = HEAT[1]
        elif ratio < 0.50:
            col = HEAT[2]
        elif ratio < 0.72:
            col = HEAT[3]
        elif ratio < 0.90:
            col = HEAT[4]
        else:
            col = HEAT[5]
        bars_svg.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{col}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    cb.body.append("<g>\n" + "\n".join(bars_svg) + "\n</g>")

    # Dashed orbit circle + 8 orbiting logos
    orbit_r = 166
    cb.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" '
        f'stroke="#2B2F36" stroke-width="1.3" stroke-dasharray="4 6"/>'
    )
    orbit_logos = PROFILE["header_orbit_icons"]
    orbit_items = []
    for idx, slug in enumerate(orbit_logos):
        ang = math.radians(idx * (360.0 / len(orbit_logos)) - 90.0)
        lx = cx + orbit_r * math.cos(ang)
        ly = cy + orbit_r * math.sin(ang)
        brand_col = darken_for_cream(icons[slug]["hex"], 0.78)
        # Keep icons bright on dark badge: brighten very dark ones
        if icons[slug]["hex"].upper() in ("000000", "181717"):
            brand_col = TEXT
        else:
            brand_col = "#" + icons[slug]["hex"]
        counter_rot = (
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {lx:.1f} {ly:.1f}" to="-360 {lx:.1f} {ly:.1f}" dur="36s" repeatCount="indefinite"/>'
            if not STATIC
            else ""
        )
        orbit_items.append(
            f'<g><circle cx="{lx:.1f}" cy="{ly:.1f}" r="17" fill="#15171C" stroke="#2D3139" stroke-width="1.2"/>'
            f'<g>{icon_path_el(icons, slug, 17, brand_col, lx - 8.5, ly - 8.5)}{counter_rot}</g></g>'
        )
    orbit_anim = (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="36s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(f'<g class="anim-layer">{"".join(orbit_items)}{orbit_anim}</g>')
    if not STATIC:
        static_orbit = []
        for idx, slug in enumerate(orbit_logos):
            ang = math.radians(idx * (360.0 / len(orbit_logos)) - 90.0)
            lx = cx + orbit_r * math.cos(ang)
            ly = cy + orbit_r * math.sin(ang)
            brand_col = TEXT if icons[slug]["hex"].upper() in ("000000", "181717") else "#" + icons[slug]["hex"]
            static_orbit.append(
                f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="17" fill="#15171C" stroke="#2D3139" stroke-width="1.2"/>'
                f'{icon_path_el(icons, slug, 17, brand_col, lx - 8.5, ly - 8.5)}'
            )
        cb.body.append(f'<g class="reduced-layer">{"".join(static_orbit)}</g>')

    # Spinning tangerine-butter-sage ring
    ring_anim = (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="8s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="100" fill="none" stroke="url(#ringGrad)" stroke-width="5">'
        f"{ring_anim}</circle>"
    )

    # Avatar tiles (~450) + photo cross-fade + light scan sweep (14s loop)
    av_x0, av_y0 = cx - 92, cy - 92
    if STATIC:
        cb.body.append(
            f'<image href="{avatar_b64}" x="{av_x0}" y="{av_y0}" width="184" height="184" clip-path="url(#avClip)"/>'
        )
    else:
        rng = random.Random(2026)
        tile_step = 184.0 / 24.0
        tile_rects = []
        for idx, (gx, gy, hex_col) in enumerate(tiles):
            tx = av_x0 + gx * tile_step
            ty = av_y0 + gy * tile_step
            dx = rng.randint(-125, 125)
            dy = rng.randint(-115, 115)
            rot = rng.randint(-160, 160)
            delay = ((gx + gy) / 48.0) * 1.1
            tile_rects.append(
                f'<rect class="av-tile" x="{tx:.1f}" y="{ty:.1f}" '
                f'width="{tile_step + 0.5:.1f}" height="{tile_step + 0.5:.1f}" rx="1.4" '
                f'fill="{hex_col}" style="--dx:{dx}px;--dy:{dy}px;--r:{rot}deg;'
                f'animation-delay:{delay:.2f}s"/>'
            )
        cb.css.append(
            """
            .av-tile {
              transform-box: fill-box;
              transform-origin: center;
              animation: tileCycle 14s cubic-bezier(.22,.8,.28,1) infinite;
            }
            @keyframes tileCycle {
              0% { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35); opacity: 0; }
              11% { transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }
              24% { transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }
              30% { opacity: 0; }
              74% { opacity: 0; transform: translate(0px, 0px) rotate(0deg) scale(1); }
              80% { opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }
              95% { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35); opacity: 0; }
              100% { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35); opacity: 0; }
            }
            .av-photo {
              animation: photoCycle 14s ease-in-out infinite;
            }
            @keyframes photoCycle {
              0%, 19% { opacity: 0; }
              28%, 74% { opacity: 1; }
              83%, 100% { opacity: 0; }
            }
            .av-scan {
              opacity: 0;
              animation: scanSweep 14s ease-in-out both infinite;
            }
            @keyframes scanSweep {
              0%, 31% { transform: translateX(-210px) skewX(-22deg); opacity: 0; }
              36% { opacity: 0.55; }
              47% { transform: translateX(220px) skewX(-22deg); opacity: 0; }
              100% { transform: translateX(220px) skewX(-22deg); opacity: 0; }
            }
            """
        )
        cb.body.append(f'<g class="anim-layer">{"".join(tile_rects)}</g>')
        cb.body.append(
            f'<image class="av-photo reveal-item" href="{avatar_b64}" x="{av_x0}" y="{av_y0}" '
            f'width="184" height="184" clip-path="url(#avClip)"/>'
        )
        cb.body.append(
            f'<g class="anim-layer" clip-path="url(#scanClip)">'
            f'<rect class="av-scan" x="{cx - 30}" y="{cy - 105}" width="46" height="210" '
            f'fill="{BUTTER}" opacity="0"/>'
            f"</g>"
        )

    # Small status bubble
    status_txt = PROFILE["status"]
    st_w = fonts.measure(status_txt, "mono-400", 12) + 34
    st_x, st_y = cx - st_w / 2.0, cy + 92
    cb.body.append(
        f'<rect x="{st_x:.1f}" y="{st_y:.1f}" width="{st_w:.1f}" height="28" rx="14" '
        f'fill="#16191F" stroke="{BORDER}" stroke-width="1.2"/>'
    )
    dot_pulse = (
        '<animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(f'<circle cx="{st_x + 15:.1f}" cy="{st_y + 14:.1f}" r="4.2" fill="{SAGE}">{dot_pulse}</circle>')
    cb.body.append(cb.text(st_x + 25, st_y + 18, status_txt, "mono-400", 12, TEXT))

    # Right column
    rx = 448
    # Prompt line
    prompt_str = "~/github $ whoami"
    cb.body.append(cb.text(rx, 64, "~/github", "mono-400", 15, SAGE))
    w_gh = fonts.measure("~/github ", "mono-400", 15)
    cb.body.append(cb.text(rx + w_gh, 64, "$ whoami", "mono-400", 15, MUTED))

    # Name in Bricolage 800 at 70px
    cb.body.append(cb.text(rx, 136, PROFILE["name"], "bricolage-800", 70, TEXT))

    # Monospace typewriter cycling 4 roles with tangerine block cursor (16s loop)
    roles = PROFILE["roles"]
    type_y = 178
    if STATIC:
        r0 = roles[0]
        rw = fonts.measure(r0, "mono-400", 17)
        cb.body.append(cb.text(rx, type_y, r0, "mono-400", 17, BUTTER))
        cb.body.append(f'<rect x="{rx + rw + 4:.1f}" y="{type_y - 14}" width="10" height="18" rx="2" fill="{TANGERINE}"/>')
    else:
        role_layers = []
        for idx, role in enumerate(roles):
            n_chars = len(role)
            rw = fonts.measure(role, "mono-400", 17)
            cid = f"roleClip{idx}"
            cb.defs.append(
                f'<clipPath id="{cid}"><rect class="role-clip-{idx}" x="{rx}" y="{type_y - 20}" '
                f'width="0" height="28"/></clipPath>'
            )
            if idx == 0:
                cur_kf = f"""
                  0% {{ opacity: 1; transform: translateX(0px); }}
                  8%, 21% {{ opacity: 1; transform: translateX({rw + 4:.1f}px); }}
                  24.4% {{ opacity: 1; transform: translateX(0px); }}
                  24.6%, 100% {{ opacity: 0; transform: translateX(0px); }}
                """
            else:
                cur_kf = f"""
                  0%, {idx * 25 - 0.2:.2f}% {{ opacity: 0; transform: translateX(0px); }}
                  {idx * 25}% {{ opacity: 1; transform: translateX(0px); }}
                  {idx * 25 + 8}%, {idx * 25 + 21}% {{ opacity: 1; transform: translateX({rw + 4:.1f}px); }}
                  {idx * 25 + 24.4}% {{ opacity: 1; transform: translateX(0px); }}
                  {idx * 25 + 24.6}%, 100% {{ opacity: 0; transform: translateX(0px); }}
                """
            cb.css.append(
                f"""
                .role-clip-{idx} {{
                  animation: roleW{idx} 16s steps({n_chars}, end) -1.2s infinite;
                }}
                @keyframes roleW{idx} {{
                  {idx * 25}%, {idx * 25 + 1.5}% {{ width: 0px; }}
                  {idx * 25 + 8}%, {idx * 25 + 21}% {{ width: {rw + 2:.1f}px; }}
                  {idx * 25 + 24.5}%, 100% {{ width: 0px; }}
                }}
                .role-cur-{idx} {{
                  opacity: 0;
                  animation: roleC{idx} 16s steps({n_chars}, end) -1.2s infinite;
                }}
                @keyframes roleC{idx} {{
                  {cur_kf}
                }}
                """
            )
            role_layers.append(
                f'<g clip-path="url(#{cid})">{cb.text(rx, type_y, role, "mono-400", 17, BUTTER)}</g>'
                f'<rect class="role-cur-{idx}" x="{rx}" y="{type_y - 14}" width="10" height="18" rx="2" fill="{TANGERINE}"/>'
            )
        cb.body.append(f'<g class="anim-layer">{"".join(role_layers)}</g>')
        r0_w = fonts.measure(roles[0], "mono-400", 17)
        cb.body.append(
            f'<g class="reduced-layer">{cb.text(rx, type_y, roles[0], "mono-400", 17, BUTTER)}'
            f'<rect x="{rx + r0_w + 4:.1f}" y="{type_y - 14}" width="10" height="18" rx="2" fill="{TANGERINE}"/></g>'
        )

    # Info lines with small drawn icons (no college line)
    info_rows = [
        (
            TANGERINE,
            # Map pin icon
            '<path d="M8 1.5a4.5 4.5 0 0 0-4.5 4.5c0 3.4 4.5 8.5 4.5 8.5s4.5-5.1 4.5-8.5A4.5 4.5 0 0 0 8 1.5zm0 6.2a1.7 1.7 0 1 1 0-3.4 1.7 1.7 0 0 1 0 3.4z" fill="none" stroke="currentColor" stroke-width="1.4"/>',
            f"{PROFILE['location']}  ·  {PROFILE['website']}",
        ),
        (
            BUTTER,
            # Code brackets icon
            '<path d="M5.5 4.5L2 8l3.5 3.5M10.5 4.5L14 8l-3.5 3.5M9 3l-2 10" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
            PROFILE["building_line"],
        ),
        (
            SAGE,
            # Spark / layers icon
            '<path d="M8 2l5.5 3-5.5 3L2.5 5 8 2zm-5.5 6L8 11l5.5-3M2.5 11L8 14l5.5-3" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
            PROFILE["learning_line"],
        ),
    ]
    for i, (col, icon_svg, txt) in enumerate(info_rows):
        iy = 222 + i * 31
        cb.body.append(
            f'<g transform="translate({rx},{iy - 13})" color="{col}">{icon_svg}</g>'
        )
        cb.body.append(cb.text(rx + 26, iy, txt, "bricolage-500", 15, TEXT if i == 0 else MUTED))

    # 4 Stat pills along bottom right
    stat_pills = [
        ("FOLLOWERS", str(data["followers"]), BLUSH),
        ("TOTAL STARS", str(data["stars"]), BUTTER),
        ("PUBLIC REPOS", str(data["repos"]), SAGE),
        ("YEARLY CONTRIBS", f"{data['total_contributions']:,}", TANGERINE),
    ]
    px = rx
    py = 330
    pill_w = 186
    gap = 12
    for label, val, acc in stat_pills:
        cb.body.append(
            f'<rect x="{px}" y="{py}" width="{pill_w}" height="62" rx="12" '
            f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
        )
        cb.body.append(f'<circle cx="{px + 16}" cy="{py + 21}" r="4" fill="{acc}"/>')
        cb.body.append(cb.text(px + 26, py + 25, label, "mono-400", 10.5, MUTED))
        cb.body.append(cb.text(px + 16, py + 50, val, "bricolage-800", 22, TEXT))
        px += pill_w + gap

    return cb.build()


# ---------------------------------------------------------------------------
# Card 2: About as a Chat App (1280 x 560)
# ---------------------------------------------------------------------------
def render_about(fonts: FontManager, data: dict[str, Any], avatar_b64: str) -> str:
    w, h = 1280, 560
    cb = CardBuilder(fonts, w, h, f"About {PROFILE['name']} Chat")
    cb.defs.append('<clipPath id="miniAv"><circle cx="48" cy="34" r="19"/></clipPath>')

    # Header bar
    cb.body.append(
        f'<path d="M18,1 H1262 A17,17 0 0 1 1279,18 V68 H1 V18 A17,17 0 0 1 18,1 Z" fill="#15171C"/>'
        f'<line x1="1" y1="68" x2="1279" y2="68" stroke="{BORDER}" stroke-width="1.2"/>'
    )
    cb.body.append(f'<image href="{avatar_b64}" x="29" y="15" width="38" height="38" clip-path="url(#miniAv)"/>')
    cb.body.append(f'<circle cx="62" cy="47" r="6" fill="#15171C"/>')
    online_pulse = (
        '<animate attributeName="r" values="4.2;5.3;4.2" dur="2.4s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(f'<circle cx="62" cy="47" r="4.2" fill="{SAGE}">{online_pulse}</circle>')
    cb.body.append(cb.text(80, 31, PROFILE["full_name"], "bricolage-700", 17, TEXT))
    cb.body.append(cb.text(80, 51, "online · usually replies in a commit", "mono-400", 12, SAGE))

    badge_txt = f"{PROFILE['location']} · UTC+8"
    bw = fonts.measure(badge_txt, "mono-400", 11.5) + 24
    cb.body.append(
        f'<rect x="{w - 28 - bw:.1f}" y="20" width="{bw:.1f}" height="28" rx="14" '
        f'fill="#1C1F26" stroke="{BORDER}" stroke-width="1"/>'
    )
    cb.body.append(cb.text(w - 28 - bw + 12, 38, badge_txt, "mono-400", 11.5, MUTED))

    # 8 alternating bubbles
    msgs = PROFILE["about_chat"]
    y_cursor = 88
    loop_dur = 22.0
    slot = 1.9  # 8 * 1.9 = 15.2s reveal, holds until 20.5s, fades 20.5..22s

    for idx, (msg, is_me) in enumerate(msgs):
        max_tw = 760
        lines = fonts.wrap_text(msg, "bricolage-500", 14.5, max_tw)
        text_w = max(fonts.measure(ln, "bricolage-500", 14.5) for ln in lines)
        box_w = max(140.0, text_w + 34)
        box_h = 20 + len(lines) * 20
        bx = (w - 36 - box_w) if is_me else 36.0
        fill_col = TANGERINE if is_me else "#1B1E24"
        stroke_col = TANGERINE if is_me else BORDER
        ink_col = "#0F1012" if is_me else TEXT

        # Typing indicator pill (appears right before this bubble)
        if not STATIC:
            t_start = (idx * slot) / loop_dur
            t_end = (idx * slot + 0.72) / loop_dur
            b_in = (idx * slot + 0.78) / loop_dur
            b_settle = (idx * slot + 1.05) / loop_dur
            tx = (w - 36 - 68) if is_me else 36.0
            cb.css.append(
                f"""
                .typ-{idx} {{
                  animation: typShow{idx} {loop_dur}s linear -14s infinite;
                }}
                @keyframes typShow{idx} {{
                  0%, {t_start * 100:.2f}% {{ opacity: 0; }}
                  {(t_start + 0.005) * 100:.2f}%, {t_end * 100:.2f}% {{ opacity: 1; }}
                  {(t_end + 0.006) * 100:.2f}%, 100% {{ opacity: 0; }}
                }}
                .bub-{idx} {{
                  animation: bubShow{idx} {loop_dur}s ease-out -14s infinite;
                }}
                @keyframes bubShow{idx} {{
                  0%, {b_in * 100:.2f}% {{ opacity: 0; transform: translateY(8px); }}
                  {b_settle * 100:.2f}%, 91% {{ opacity: 1; transform: translateY(0px); }}
                  96%, 100% {{ opacity: 0; transform: translateY(0px); }}
                }}
                """
            )
            dots = []
            dot_col = "#0F1012" if is_me else MUTED
            for d_i in range(3):
                dx = tx + 18 + d_i * 15
                dy = y_cursor + 18
                dots.append(
                    f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.6" fill="{dot_col}">'
                    f'<animate attributeName="cy" values="{dy:.1f};{dy - 5:.1f};{dy:.1f}" '
                    f'begin="{d_i * 0.14:.2f}s" dur="0.7s" repeatCount="indefinite"/>'
                    f"</circle>"
                )
            cb.body.append(
                f'<g class="typ-{idx} typing-dot-group">'
                f'<rect x="{tx:.1f}" y="{y_cursor:.1f}" width="66" height="34" rx="17" '
                f'fill="{fill_col}" stroke="{stroke_col}" stroke-width="1"/>'
                f'{"".join(dots)}</g>'
            )

        bub_cls = f' class="bub-{idx} reveal-item"' if not STATIC else ""
        text_els = []
        for l_i, ln in enumerate(lines):
            text_els.append(cb.text(bx + 17, y_cursor + 24 + l_i * 20, ln, "bricolage-500", 14.5, ink_col))
        cb.body.append(
            f"<g{bub_cls}>"
            f'<rect x="{bx:.1f}" y="{y_cursor:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" rx="15" '
            f'fill="{fill_col}" stroke="{stroke_col}" stroke-width="1"/>'
            f'{"".join(text_els)}</g>'
        )
        y_cursor += box_h + 12

    return cb.build()


# ---------------------------------------------------------------------------
# Card 3: Tech Stack — 3 Tilted 3D Rings (1280 x 470)
# ---------------------------------------------------------------------------
def render_tech_stack(fonts: FontManager, icons: dict[str, Any]) -> str:
    w, h = 1280, 470
    cb = CardBuilder(fonts, w, h, "Tech Stack 3D Rings")

    cb.defs.append(
        '<radialGradient id="creamBall" cx="34%" cy="28%" r="68%">'
        '<stop offset="0%" stop-color="#FFFFFF"/>'
        '<stop offset="52%" stop-color="#EDE6DA"/>'
        '<stop offset="88%" stop-color="#C9C0B2"/>'
        '<stop offset="100%" stop-color="#B7AD9E"/>'
        "</radialGradient>"
        '<filter id="ballShadow" x="-30%" y="-30%" width="160%" height="160%">'
        '<feDropShadow dx="0" dy="6" stdDeviation="5" flood-color="#000000" flood-opacity="0.55"/>'
        "</filter>"
    )

    cb.body.append(cb.text(36, 44, "TECH STACK", "mono-400", 12, MUTED))
    cb.body.append(cb.text(36, 74, "Tools & Technologies", "bricolage-800", 28, TEXT))
    cb.body.append(
        cb.text(w - 36, 70, "3D tilted orbits · 21 core tools", "mono-400", 12, MUTED, anchor="end")
    )

    ring_centers = [232, 640, 1048]
    cy = 276.0
    rx, ry = 152.0, 56.0
    steps = 48

    for r_idx, ring in enumerate(PROFILE["tech_rings"]):
        cx = float(ring_centers[r_idx])
        tilt = math.radians(ring["tilt"])
        title_col = ring["color"]

        # Ring title above each ring
        cb.body.append(cb.text(cx, 134, ring["title"], "mono-400", 13, title_col, anchor="middle"))

        # Soft core glow in ring center
        cb.defs.append(
            f'<radialGradient id="ringCore{r_idx}" cx="50%" cy="50%" r="50%">'
            f'<stop offset="0%" stop-color="{title_col}" stop-opacity="0.22"/>'
            f'<stop offset="100%" stop-color="{BG}" stop-opacity="0"/>'
            f"</radialGradient>"
        )
        cb.body.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="96" fill="url(#ringCore{r_idx})"/>')

        tools = ring["tools"]
        n_tools = len(tools)
        dur = ring["dur"]
        direction = ring["dir"]

        def orbit_point(theta: float) -> tuple[float, float, float]:
            lx = rx * math.cos(theta)
            ly = ry * math.sin(theta)
            px = cx + lx * math.cos(tilt) - ly * math.sin(tilt)
            py = cy + lx * math.sin(tilt) + ly * math.cos(tilt)
            z = math.sin(theta)  # -1 (back) to +1 (front)
            return px, py, z

        def make_ball_svg(slug: str, scale: float = 1.0, extra_op: float = 1.0) -> str:
            ic = icons[slug]
            icon_col = darken_for_cream(ic["hex"], 0.56)
            return (
                f'<g transform="scale({scale:.3f})" opacity="{extra_op:.2f}">'
                f'<circle cx="0" cy="0" r="22" fill="url(#creamBall)" stroke="#9A9081" stroke-width="0.9" filter="url(#ballShadow)"/>'
                f'<ellipse cx="-7" cy="-9" rx="7" ry="4" transform="rotate(-24 -7 -9)" fill="#FFFFFF" opacity="0.65"/>'
                f'{icon_path_el(icons, slug, 23, icon_col, -11.5, -11.5)}'
                f"</g>"
            )

        back_balls = []
        front_balls = []
        static_back = []
        static_front = []

        key_times = ";".join(f"{k / steps:.4f}" for k in range(steps + 1))
        for i, slug in enumerate(tools):
            theta0 = (2.0 * math.pi * i) / n_tools
            px0, py0, z0 = orbit_point(theta0)
            s0 = 0.70 + 0.42 * ((z0 + 1.0) * 0.5)
            if z0 <= 0:
                static_back.append(f'<g transform="translate({px0:.1f},{py0:.1f})">{make_ball_svg(slug, s0, 0.72)}</g>')
            else:
                static_front.append(f'<g transform="translate({px0:.1f},{py0:.1f})">{make_ball_svg(slug, s0, 1.0)}</g>')

            if STATIC:
                continue

            trans_vals = []
            scale_vals = []
            back_op = []
            front_op = []
            for k in range(steps + 1):
                th = theta0 + direction * (2.0 * math.pi * k / steps)
                px, py, z = orbit_point(th)
                sc = 0.70 + 0.42 * ((z + 1.0) * 0.5)
                trans_vals.append(f"{px:.1f} {py:.1f}")
                scale_vals.append(f"{sc:.3f}")
                if z <= 0:
                    back_op.append(f"{0.58 + 0.28 * ((z + 1.0) * 0.5):.2f}")
                    front_op.append("0")
                else:
                    back_op.append("0")
                    front_op.append(f"{0.86 + 0.14 * ((z + 1.0) * 0.5):.2f}")

            t_str = ";".join(trans_vals)
            s_str = ";".join(scale_vals)
            b_str = ";".join(back_op)
            f_str = ";".join(front_op)

            back_balls.append(
                f'<g><animateTransform attributeName="transform" type="translate" values="{t_str}" '
                f'keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<g><animateTransform attributeName="transform" type="scale" values="{s_str}" '
                f'keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<g><animate attributeName="opacity" values="{b_str}" keyTimes="{key_times}" '
                f'calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
                f'{make_ball_svg(slug)}</g></g></g>'
            )
            front_balls.append(
                f'<g><animateTransform attributeName="transform" type="translate" values="{t_str}" '
                f'keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<g><animateTransform attributeName="transform" type="scale" values="{s_str}" '
                f'keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<g><animate attributeName="opacity" values="{f_str}" keyTimes="{key_times}" '
                f'calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
                f'{make_ball_svg(slug)}</g></g></g>'
            )

        # Back half of ellipse, back balls, front half of ellipse, front balls
        back_arc = (
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'transform="rotate({ring["tilt"]:.1f} {cx:.1f} {cy:.1f})" '
            f'fill="none" stroke="{title_col}" stroke-opacity="0.22" stroke-width="1.5" stroke-dasharray="5 5"/>'
        )
        # Central tilted disk / ring label
        center_hub = (
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="42" ry="16" '
            f'transform="rotate({ring["tilt"]:.1f} {cx:.1f} {cy:.1f})" '
            f'fill="#16191F" stroke="{title_col}" stroke-opacity="0.55" stroke-width="1.5"/>'
            + cb.text(cx, cy + 4, f"{n_tools} tools", "mono-400", 11, title_col, anchor="middle")
        )

        if STATIC:
            cb.body.append(back_arc + "".join(static_back) + center_hub + "".join(static_front))
        else:
            cb.body.append(back_arc)
            cb.body.append(f'<g class="anim-layer">{"".join(back_balls)}</g>')
            cb.body.append(f'<g class="reduced-layer">{"".join(static_back)}</g>')
            cb.body.append(center_hub)
            cb.body.append(f'<g class="anim-layer">{"".join(front_balls)}</g>')
            cb.body.append(f'<g class="reduced-layer">{"".join(static_front)}</g>')

        # Clean pill legend under each ring so every tool name is also readable
        labels_str = " · ".join(icons[s]["title"] for s in tools)
        wrapped = fonts.wrap_text(labels_str, "mono-400", 10.5, 345)
        for li, ln in enumerate(wrapped[:2]):
            cb.body.append(cb.text(cx, 396 + li * 16, ln, "mono-400", 10.5, MUTED, anchor="middle"))

    return cb.build()


# ---------------------------------------------------------------------------
# Card 4a: GitHub Stats (630 x 390)
# ---------------------------------------------------------------------------
def compute_rank(data: dict[str, Any]) -> tuple[str, float]:
    score = (
        min(45.0, math.log10(data["commits"] + 1) * 14.0)
        + min(20.0, math.log10(data["prs"] + 1) * 11.0)
        + min(15.0, math.log10(data["stars"] + 1) * 9.0)
        + min(12.0, math.log10(data["followers"] + 1) * 7.5)
        + min(8.0, math.log10(data["repos"] + 1) * 5.0)
    )
    if score >= 85:
        return "S", score
    if score >= 72:
        return "A+", score
    if score >= 58:
        return "A", score
    if score >= 45:
        return "A-", score
    if score >= 32:
        return "B+", score
    return "B", score


def render_stats(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 630, 390
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} GitHub Stats")

    cb.defs.append(
        '<linearGradient id="coinGold" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#FFF0A8"/>'
        '<stop offset="45%" stop-color="#FFD45C"/>'
        '<stop offset="85%" stop-color="#E59A28"/>'
        '<stop offset="100%" stop-color="#9A5B13"/>'
        "</linearGradient>"
        '<linearGradient id="coinInner" x1="100%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#4A3210"/>'
        '<stop offset="100%" stop-color="#1E170C"/>'
        "</linearGradient>"
    )

    cb.body.append(cb.text(28, 38, "GITHUB STATS", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(28, 68, "Engineering Impact", "bricolage-800", 25, TEXT))

    # Isometric floor grid
    floor_y = 310.0
    cb.body.append(
        f'<polygon points="30,{floor_y} 210,{floor_y - 36} 398,{floor_y - 2} 218,{floor_y + 38}" '
        f'fill="#14161B" stroke="#242830" stroke-width="1"/>'
    )

    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("PRs", data["prs"], BUTTER),
        ("Issues", data["issues"], SAGE),
        ("Stars", data["stars"], BLUSH),
        ("Repos", data["repos"], "#E6B89C"),
    ]
    max_log = max(math.log10(v + 1) for _, v, _ in metrics) or 1.0

    bar_w = 24.0
    iso_dx = 13.0
    iso_dy = -8.0

    for idx, (label, val, col) in enumerate(metrics):
        bx = 58.0 + idx * 66.0
        by = floor_y - 6 + (idx % 2) * 3
        bh = 24.0 + (math.log10(val + 1) / max_log) * 148.0
        r, g, b = hex_to_rgb(col)
        col_dark = rgb_to_hex(int(r * 0.58), int(g * 0.58), int(b * 0.58))
        col_top = rgb_to_hex(min(255, int(r * 1.12)), min(255, int(g * 1.12)), min(255, int(b * 1.12)))

        # Bar prism anchored at (bx, by)
        front_p = f"{bx},{by} {bx + bar_w},{by} {bx + bar_w},{by - bh:.1f} {bx},{by - bh:.1f}"
        side_p = (
            f"{bx + bar_w},{by} {bx + bar_w + iso_dx},{by + iso_dy} "
            f"{bx + bar_w + iso_dx},{by - bh + iso_dy:.1f} {bx + bar_w},{by - bh:.1f}"
        )
        top_p = (
            f"{bx},{by - bh:.1f} {bx + bar_w},{by - bh:.1f} "
            f"{bx + bar_w + iso_dx},{by - bh + iso_dy:.1f} {bx + iso_dx},{by - bh + iso_dy:.1f}"
        )

        bar_svg = (
            f'<polygon points="{front_p}" fill="{col}"/>'
            f'<polygon points="{side_p}" fill="{col_dark}"/>'
            f'<polygon points="{top_p}" fill="{col_top}"/>'
        )
        if not STATIC:
            delay = idx * 0.12
            cb.css.append(
                f"""
                .iso-bar-{idx} {{
                  transform-origin: {bx + bar_w / 2:.1f}px {by:.1f}px;
                  animation: barGrow 0.9s cubic-bezier(.2,.85,.3,1) {delay:.2f}s both;
                }}
                .iso-val-{idx} {{
                  animation: valPop 0.5s ease-out {delay + 0.72:.2f}s both;
                }}
                """
            )
            cb.body.append(f'<g class="iso-bar-{idx} reveal-item">{bar_svg}</g>')
            cb.body.append(
                f'<g class="iso-val-{idx} reveal-item">'
                + cb.text(bx + bar_w / 2 + 5, by - bh - 16, str(val), "bricolage-700", 14, TEXT, anchor="middle")
                + "</g>"
            )
        else:
            cb.body.append(f"<g>{bar_svg}</g>")
            cb.body.append(cb.text(bx + bar_w / 2 + 5, by - bh - 16, str(val), "bricolage-700", 14, TEXT, anchor="middle"))

        cb.body.append(cb.text(bx + bar_w / 2 + 4, floor_y + 34, label, "mono-400", 11, MUTED, anchor="middle"))

    if not STATIC:
        cb.css.append(
            """
            @keyframes barGrow {
              0% { transform: scaleY(0.18); opacity: 0.75; }
              100% { transform: scaleY(1); opacity: 1; }
            }
            @keyframes valPop {
              0% { opacity: 0.35; transform: translateY(6px); }
              100% { opacity: 1; transform: translateY(0); }
            }
            """
        )

    # Gold 3D rank coin on right
    rank, score = compute_rank(data)
    coin_cx, coin_cy = 516, 206
    if not STATIC:
        cb.css.append(
            f"""
            .rank-coin {{
              transform-origin: {coin_cx}px {coin_cy}px;
              animation: coinFlip 6s ease-in-out infinite;
            }}
            @keyframes coinFlip {{
              0%, 72% {{ transform: scaleX(1); }}
              82% {{ transform: scaleX(0.06); }}
              88% {{ transform: scaleX(-1); }}
              94% {{ transform: scaleX(0.06); }}
              100% {{ transform: scaleX(1); }}
            }}
            """
        )
    coin_cls = ' class="rank-coin"' if not STATIC else ""
    cb.body.append(
        f'<g{coin_cls}>'
        f'<circle cx="{coin_cx + 4}" cy="{coin_cy + 5}" r="70" fill="#5D3608"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="70" fill="url(#coinGold)" stroke="#FFF2B8" stroke-width="2"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="57" fill="url(#coinInner)" stroke="#FFD45C" stroke-width="1.5" stroke-dasharray="4 3"/>'
        + cb.text(coin_cx, coin_cy + 18, rank, "bricolage-800", 52, BUTTER, anchor="middle")
        + cb.text(coin_cx, coin_cy + 40, "RANK", "mono-400", 10, "#E5C47A", anchor="middle")
        + "</g>"
    )
    cb.body.append(cb.text(coin_cx, 314, f"Score {score:.0f}/100", "mono-400", 11.5, MUTED, anchor="middle"))
    cb.body.append(cb.text(coin_cx, 336, f"{data['contributed_to']} repos contributed", "mono-400", 10.5, SAGE, anchor="middle"))

    return cb.build()


# ---------------------------------------------------------------------------
# Card 4b: Most Used Languages (630 x 390)
# ---------------------------------------------------------------------------
def donut_arc_path(cx: float, cy: float, rx_out: float, ry_out: float, rx_in: float, ry_in: float, a0: float, a1: float) -> str:
    large = 1 if (a1 - a0) > math.pi else 0
    x0o, y0o = cx + rx_out * math.cos(a0), cy + ry_out * math.sin(a0)
    x1o, y1o = cx + rx_out * math.cos(a1), cy + ry_out * math.sin(a1)
    x1i, y1i = cx + rx_in * math.cos(a1), cy + ry_in * math.sin(a1)
    x0i, y0i = cx + rx_in * math.cos(a0), cy + ry_in * math.sin(a0)
    return (
        f"M {x0o:.2f},{y0o:.2f} "
        f"A {rx_out},{ry_out} 0 {large} 1 {x1o:.2f},{y1o:.2f} "
        f"L {x1i:.2f},{y1i:.2f} "
        f"A {rx_in},{ry_in} 0 {large} 0 {x0i:.2f},{y0i:.2f} Z"
    )


def render_languages(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 630, 390
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} Most Used Languages")
    cb.body.append(cb.text(28, 38, "MOST USED LANGUAGES", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(28, 68, "Codebase Breakdown", "bricolage-800", 25, TEXT))

    langs = data["languages"][:6]
    total_bytes = sum(b for _, b in langs) or 1
    palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#D97757", "#A29C94"]

    dcx, dcy = 185.0, 212.0
    rx_out, ry_out = 128.0, 68.0
    rx_in, ry_in = 62.0, 33.0
    depth = 26.0

    angles = []
    cur_a = -math.pi * 0.5
    for idx, (lname, b) in enumerate(langs):
        span = (b / total_bytes) * 2.0 * math.pi
        if span < 0.08:
            span = 0.08
        angles.append((idx, lname, b, b / total_bytes * 100.0, cur_a, cur_a + span, palette[idx % len(palette)]))
        cur_a += span

    # Draw extruded front walls (segments crossing bottom half 0..pi) + top faces
    if not STATIC:
        cb.css.append(
            """
            @keyframes sliceDrop {
              0% { opacity: 0.85; transform: translateY(-18px); }
              100% { opacity: 1; transform: translateY(0px); }
            }
            @keyframes topLift {
              0%, 35%, 100% { transform: translateY(0px); }
              55%, 75% { transform: translateY(-11px); }
            }
            """
        )

    # Sort back slices first, front slices last
    for idx, lname, b, pct, a0, a1, col in angles:
        r, g, bl = hex_to_rgb(col)
        wall_col = rgb_to_hex(int(r * 0.56), int(g * 0.56), int(bl * 0.56))
        top_path = donut_arc_path(dcx, dcy, rx_out, ry_out, rx_in, ry_in, a0, a1)

        # Approximate outer front wall across visible bottom hemisphere [0, pi]
        wall_parts = []
        sub_n = 16
        for s_i in range(sub_n):
            sa = a0 + (a1 - a0) * (s_i / sub_n)
            sb = a0 + (a1 - a0) * ((s_i + 1) / sub_n)
            mid = (sa + sb) * 0.5
            if math.sin(mid) > -0.08:
                xa, ya = dcx + rx_out * math.cos(sa), dcy + ry_out * math.sin(sa)
                xb, yb = dcx + rx_out * math.cos(sb), dcy + ry_out * math.sin(sb)
                wall_parts.append(
                    f'<polygon points="{xa:.1f},{ya:.1f} {xb:.1f},{yb:.1f} '
                    f'{xb:.1f},{yb + depth:.1f} {xa:.1f},{ya + depth:.1f}" fill="{wall_col}"/>'
                )

        slice_svg = "".join(wall_parts) + f'<path d="{top_path}" fill="{col}" stroke="{BG}" stroke-width="1.2"/>'
        if not STATIC:
            if idx == 0:
                cb.css.append(".slice-top { animation: sliceDrop 0.7s ease-out both, topLift 5s ease-in-out 1.2s infinite; }")
                cb.body.append(f'<g class="slice-top reveal-item">{slice_svg}</g>')
            else:
                cb.css.append(f".slice-{idx} {{ animation: sliceDrop 0.65s ease-out {idx * 0.1:.2f}s both; }}")
                cb.body.append(f'<g class="slice-{idx} reveal-item">{slice_svg}</g>')
        else:
            offset_y = -8 if idx == 0 else 0
            cb.body.append(f'<g transform="translate(0,{offset_y})">{slice_svg}</g>')

    # Legend on the right
    lx = 348
    ly = 112
    for idx, lname, _, pct, _, _, col in angles:
        row_y = ly + idx * 43
        cb.body.append(f'<circle cx="{lx}" cy="{row_y}" r="5.5" fill="{col}"/>')
        cb.body.append(cb.text(lx + 16, row_y + 5, lname, "bricolage-700", 14.5, TEXT))
        cb.body.append(cb.text(w - 28, row_y + 5, f"{pct:.1f}%", "mono-400", 13, MUTED, anchor="end"))
        bar_track_w = 240
        fill_w = max(6.0, (pct / 100.0) * bar_track_w)
        cb.body.append(f'<rect x="{lx + 16}" y="{row_y + 13}" width="{bar_track_w}" height="5" rx="2.5" fill="#1C1E22"/>')
        cb.body.append(f'<rect x="{lx + 16}" y="{row_y + 13}" width="{fill_w:.1f}" height="5" rx="2.5" fill="{col}"/>')

    return cb.build()


# ---------------------------------------------------------------------------
# Card 5: Streak Card (1280 x 240)
# ---------------------------------------------------------------------------
def render_streak(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 1280, 240
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} Contribution Streak")
    st = compute_streaks(data["days"])

    cb.defs.append(
        '<linearGradient id="streakRing" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{TANGERINE}"/>'
        f'<stop offset="100%" stop-color="{BUTTER}"/>'
        "</linearGradient>"
    )

    # Dividers
    cb.body.append(f'<line x1="426" y1="36" x2="426" y2="204" stroke="{BORDER}" stroke-width="1.2"/>')
    cb.body.append(f'<line x1="854" y1="36" x2="854" y2="204" stroke="{BORDER}" stroke-width="1.2"/>')

    # Left: Total Contributions
    cb.body.append(cb.text(213, 62, "TOTAL CONTRIBUTIONS", "mono-400", 12, MUTED, anchor="middle"))
    cb.body.append(cb.text(213, 136, f"{st['total']:,}", "bricolage-800", 60, TEXT, anchor="middle"))
    cb.body.append(cb.text(213, 182, st["total_range"], "mono-400", 12, MUTED, anchor="middle"))

    # Center: Current Streak with animated flame and progress ring
    cx, cy = 640, 114
    r = 62.0
    circ = 2.0 * math.pi * r
    pct = min(1.0, max(0.12, st["current"] / max(1, st["longest"], 14)))
    target_dash = circ * (1.0 - pct)

    cb.body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#1E2026" stroke-width="7"/>')
    ring_anim = (
        f'<animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{target_dash:.1f}" '
        f'dur="1.4s" fill="freeze"/>'
        if not STATIC
        else ""
    )
    cb.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#streakRing)" '
        f'stroke-width="7" stroke-linecap="round" stroke-dasharray="{circ:.1f}" '
        f'stroke-dashoffset="{target_dash if STATIC else circ:.1f}" '
        f'transform="rotate(-90 {cx} {cy})">{ring_anim}</circle>'
    )

    # Flame badge at top of ring
    fx, fy = cx, cy - r
    flame_anim = (
        '<animateTransform attributeName="transform" type="scale" values="1 1;1.08 0.94;0.96 1.09;1 1" '
        'dur="1.3s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(
        f'<circle cx="{fx}" cy="{fy}" r="16" fill="{BG}"/>'
        f'<g transform="translate({fx},{fy + 6})"><g>'
        f'<path d="M0,-18 C5,-11 10,-6 10,1 C10,7 5.5,11 0,11 C-5.5,11 -10,7 -10,1 C-10,-5 -5,-10 -2,-13 C-1,-9 1,-8 0,-18 Z" fill="{TANGERINE}"/>'
        f'<path d="M0,-9 C3,-5 5,-2 5,2 C5,5.5 2.8,8 0,8 C-2.8,8 -5,5.5 -5,2 C-5,-1.5 -2,-5 0,-9 Z" fill="{BUTTER}"/>'
        f"{flame_anim}</g></g>"
    )

    cb.body.append(cb.text(cx, cy + 16, str(st["current"]), "bricolage-800", 48, TANGERINE, anchor="middle"))
    cb.body.append(cb.text(cx, 198, "CURRENT STREAK", "mono-400", 11.5, TEXT, anchor="middle"))
    cb.body.append(cb.text(cx, 218, st["current_range"], "mono-400", 11, MUTED, anchor="middle"))

    # Right: Longest Streak
    cb.body.append(cb.text(1067, 62, "LONGEST STREAK", "mono-400", 12, MUTED, anchor="middle"))
    cb.body.append(cb.text(1067, 136, str(st["longest"]), "bricolage-800", 60, SAGE, anchor="middle"))
    cb.body.append(cb.text(1067, 182, st["longest_range"], "mono-400", 12, MUTED, anchor="middle"))

    return cb.build()


# ---------------------------------------------------------------------------
# Card 6: Contribution Tetris (1280 x 350)
# ---------------------------------------------------------------------------
def render_tetris(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 1280, 350
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} Contribution Tetris")

    weeks = build_weeks_53x7(data["days"])
    cell = 17
    gap = 4
    pitch = cell + gap
    gx0 = 104
    gy0 = 112

    cb.body.append(cb.text(32, 36, "CONTRIBUTION TETRIS", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(32, 66, f"{data['total_contributions']:,} Contributions in the Last Year", "bricolage-800", 24, TEXT))

    # Gantry rail
    rail_y = gy0 - 30
    cb.body.append(f'<line x1="{gx0 - 12}" y1="{rail_y}" x2="{gx0 + 53 * pitch + 6}" y2="{rail_y}" stroke="#2F343D" stroke-width="3" stroke-linecap="round"/>')

    # Month labels (ensure >= 3 columns / 63px spacing so adjacent months never overlap)
    last_month = ""
    last_month_wi = -10
    for wi, col in enumerate(weeks):
        m_name = dt.date.fromisoformat(col[0]["date"]).strftime("%b")
        if m_name != last_month and (wi - last_month_wi) >= 3 and wi < 51:
            cb.body.append(cb.text(gx0 + wi * pitch, gy0 - 8, m_name, "mono-400", 10.5, MUTED))
            last_month = m_name
            last_month_wi = wi

    # Weekday labels
    for dow, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        cb.body.append(cb.text(gx0 - 12, gy0 + dow * pitch + 13, lbl, "mono-400", 10.5, MUTED, anchor="end"))

    # Find busiest day and today
    best_cell = None
    today_pos = None
    for wi, col in enumerate(weeks):
        for di, c in enumerate(col):
            if best_cell is None or c["count"] > best_cell[2]["count"]:
                best_cell = (wi, di, c)
            if c["is_today"]:
                today_pos = (wi, di)

    # Light sweep mask over grid
    grid_w = 53 * pitch
    grid_h = 7 * pitch
    cb.defs.append(
        f'<clipPath id="tetrisGridClip"><rect x="{gx0}" y="{gy0}" width="{grid_w}" height="{grid_h}" rx="4"/></clipPath>'
        '<linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#FFD45C" stop-opacity="0.34"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        "</linearGradient>"
    )

    if not STATIC:
        cb.css.append(
            """
            @keyframes craneMove {
              0% { transform: translateX(0px); opacity: 1; }
              48% { transform: translateX(1092px); opacity: 1; }
              54% { transform: translateX(1092px); opacity: 0.4; }
              88%, 100% { transform: translateX(0px); opacity: 1; }
            }
            @keyframes sweepAcross {
              0%, 50% { transform: translateX(-200px) skewX(-20deg); opacity: 0; }
              55% { opacity: 1; }
              74% { transform: translateX(1200px) skewX(-20deg); opacity: 0; }
              100% { transform: translateX(1200px) skewX(-20deg); opacity: 0; }
            }
            """
        )

    # Render 53x7 cells
    cells_anim = []
    cells_static = []
    loop_dur = 16.0
    for wi, col in enumerate(weeks):
        t_col = (wi / 53.0) * 0.46  # drops across first 46% of 16s loop
        for di, c in enumerate(col):
            x = gx0 + wi * pitch
            y = gy0 + di * pitch
            col_hex = BG if c["is_future"] else HEAT[c["heat_idx"]]
            if c["is_future"]:
                continue
            cells_static.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{col_hex}"/>')
            if not STATIC:
                t_drop = t_col + di * 0.003
                t_land = min(0.54, t_drop + 0.032)
                t_bounce = min(0.56, t_land + 0.015)
                # Column drop + bounce, hold, swell & vanish at 0.80..0.90
                anim_name = f"tCell_{wi}"
                if di == 0:
                    cb.css.append(
                        f"""
                        .tc-{wi} {{
                          transform-box: fill-box;
                          transform-origin: center;
                          animation: {anim_name} {loop_dur}s ease-out -7.2s infinite;
                        }}
                        @keyframes {anim_name} {{
                          0%, {t_drop * 100:.2f}% {{ opacity: 0; transform: translateY(-95px) scale(0.85); }}
                          {t_land * 100:.2f}% {{ opacity: 1; transform: translateY(3px) scale(1); }}
                          {t_bounce * 100:.2f}%, 79% {{ opacity: 1; transform: translateY(0px) scale(1); }}
                          85% {{ opacity: 1; transform: translateY(0px) scale(1.22); }}
                          92%, 100% {{ opacity: 0; transform: translateY(0px) scale(0.05); }}
                        }}
                        """
                    )
                cells_anim.append(
                    f'<rect class="tc-{wi}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{col_hex}"/>'
                )

    if STATIC:
        cb.body.append("".join(cells_static))
    else:
        cb.body.append(f'<g class="anim-layer">{"".join(cells_anim)}</g>')
        cb.body.append(f'<g class="reduced-layer">{"".join(cells_static)}</g>')
        # Light sweep via clip
        cb.body.append(
            f'<g class="anim-layer" clip-path="url(#tetrisGridClip)">'
            f'<rect style="animation: sweepAcross {loop_dur}s ease-in-out -7.2s infinite;" '
            f'x="{gx0}" y="{gy0 - 10}" width="140" height="{grid_h + 20}" fill="url(#sweepGrad)"/>'
            f"</g>"
        )
        # Gantry crane (yellow trolley, cable, claw holding block)
        cb.body.append(
            f'<g class="anim-layer" style="animation: craneMove {loop_dur}s linear -7.2s infinite;">'
            f'<rect x="{gx0 - 8}" y="{rail_y - 9}" width="32" height="14" rx="4" fill="{BUTTER}" stroke="#0F1012" stroke-width="1.5"/>'
            f'<line x1="{gx0 + 8}" y1="{rail_y + 5}" x2="{gx0 + 8}" y2="{rail_y + 24}" stroke="{MUTED}" stroke-width="1.8"/>'
            f'<path d="M{gx0 + 2},{rail_y + 28} L{gx0 + 8},{rail_y + 22} L{gx0 + 14},{rail_y + 28}" fill="none" stroke="{BUTTER}" stroke-width="2"/>'
            f'<rect x="{gx0 + 2}" y="{rail_y + 27}" width="12" height="12" rx="2.5" fill="{TANGERINE}"/>'
            f"</g>"
        )

    # Today pulse
    if today_pos:
        tx = gx0 + today_pos[0] * pitch
        ty = gy0 + today_pos[1] * pitch
        pulse = (
            '<animate attributeName="stroke-opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/>'
            if not STATIC
            else ""
        )
        cb.body.append(
            f'<rect x="{tx - 2}" y="{ty - 2}" width="{cell + 4}" height="{cell + 4}" rx="4.5" '
            f'fill="none" stroke="{BUTTER}" stroke-width="2">{pulse}</rect>'
        )

    # Busiest day tooltip
    if best_cell and best_cell[2]["count"] > 0:
        bwi, bdi, binfo = best_cell
        bx = gx0 + bwi * pitch + cell / 2.0
        by = gy0 + bdi * pitch
        b_lbl = f"Peak: {binfo['count']} on {dt.date.fromisoformat(binfo['date']).strftime('%b %d')}"
        bw = fonts.measure(b_lbl, "mono-400", 11) + 20
        tip_x = clamp(bx - bw / 2.0, 20.0, w - bw - 20.0)
        tip_y = 48.0
        cb.body.append(
            f'<line x1="{bx:.1f}" y1="{tip_y + 24}" x2="{bx:.1f}" y2="{by - 2}" '
            f'stroke="{TANGERINE}" stroke-width="1.2" stroke-dasharray="3 2"/>'
            f'<rect x="{tip_x:.1f}" y="{tip_y}" width="{bw:.1f}" height="24" rx="7" '
            f'fill="#1B1E25" stroke="{TANGERINE}" stroke-width="1.2"/>'
            + cb.text(tip_x + 10, tip_y + 16, b_lbl, "mono-400", 11, BUTTER)
        )

    # Less-to-More legend
    leg_y = 304
    cb.body.append(cb.text(32, leg_y + 12, "Busiest column drops in sync · 16s loop", "mono-400", 11, MUTED))
    lx = w - 210
    cb.body.append(cb.text(lx - 12, leg_y + 12, "Less", "mono-400", 11, MUTED, anchor="end"))
    for i, hc in enumerate(HEAT):
        cb.body.append(f'<rect x="{lx + i * 21}" y="{leg_y}" width="15" height="15" rx="3" fill="{hc}"/>')
    cb.body.append(cb.text(lx + len(HEAT) * 21 + 6, leg_y + 12, "More", "mono-400", 11, MUTED))

    return cb.build()


# ---------------------------------------------------------------------------
# Card 7: Contribution Activity — 60-Day 3D Extruded Ribbon (1280 x 350)
# ---------------------------------------------------------------------------
def render_activity(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 1280, 350
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} 60-Day Contribution Ribbon")

    days60 = data["days"][-60:]
    if not days60:
        days60 = [{"date": dt.date.today().isoformat(), "count": 0, "level": 0}] * 60
    max_c = max((d["count"] for d in days60), default=1) or 1

    cb.defs.append(
        '<linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.95"/>'
        f'<stop offset="45%" stop-color="{BUTTER}" stop-opacity="0.65"/>'
        f'<stop offset="100%" stop-color="#1C1E22" stop-opacity="0.92"/>'
        "</linearGradient>"
    )

    cb.body.append(cb.text(32, 38, "CONTRIBUTION ACTIVITY · LAST 60 DAYS", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(32, 68, "60-Day Momentum Ribbon", "bricolage-800", 25, TEXT))

    # Isometric floor grid
    x_left, x_right = 76.0, 1170.0
    base_y = 286.0
    depth_dx, depth_dy = 42.0, -26.0
    cb.body.append(
        f'<polygon points="{x_left},{base_y} {x_right},{base_y} '
        f'{x_right + depth_dx},{base_y + depth_dy} {x_left + depth_dx},{base_y + depth_dy}" '
        f'fill="#13151A" stroke="#232730" stroke-width="1"/>'
    )
    for g_i in range(1, 6):
        gx = x_left + (x_right - x_left) * (g_i / 6.0)
        cb.body.append(
            f'<line x1="{gx:.1f}" y1="{base_y}" x2="{gx + depth_dx:.1f}" y2="{base_y + depth_dy}" stroke="#1E222A" stroke-width="1"/>'
        )

    n = len(days60)
    dx_step = (x_right - x_left) / max(1, n - 1)
    pts_front = []
    pts_back = []
    peak_idx = 0
    for i, d in enumerate(days60):
        if d["count"] > days60[peak_idx]["count"]:
            peak_idx = i
        px = x_left + i * dx_step
        bh = 12.0 + ((d["count"] / max_c) ** 0.65) * 142.0
        py = base_y - bh
        pts_front.append((px, py, d["count"]))
        pts_back.append((px + depth_dx, py + depth_dy))

    # Front face polygon
    poly_pts = [(x_left, base_y)] + [(x, y) for x, y, _ in pts_front] + [(x_right, base_y)]
    front_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in poly_pts)

    # Roof quads shaded butter -> tangerine by height
    roof_quads = []
    for i in range(n - 1):
        x0, y0, c0 = pts_front[i]
        x1, y1, c1 = pts_front[i + 1]
        bx0, by0 = pts_back[i]
        bx1, by1 = pts_back[i + 1]
        ratio = ((c0 + c1) * 0.5) / max_c
        if ratio < 0.25:
            qcol = SAGE
        elif ratio < 0.65:
            qcol = BUTTER
        else:
            qcol = TANGERINE
        roof_quads.append(
            f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {bx1:.1f},{by1:.1f} {bx0:.1f},{by0:.1f}" '
            f'fill="{qcol}" fill-opacity="0.92" stroke="#0F1012" stroke-width="0.4"/>'
        )

    ridge_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts_front)
    ribbon_svg = (
        f'<polygon points="{front_poly}" fill="url(#ribbonFront)"/>'
        + "".join(roof_quads)
        + f'<path d="{ridge_d}" fill="none" stroke="#FFF2C2" stroke-width="2"/>'
    )

    if not STATIC:
        cb.css.append(
            f"""
            .ribbon-rise {{
              transform-origin: 640px {base_y}px;
              animation: ribbonRise 1.2s cubic-bezier(.22,.85,.3,1) both;
            }}
            @keyframes ribbonRise {{
              0% {{ transform: scaleY(0.03); opacity: 0.25; }}
              100% {{ transform: scaleY(1); opacity: 1; }}
            }}
            """
        )
        cb.body.append(f'<g class="ribbon-rise reveal-item">{ribbon_svg}</g>')
        cb.body.append(
            f'<g class="anim-layer">'
            f'<circle r="6" fill="{BUTTER}" stroke="{TANGERINE}" stroke-width="2.5">'
            f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_d}"/>'
            f"</circle></g>"
        )
    else:
        cb.body.append(f"<g>{ribbon_svg}</g>")

    # Peak tag
    px, py, pc = pts_front[peak_idx]
    p_date = dt.date.fromisoformat(days60[peak_idx]["date"]).strftime("%b %d")
    p_txt = f"Peak: {pc} ({p_date})"
    pw = fonts.measure(p_txt, "mono-400", 11) + 20
    tag_x = clamp(px - pw / 2.0, 28.0, w - pw - 28.0)
    tag_y = max(76.0, py - 54.0)
    cb.body.append(
        f'<line x1="{px:.1f}" y1="{tag_y + 24}" x2="{px:.1f}" y2="{py - 4:.1f}" '
        f'stroke="{BUTTER}" stroke-width="1.3" stroke-dasharray="3 2"/>'
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{BUTTER}" stroke="#0F1012" stroke-width="1.5"/>'
        f'<rect x="{tag_x:.1f}" y="{tag_y:.1f}" width="{pw:.1f}" height="24" rx="7" '
        f'fill="#1B1E25" stroke="{BUTTER}" stroke-width="1.2"/>'
        + cb.text(tag_x + 10, tag_y + 16, p_txt, "mono-400", 11, BUTTER)
    )

    # X-axis date ticks
    for tick_i in [0, 15, 30, 45, n - 1]:
        tx = x_left + tick_i * dx_step
        lbl = dt.date.fromisoformat(days60[tick_i]["date"]).strftime("%b %d")
        cb.body.append(cb.text(tx, base_y + 24, lbl, "mono-400", 10.5, MUTED, anchor="middle"))

    return cb.build()


# ---------------------------------------------------------------------------
# Card 8: Trophy Cabinet — 7 Auto-Ranked 3D Metal Trophies (1280 x 350)
# ---------------------------------------------------------------------------
def render_trophies(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 1280, 350
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} Trophy Cabinet")

    cb.body.append(cb.text(32, 38, "TROPHY CABINET", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(32, 68, "7 Milestone Trophies", "bricolage-800", 25, TEXT))

    specs = [
        ("Commits", data["commits"], (500, 200, 50)),
        ("Stars", data["stars"], (50, 10, 1)),
        ("PRs", data["prs"], (30, 10, 1)),
        ("Repos", data["repos"], (25, 12, 3)),
        ("Followers", data["followers"], (50, 15, 3)),
        ("Issues", data["issues"], (25, 10, 1)),
        ("Years", data["years"], (3, 2, 1)),
    ]

    tier_pal = {
        "GOLD": ("#9E6814", "#FFD45C", "#FFF2B2", "#D99326", BUTTER),
        "SILVER": ("#5B616B", "#D3D8E0", "#FFFFFF", "#8E96A4", TEXT),
        "BRONZE": ("#6D3B1D", "#DA8B54", "#FFD0AD", "#9E582C", TANGERINE),
    }

    # Cylindrical sliding metal gradients + spotlight cone gradient
    cb.defs.append(
        '<linearGradient id="spotBeam" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#FFD45C" stop-opacity="0.22"/>'
        '<stop offset="100%" stop-color="#FFD45C" stop-opacity="0"/>'
        "</linearGradient>"
    )
    for tname, (c0, c1, c2, c3, _) in tier_pal.items():
        slide = (
            '<animate attributeName="x1" values="-100%;100%" dur="3.6s" repeatCount="indefinite"/>'
            '<animate attributeName="x2" values="0%;200%" dur="3.6s" repeatCount="indefinite"/>'
            if not STATIC
            else ""
        )
        cb.defs.append(
            f'<linearGradient id="metal_{tname}" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="reflect">'
            f'<stop offset="0%" stop-color="{c0}"/>'
            f'<stop offset="35%" stop-color="{c1}"/>'
            f'<stop offset="52%" stop-color="{c2}"/>'
            f'<stop offset="72%" stop-color="{c3}"/>'
            f'<stop offset="100%" stop-color="{c0}"/>'
            f"{slide}</linearGradient>"
        )

    if not STATIC:
        cb.css.append(
            """
            @keyframes trophyFloat {
              0%, 100% { transform: translateY(0px); }
              50% { transform: translateY(-7px); }
            }
            """
        )

    col_w = (w - 64) / 7.0
    for idx, (label, val, (g_th, s_th, b_th)) in enumerate(specs):
        cx = 32 + col_w * (idx + 0.5)
        if val >= g_th:
            tier, nxt, eng = "GOLD", g_th, "S"
        elif val >= s_th:
            tier, nxt, eng = "SILVER", g_th, "A"
        else:
            tier, nxt, eng = "BRONZE", s_th, "B"
        accent = tier_pal[tier][4]
        prog = clamp(val / max(1, nxt), 0.08, 1.0)

        # Spotlight cone
        cb.body.append(
            f'<polygon points="{cx - 18:.1f},82 {cx + 18:.1f},82 {cx + 56:.1f},246 {cx - 56:.1f},246" '
            f'fill="url(#spotBeam)"/>'
        )

        # 3D Pedestal
        ped_y = 240
        cb.body.append(
            f'<ellipse cx="{cx:.1f}" cy="{ped_y + 12}" rx="44" ry="12" fill="#171A20" stroke="{BORDER}" stroke-width="1"/>'
            f'<rect x="{cx - 44:.1f}" y="{ped_y}" width="88" height="12" fill="#1D2028"/>'
            f'<ellipse cx="{cx:.1f}" cy="{ped_y}" rx="44" ry="12" fill="#252932" stroke="#363B46" stroke-width="1"/>'
        )

        # Floating 3D Trophy Cup
        ty = 166
        fl_style = f' style="animation: trophyFloat 3.4s ease-in-out {idx * 0.28:.2f}s infinite;"' if not STATIC else ""
        cb.body.append(
            f'<g{fl_style}>'
            # Handles
            f'<path d="M{cx - 23:.1f},{ty - 18} C{cx - 38:.1f},{ty - 18} {cx - 38:.1f},{ty + 4} {cx - 21:.1f},{ty + 6}" fill="none" stroke="{accent}" stroke-width="3"/>'
            f'<path d="M{cx + 23:.1f},{ty - 18} C{cx + 38:.1f},{ty - 18} {cx + 38:.1f},{ty + 4} {cx + 21:.1f},{ty + 6}" fill="none" stroke="{accent}" stroke-width="3"/>'
            # Base & stem
            f'<rect x="{cx - 16:.1f}" y="{ty + 30}" width="32" height="9" rx="3" fill="url(#metal_{tier})"/>'
            f'<rect x="{cx - 5:.1f}" y="{ty + 16}" width="10" height="16" fill="url(#metal_{tier})"/>'
            # Cup body
            f'<path d="M{cx - 27:.1f},{ty - 24} L{cx + 27:.1f},{ty - 24} L{cx + 20:.1f},{ty + 9} Q{cx:.1f},{ty + 23} {cx - 20:.1f},{ty + 9} Z" fill="url(#metal_{tier})"/>'
            f'<ellipse cx="{cx:.1f}" cy="{ty - 24}" rx="27" ry="6" fill="#FFF4C8" fill-opacity="0.45"/>'
            f'<circle cx="{cx:.1f}" cy="{ty - 3}" r="12" fill="#0F1012" fill-opacity="0.22"/>'
            # Engraved rank
            + cb.text(cx, ty + 3, eng, "bricolage-800", 16, "#0F1012", anchor="middle")
            + "</g>"
        )

        # Label, value, progress bar
        cb.body.append(cb.text(cx, 280, label, "bricolage-700", 14, TEXT, anchor="middle"))
        cb.body.append(cb.text(cx, 299, f"{val} · {tier}", "mono-400", 11, accent, anchor="middle"))
        bar_w = 104.0
        cb.body.append(f'<rect x="{cx - bar_w / 2:.1f}" y="312" width="{bar_w}" height="6" rx="3" fill="#1C1E22"/>')
        cb.body.append(f'<rect x="{cx - bar_w / 2:.1f}" y="312" width="{bar_w * prog:.1f}" height="6" rx="3" fill="{accent}"/>')

    return cb.build()


# ---------------------------------------------------------------------------
# Card 9: GitHub Achievements (1280 x 260)
# ---------------------------------------------------------------------------
def achievement_glyph(slug: str) -> tuple[str, str, str]:
    """Return (title, accent, SVG glyph centered at (0, 0))."""
    catalog = {
        "pull-shark": (
            "Pull Shark",
            TANGERINE,
            '<path d="M-16,10 Q-8,-14 14,-14 Q6,-2 12,10 Q2,6 -16,10 Z" fill="#0F1012"/>'
            '<circle cx="4" cy="-6" r="2.2" fill="#FFD45C"/>',
        ),
        "quickdraw": (
            "Quickdraw",
            BUTTER,
            '<polygon points="-3,-18 -14,2 -2,2 -6,18 14,-4 1,-4" fill="#0F1012"/>',
        ),
        "yolo": (
            "YOLO",
            SAGE,
            '<path d="M0,-18 C8,-10 10,2 6,12 L-6,12 C-10,2 -8,-10 0,-18 Z" fill="#0F1012"/>'
            '<circle cx="0" cy="-3" r="3.5" fill="#8FD694"/>'
            '<path d="M-5,14 L0,21 L5,14 Z" fill="#FF8A3D"/>',
        ),
        "starstruck": (
            "Starstruck",
            BUTTER,
            '<polygon points="0,-18 5,-6 18,-5 8,4 11,17 0,10 -11,17 -8,4 -18,-5 -5,-6" fill="#0F1012"/>',
        ),
        "pair-extraordinaire": (
            "Pair Extraordinaire",
            BLUSH,
            '<circle cx="-7" cy="-4" r="6.5" fill="#0F1012"/><circle cx="7" cy="-4" r="6.5" fill="#0F1012"/>'
            '<path d="M-15,12 C-15,5 -2,5 -2,12 M2,12 C2,5 15,5 15,12" stroke="#0F1012" stroke-width="3.5" fill="none" stroke-linecap="round"/>',
        ),
        "galaxy-brain": (
            "Galaxy Brain",
            TANGERINE,
            '<circle cx="0" cy="0" r="13" fill="none" stroke="#0F1012" stroke-width="3"/>'
            '<circle cx="0" cy="0" r="5" fill="#0F1012"/>',
        ),
    }
    if slug in catalog:
        return catalog[slug]
    pretty = slug.replace("-", " ").title()
    return (
        pretty,
        SAGE,
        '<polygon points="0,-16 14,-8 14,8 0,16 -14,8 -14,-8" fill="#0F1012"/>',
    )


def render_achievements(fonts: FontManager, data: dict[str, Any]) -> str:
    w, h = 1280, 260
    cb = CardBuilder(fonts, w, h, f"{PROFILE['name']} GitHub Achievements")

    cb.body.append(cb.text(32, 38, "GITHUB ACHIEVEMENTS", "mono-400", 11.5, MUTED))
    cb.body.append(cb.text(32, 68, "Earned Badges", "bricolage-800", 25, TEXT))

    achs = data.get("achievements") or [{"slug": "pull-shark", "tier": "x2"}, {"slug": "quickdraw", "tier": "x1"}, {"slug": "yolo", "tier": "x1"}]
    n = len(achs)
    span = min(240.0, (w - 120) / max(1, n))
    start_x = (w - (n - 1) * span) / 2.0

    for idx, item in enumerate(achs):
        slug = item["slug"]
        tier = item.get("tier", "x1")
        title, col, glyph = achievement_glyph(slug)
        cx = start_x + idx * span
        cy = 148.0
        r = 50.0
        hex_pts = " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )
        inner_r = 41.0
        in_pts = " ".join(
            f"{cx + inner_r * math.cos(math.radians(60 * k - 30)):.1f},{cy + inner_r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )

        if not STATIC:
            cb.css.append(
                f"""
                .ach-{idx} {{
                  transform-origin: {cx:.1f}px {cy:.1f}px;
                  animation: achSpinIn 0.8s ease-out {idx * 0.14:.2f}s both, achFlip 7s ease-in-out {2.0 + idx * 0.9:.2f}s infinite;
                }}
                """
            )
        cls = f' class="ach-{idx} reveal-item"' if not STATIC else ""
        tier_chip = ""
        if tier and tier != "x1":
            tier_chip = (
                f'<rect x="{cx + 22:.1f}" y="{cy + 22:.1f}" width="32" height="20" rx="10" '
                f'fill="#0F1012" stroke="{col}" stroke-width="1.5"/>'
                + cb.text(cx + 38, cy + 36, tier, "mono-400", 11, col, anchor="middle")
            )
        cb.body.append(
            f"<g{cls}>"
            f'<polygon points="{hex_pts}" fill="{col}"/>'
            f'<polygon points="{in_pts}" fill="none" stroke="#0F1012" stroke-opacity="0.25" stroke-width="2"/>'
            f'<g transform="translate({cx:.1f},{cy:.1f})">{glyph}</g>'
            f"{tier_chip}</g>"
        )
        cb.body.append(cb.text(cx, 226, title, "bricolage-700", 15, TEXT, anchor="middle"))

    if not STATIC:
        cb.css.append(
            """
            @keyframes achSpinIn {
              0% { opacity: 0; transform: scale(0.4) rotate(-90deg); }
              100% { opacity: 1; transform: scale(1) rotate(0deg); }
            }
            @keyframes achFlip {
              0%, 82%, 100% { transform: scaleX(1); }
              89% { transform: scaleX(0.08); }
              94% { transform: scaleX(-1); }
              97% { transform: scaleX(0.08); }
            }
            """
        )

    return cb.build()


# ---------------------------------------------------------------------------
# Card 11: 4 Pinned-Repo Solid Project Cards (630 x 235 each)
# ---------------------------------------------------------------------------
def render_project(fonts: FontManager, icons: dict[str, Any], idx: int, proj: dict[str, Any]) -> str:
    w, h = 630, 235
    cb = CardBuilder(fonts, w, h, f"Project: {proj['name']}")
    bg = proj["bg"]
    ink = "#0F1012"

    cb.defs.append(
        f'<clipPath id="projClip{idx}"><rect x="0" y="0" width="{w}" height="{h}" rx="18"/></clipPath>'
    )
    if not STATIC:
        cb.css.append(
            f"""
            .proj-card-{idx} {{
              animation: projFloat 4.8s ease-in-out {idx * 0.45:.2f}s infinite;
            }}
            @keyframes projFloat {{
              0%, 100% {{ transform: translateY(0px); }}
              50% {{ transform: translateY(-3px); }}
            }}
            .proj-shine-{idx} {{
              animation: projShine 5.5s ease-in-out {idx * 0.7:.2f}s infinite both;
            }}
            @keyframes projShine {{
              0%, 60% {{ transform: translateX(-220px) skewX(-22deg); opacity: 0; }}
              70% {{ opacity: 0.28; }}
              85%, 100% {{ transform: translateX(760px) skewX(-22deg); opacity: 0; }}
            }}
            """
        )

    card_cls = f' class="proj-card-{idx}"' if not STATIC else ""
    wm = icon_path_el(icons, proj["watermark"], 175, ink, w - 165, h - 145, opacity=0.09)

    inner = [
        f'<rect x="0.75" y="0.75" width="{w - 1.5:.2f}" height="{h - 1.5:.2f}" rx="18" fill="{bg}" stroke="#0F1012" stroke-opacity="0.15" stroke-width="1.5"/>',
        wm,
        # Repo icon + title
        '<g transform="translate(28, 30)"><path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 1 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 0 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5v-9z" fill="#0F1012"/></g>',
        cb.text(52, 43, proj["name"], "bricolage-800", 22, ink),
    ]

    # Public chip
    pub_w = fonts.measure("Public", "mono-400", 11) + 18
    pub_x = w - 28 - pub_w
    inner.append(
        f'<rect x="{pub_x:.1f}" y="23" width="{pub_w:.1f}" height="24" rx="12" fill="none" stroke="{ink}" stroke-opacity="0.45" stroke-width="1.2"/>'
        + cb.text(pub_x + 9, 39, "Public", "mono-400", 11, ink)
    )

    # Two-line description
    desc_lines = fonts.wrap_text(proj["desc"], "bricolage-500", 15, w - 72)[:2]
    for li, ln in enumerate(desc_lines):
        inner.append(cb.text(28, 88 + li * 24, ln, "bricolage-500", 15, "#1B1D22"))

    # Bottom row: language pill + tech-logo chips
    lang_w = fonts.measure(proj["lang"], "mono-400", 12) + 28
    inner.append(
        f'<rect x="28" y="176" width="{lang_w:.1f}" height="30" rx="15" fill="{ink}"/>'
        f'<circle cx="42" cy="191" r="4" fill="{bg}"/>'
        + cb.text(52, 195, proj["lang"], "mono-400", 12, TEXT)
    )

    cx_chip = 28 + lang_w + 10
    for t_slug in proj["tech"]:
        t_name = icons[t_slug]["title"]
        cw = fonts.measure(t_name, "mono-400", 11.5) + 34
        inner.append(
            f'<rect x="{cx_chip:.1f}" y="176" width="{cw:.1f}" height="30" rx="15" fill="#0F1012" fill-opacity="0.12" stroke="{ink}" stroke-opacity="0.22" stroke-width="1"/>'
            + icon_path_el(icons, t_slug, 15, ink, cx_chip + 10, 183.5)
            + cb.text(cx_chip + 29, 195, t_name, "mono-400", 11.5, ink)
        )
        cx_chip += cw + 8

    if not STATIC:
        inner.append(
            f'<rect class="proj-shine-{idx}" x="0" y="-10" width="90" height="{h + 20}" fill="#FFFFFF" opacity="0"/>'
        )

    cb.body.append(f'<g{card_cls} clip-path="url(#projClip{idx})">{"".join(inner)}</g>')
    return cb.build(include_frame=False)


# ---------------------------------------------------------------------------
# Card 12a: Link Buttons (300 x 76 each)
# ---------------------------------------------------------------------------
def render_link_button(fonts: FontManager, icons: dict[str, Any], link: dict[str, Any]) -> str:
    w, h = 300, 76
    cb = CardBuilder(fonts, w, h, f"Link: {link['label']}")
    acc = link["accent"]
    ic = icons[link["icon"]]
    icon_col = TEXT if ic["hex"].upper() in ("000000", "181717") else "#" + ic["hex"]

    cb.defs.append(
        f'<linearGradient id="ul_{link["id"]}" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="{acc}" stop-opacity="0.15"/>'
        f'<stop offset="50%" stop-color="{acc}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{acc}" stop-opacity="0.15"/>'
        "</linearGradient>"
    )

    cb.body.append(
        f'<rect x="18" y="16" width="44" height="44" rx="12" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
        + icon_path_el(icons, link["icon"], 22, icon_col, 29, 27)
        + cb.text(76, 35, link["label"], "bricolage-700", 17, TEXT)
        + cb.text(76, 54, link["sub"], "mono-400", 11.5, MUTED)
    )

    glow_anim = (
        '<animate attributeName="opacity" values="0.65;1;0.65" dur="2.8s" repeatCount="indefinite"/>'
        if not STATIC
        else ""
    )
    cb.body.append(
        f'<rect x="20" y="{h - 7}" width="{w - 40}" height="4" rx="2" fill="url(#ul_{link["id"]})">'
        f"{glow_anim}</rect>"
    )
    return cb.build()


# ---------------------------------------------------------------------------
# Card 12b: Monospace Footer (1280 x 110)
# ---------------------------------------------------------------------------
def render_footer(fonts: FontManager) -> str:
    w, h = 1280, 110
    cb = CardBuilder(fonts, w, h, "Profile Footer")
    msg = "Thanks for stopping by — let's build something that scales."
    mw = fonts.measure(msg, "mono-400", 18)
    x0 = (w - mw) / 2.0 - 8

    if STATIC:
        cb.body.append(cb.text(x0, 50, msg, "mono-400", 18, TEXT))
        cb.body.append(f'<rect x="{x0 + mw + 4:.1f}" y="35" width="10" height="19" rx="2" fill="{TANGERINE}"/>')
    else:
        n_ch = len(msg)
        cb.defs.append(
            f'<clipPath id="ftrClip"><rect class="ftr-clip" x="{x0:.1f}" y="24" width="0" height="36"/></clipPath>'
        )
        cb.css.append(
            f"""
            .ftr-clip {{
              animation: ftrType 9s steps({n_ch}, end) -3.9s infinite;
            }}
            @keyframes ftrType {{
              0% {{ width: 0px; }}
              45%, 88% {{ width: {mw + 2:.1f}px; }}
              96%, 100% {{ width: 0px; }}
            }}
            .ftr-cur {{
              animation: ftrCur 9s steps({n_ch}, end) -3.9s infinite;
            }}
            @keyframes ftrCur {{
              0% {{ transform: translateX(0px); }}
              45%, 88% {{ transform: translateX({mw + 4:.1f}px); }}
              96%, 100% {{ transform: translateX(0px); }}
            }}
            """
        )
        cb.body.append(
            f'<g class="anim-layer" clip-path="url(#ftrClip)">'
            + cb.text(x0, 50, msg, "mono-400", 18, TEXT)
            + "</g>"
            f'<rect class="anim-layer ftr-cur" x="{x0:.1f}" y="35" width="10" height="19" rx="2" fill="{TANGERINE}"/>'
        )
        cb.body.append(
            f'<g class="reduced-layer">{cb.text(x0, 50, msg, "mono-400", 18, TEXT)}'
            f'<rect x="{x0 + mw + 4:.1f}" y="35" width="10" height="19" rx="2" fill="{TANGERINE}"/></g>'
        )

    cb.body.append(
        cb.text(
            w / 2.0,
            82,
            f"Crafted in {PROFILE['location']} · Auto-updated daily via GitHub Actions",
            "mono-400",
            11.5,
            MUTED,
            anchor="middle",
        )
    )
    return cb.build()


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    fonts = FontManager()
    icons = json.loads(ICONS_PATH.read_text(encoding="utf-8"))

    username = PROFILE["username"]
    data = fetch_github_data(username)
    print(f"[info] Data source: {data['source']} | Contribs: {data['total_contributions']} | Achievements: {len(data['achievements'])}")
    avatar_b64, tiles = make_avatar_assets(username)
    print(f"[info] Sampled avatar tiles: {len(tiles)}")

    outputs: dict[str, str] = {
        "header.svg": render_header(fonts, icons, data, avatar_b64, tiles),
        "about.svg": render_about(fonts, data, avatar_b64),
        "tech-stack.svg": render_tech_stack(fonts, icons),
        "stats.svg": render_stats(fonts, data),
        "languages.svg": render_languages(fonts, data),
        "streak.svg": render_streak(fonts, data),
        "tetris.svg": render_tetris(fonts, data),
        "activity.svg": render_activity(fonts, data),
        "trophies.svg": render_trophies(fonts, data),
        "achievements.svg": render_achievements(fonts, data),
        "footer.svg": render_footer(fonts),
    }

    for idx, proj in enumerate(PROFILE["projects"], start=1):
        outputs[f"project-{idx}.svg"] = render_project(fonts, icons, idx, proj)

    for link in PROFILE["links"]:
        outputs[f"link-{link['id']}.svg"] = render_link_button(fonts, icons, link)

    for fname, content in outputs.items():
        (CARDS_DIR / fname).write_text(content, encoding="utf-8")
        print(f"  wrote profile/cards/{fname} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
