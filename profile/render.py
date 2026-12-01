#!/usr/bin/env python3
"""
Animated GitHub profile README generator for Bilal Sheikh (bilalsh7310-glitch).

Generates a stack of animated SVG cards into profile/cards/, plus README.md
and preview.html. Run from the package root:

    python3 profile/render.py            # animated cards
    STATIC=1 python3 profile/render.py   # final-frame only, no animation

Data policy (hard rule): NO invented numbers.
- Live data is fetched from the public GitHub REST API + the public
  contributions page (no token needed). GITHUB_TOKEN, when set, is used for
  nothing here except being passed through to the GitHub Action environment;
  the public endpoints above are enough for this profile.
- If live fetching fails, the embedded SNAPSHOT below is used. That snapshot
  is REAL data fetched and verified on 2026-12-01 (see profile/DATA.md) - it
  is not guessed data, and the script prints which source was used.
- Anything that could not be verified (LeetCode/CodeChef/GeeksforGeeks/
  HackerRank accounts and counts, GitHub Achievements) is OMITTED entirely -
  no card, no badge, no fake count.

Cards follow the Master Prompt design: charcoal #0F1012, border #26292E,
18px radius, 1280px wide (half cards 630px), text #F3EEE7, muted #C9C4C4,
accents tangerine #FF8A3D, butter #FFD45C, blush #FFB8B1, header #1E222E.
No JavaScript anywhere - only an inline <style> block with CSS keyframes
and SMIL. Fonts are subset with fontTools and embedded as base64 WOFF.
"""

import base64
import datetime
import html
import json
import math
import os
import re
import sys
import urllib.request

from xml.sax.saxutils import escape as xml_escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS_DIR = os.path.join(ROOT, "profile", "cards")
FONTS_DIR = os.path.join(ROOT, "profile", "fonts")
ICONS_PATH = os.path.join(ROOT, "profile", "icons.json")
AVATAR_PATH = os.path.join(ROOT, "profile", "avatar.jpg")

USERNAME = "bilalsh7310-glitch"
NAME = "Bilal Sheikh"
FULL_NAME = "Muhammad Bilal"
ROLE_LINE = "SEO Executive | AI Agent & Chatbot Developer"
LOCATION = "Lahore, Pakistan"
COLLEGE = "Govt. Dyal Singh College, Lahore"
DEGREE = "ADP Computer Science (UoP) 2024-2026"
LEARNING = "Building AI agents, chatbots & SEO automation"
EMAIL = "bsheikh3535@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/bilal-sheikh-4332b0404/"
INSTAGRAM = "https://www.instagram.com/bilal_seo_expert"
GITHUB_URL = "https://github.com/bilalsh7310-glitch"

# Colours (Master Prompt - never purple or cyan neon)
BG = "#0F1012"
BORDER = "#26292E"
TEXT = "#F3EEE7"
MUTED = "#C9C4C4"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
BLUSH = "#FFB8B1"
HEADER_BG = "#1E222E"
SAGE = "#A8C686"
DARK_CARD = "#17191D"

STATIC = os.environ.get("STATIC", "") == "1"

# ---------------------------------------------------------------------------
# REAL data snapshot - verified 2026-12-01 via public GitHub API + the public
# contributions page (https://github.com/users/bilalsh7310-glitch/contributions).
# Used ONLY if the live fetch below fails. See profile/DATA.md for sources.
# ---------------------------------------------------------------------------
SNAPSHOT = {
    "source": "snapshot-2026-12-01",
    "name": "BILAL SHEIKH",
    "bio": "AI Tools Developer | Building chatbots, web scrapers & SEO automation | Python • JavaScript",
    "company": "Freelancer",
    "public_repos": 7,
    "followers": 0,
    "following": 0,
    "created_at": "2026-01-26T20:34:28Z",
    "total_stars": 0,
    "total_forks": 0,
    "total_prs": 0,
    "total_issues": 0,
    "total_commits_search": 17,
    "contributions_total": 25,
    # (date, count) - every non-zero day in the last year, from the page tooltips
    "active_days": [
        ("2026-01-26", 1), ("2026-09-18", 1), ("2026-09-19", 3),
        ("2026-11-06", 4), ("2026-11-10", 3), ("2026-11-11", 4),
        ("2026-11-12", 5), ("2026-11-26", 1), ("2026-12-01", 3),
    ],
    "languages_bytes": {"Python": 139817, "JavaScript": 92734, "HTML": 88029,
                        "CSS": 77429, "Batchfile": 414},
    "repos": [
        {"name": "portfolio-chatbot", "language": "Python", "stars": 0,
         "updated": "2026-11-06"},
        {"name": "Youtube-seo-assistant", "language": "JavaScript", "stars": 0,
         "updated": "2026-11-10"},
        {"name": "scrapepilot-ai", "language": "Python", "stars": 0,
         "updated": "2026-11-12"},
        {"name": "Mailcraft-ai", "language": "JavaScript", "stars": 0,
         "updated": "2026-11-12"},
        {"name": "Delicious-Bites-21", "language": "HTML", "stars": 0,
         "updated": "2026-09-19"},
        {"name": "Delicious-Bites-", "language": None, "stars": 0,
         "updated": "2026-09-18"},
        {"name": "bilalsh7310-glitch", "language": None, "stars": 0,
         "updated": "2026-12-01"},
    ],
}

PROJECTS = [
    {"repo": "portfolio-chatbot", "name": "Sage — Portfolio Chatbot",
     "desc": "AI agent / chatbot for a portfolio. Edit your details in one file and it answers as you.",
     "tech": "Flask + OpenRouter"},
    {"repo": "Youtube-seo-assistant", "name": "TubeRank AI — YouTube SEO Assistant",
     "desc": "Turns a video topic or script into titles, description, keywords, tags, hashtags, thumbnail ideas, Shorts scripts and an SEO score.",
     "tech": "Flask + OpenRouter"},
    {"repo": "scrapepilot-ai", "name": "ScrapePilot AI",
     "desc": "Real website scraping and data extraction. Enter a URL, get titles, headings, links and page data in one dashboard — no fake results.",
     "tech": "Python + Flask"},
    {"repo": "Mailcraft-ai", "name": "MailCraft AI",
     "desc": "Flask app that writes, replies to and polishes emails with AI. 5 modes, 6 tones, 10 languages.",
     "tech": "Flask + OpenRouter"},
]

# Real tools only - each used once. No invented tools.
TOOLS = [
    ("Python", "python", "#3776AB"), ("JavaScript", "javascript", "#F7DF1E"),
    ("Flask", "flask", "#F3EEE7"), ("HTML", "html5", "#E34F26"),
    ("CSS", "css3", "#1572B6"), ("Git", "git", "#F05032"),
    ("OpenRouter", None, "#FF8A3D"), ("Google Search Console", "googlesearchconsole", "#4285F4"),
    ("Google Analytics", "googleanalytics", "#E37400"),
    ("Ahrefs", None, "#FF8A3D"), ("SEMrush", "semrush", "#FF642D"),
]

ROLES = ["SEO Specialist", "AI Agent Developer", "Chatbot Developer", "Freelancer"]

CHAT = [
    ("Who is Bilal?",
     "SEO Executive from Lahore — I help businesses rank on Google and AI search."),
    ("What do you build?",
     "AI agents and chatbots with Python and Flask — like Sage, my portfolio chatbot."),
    ("Which SEO do you do?",
     "Keyword research, on-page, off-page, link building and local SEO."),
    ("What about AI search?",
     "AEO, AIO and GEO — so brands show up in AI answers too."),
    ("Your best projects?",
     "TubeRank AI, ScrapePilot AI and MailCraft AI — all on my GitHub."),
    ("Where are you based?",
     "Lahore, Pakistan — working with clients in the UK, Dubai and Pakistan."),
    ("What are you learning?",
     "Building AI agents, chatbots & SEO automation."),
    ("How can I reach you?",
     "Email me at bsheikh3535@gmail.com — or DM me on LinkedIn."),
]

# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": "bilalsh7310-glitch-profile-readme-generator",
        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_live_data():
    """Fetch real public data. Raises on any failure -> caller uses SNAPSHOT."""
    user = json.loads(http_get(f"https://api.github.com/users/{USERNAME}"))
    repos = json.loads(http_get(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100"))
    langs = {}
    for repo in repos:
        try:
            data = json.loads(http_get(repo["languages_url"]))
        except Exception:
            data = {}
        for lang, n in data.items():
            langs[lang] = langs.get(lang, 0) + n
    prs = json.loads(http_get(
        "https://api.github.com/search/issues?q=author:"
        f"{USERNAME}+type:pr"))["total_count"]
    issues = json.loads(http_get(
        "https://api.github.com/search/issues?q=author:"
        f"{USERNAME}+type:issue"))["total_count"]
    commits = json.loads(http_get(
        "https://api.github.com/search/commits?q=author:"
        f"{USERNAME}"))["total_count"]
    # Contributions calendar: public profile page, tooltip text per active day.
    page = http_get(f"https://github.com/users/{USERNAME}/contributions",
                    timeout=25).decode("utf-8", "ignore")
    total_m = re.search(r"(\d+)\s+contributions\s+in the last year", page)
    total = int(total_m.group(1)) if total_m else 0
    tips = re.findall(r"(\d+) contributions? on ([A-Za-z]+ \d+(?:st|nd|rd|th)?)", page)
    months = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5,
              "June": 6, "July": 7, "August": 8, "September": 9, "October": 10,
              "November": 11, "December": 12}
    active = []
    for count, label in tips:
        parts = label.replace("st", "").replace("nd", "").replace("rd", "") \
            .replace("th", "").split()
        month = months[parts[0]]
        day = int(parts[1])
        # All tip dates fall in the last-year window; year is 2026 for every
        # active day on this profile (account created Jan 2026).
        active.append((f"2026-{month:02d}-{day:02d}", int(count)))
    active.sort()
    if total == 0 or sum(c for _, c in active) != total:
        raise ValueError("contribution data did not reconcile")
    return {
        "source": "live",
        "name": user.get("name") or NAME,
        "bio": user.get("bio") or "",
        "company": user.get("company") or "",
        "public_repos": user["public_repos"],
        "followers": user["followers"],
        "following": user["following"],
        "created_at": user["created_at"],
        "total_stars": sum(r.get("stargazers_count", 0) for r in repos),
        "total_forks": sum(r.get("forks_count", 0) for r in repos),
        "total_prs": prs,
        "total_issues": issues,
        "total_commits_search": commits,
        "contributions_total": total,
        "active_days": active,
        "languages_bytes": langs,
        "repos": [{"name": r["name"], "language": r.get("language"),
                   "stars": r.get("stargazers_count", 0),
                   "updated": r["updated_at"][:10]} for r in repos],
    }


def get_data():
    try:
        data = fetch_live_data()
        print("data source: live GitHub API + contributions page")
    except Exception as exc:  # noqa: BLE001 - any live failure -> snapshot
        print(f"live fetch failed ({exc}); using REAL snapshot from 2026-12-01")
        data = dict(SNAPSHOT)
        data["source"] = "snapshot-2026-12-01"
    return data


# ---------------------------------------------------------------------------
# Fonts: subset with fontTools, embed as base64 WOFF data URIs
# ---------------------------------------------------------------------------

FONT_FILES = {
    "Bricolage": {500: "bricolage-500.woff2", 700: "bricolage-700.woff2",
                  800: "bricolage-800.woff2"},
    "Fragment": {400: "fragment-400.woff2"},
}
FONT_URLS = {
    "bricolage-500.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5/files/bricolage-grotesque-latin-500-normal.woff2",
    "bricolage-700.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5/files/bricolage-grotesque-latin-700-normal.woff2",
    "bricolage-800.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5/files/bricolage-grotesque-latin-800-normal.woff2",
    "fragment-400.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5/files/fragment-mono-latin-400-normal.woff2",
}

_fonts_b64 = {}
_fonts_tt = {}


def load_fonts(used_chars):
    """Subset each font to exactly the characters used; store base64 + TTFont."""
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
    except Exception as exc:  # noqa: BLE001
        print(f"fontTools unavailable ({exc}); using fallback font stacks")
        return
    os.makedirs(FONTS_DIR, exist_ok=True)
    for family, weights in FONT_FILES.items():
        for weight, fname in weights.items():
            path = os.path.join(FONTS_DIR, fname)
            if not os.path.exists(path):
                try:
                    req = urllib.request.Request(
                        FONT_URLS[fname], headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=25) as r:
                        open(path, "wb").write(r.read())
                except Exception as exc:  # noqa: BLE001
                    print(f"could not download {fname}: {exc}")
                    continue
            try:
                options = subset.Options()
                options.flavor = "woff2"
                font = subset.load_font(path, options)
                subsetter = subset.Subsetter(options)
                subsetter.populate(text="".join(sorted(used_chars)))
                subsetter.subset(font)
                tmp = path + ".subset.woff2"
                font.save(tmp)
                with open(tmp, "rb") as f:
                    _fonts_b64[(family, weight)] = base64.b64encode(f.read()).decode()
                os.remove(tmp)
                _fonts_tt[(family, weight)] = TTFont(path)
            except Exception as exc:  # noqa: BLE001
                print(f"could not subset {fname}: {exc}")


def font_face_css():
    if not _fonts_b64:
        return ""
    css = ""
    for (family, weight), b64 in sorted(_fonts_b64.items()):
        css += ("@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
                "font-display:swap;src:url(data:font/woff2;base64,%s) "
                "format('woff2');}\n" % (family, weight, b64))
    return css


def text_width(text, family, weight, size_px):
    """Width in px measured from the font's hmtx table (exact layout)."""
    font = _fonts_tt.get((family, weight))
    if font is None:
        return len(text) * size_px * 0.55  # fallback estimate
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    units = font["head"].unitsPerEm
    total = 0
    for ch in text:
        code = cmap.get(ord(ch))
        if code is None:
            total += hmtx[".notdef"][0]
        else:
            total += hmtx[code][0]
    return total * size_px / units


def fit_size(text, family, weight, max_size, max_width):
    """Largest size <= max_size at which text fits max_width, else max_size."""
    size = max_size
    while size > 8 and text_width(text, family, weight, size) > max_width:
        size -= 1
    return size


# ---------------------------------------------------------------------------
# SVG helpers
# ---------------------------------------------------------------------------

def esc(text):
    return xml_escape(str(text))


def icon_svg(name, size, color=None, x=0, y=0):
    """Render a simple-icons path (24x24 viewBox) at (x, y)."""
    with open(ICONS_PATH) as f:
        icons = json.load(f)["icons"]
    entry = icons.get(name)
    if not entry:
        return ""
    fill = color or "#F3EEE7"
    scale = size / 24.0
    return ('<g transform="translate(%d %d) scale(%s)"><path fill="%s" d="%s"/></g>'
            % (x, y, scale, fill, entry["path"]))


def monogram(text, cx, cy, r, bg, fg, size=13):
    return ('<g><circle cx="%d" cy="%d" r="%d" fill="%s"/>'
            '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="%d" '
            'font-weight="700" fill="%s" text-anchor="middle" '
            'dominant-baseline="central">%s</text></g>'
            % (cx, cy, r, bg, cx, cy + 1, size, fg, esc(text)))


def base_style(extra=""):
    """Shared <style>: fonts, reduced-motion, animation defaults."""
    anim = "" if STATIC else extra
    return ("<style>\n%s\n"
            "@media (prefers-reduced-motion: reduce){*{animation:none!important;}}\n"
            "%s\n</style>" % (font_face_css(), anim))


def svg_open(width, height, style):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img">\n%s\n'
            '<rect width="%d" height="%d" rx="18" fill="%s" stroke="%s" '
            'stroke-width="1"/>\n'
            % (width, height, width, height, style, width, height, BG, BORDER))


def card_title(x, y, label, color=TANGERINE):
    return ('<text x="%d" y="%d" font-family="Fragment, monospace" font-size="15" '
            'letter-spacing="2" fill="%s">%s</text>'
            % (x, y, color, esc(label.upper())))


def heat_color(level):
    return ["#26292E", "#5C3A1E", "#8A4B1F", "#C96A24", "#FF8A3D"][min(level, 4)]


def level_for_count(count):
    if count == 0:
        return 0
    if count <= 1:
        return 1
    if count <= 2:
        return 2
    if count <= 4:
        return 3
    return 4

# ---------------------------------------------------------------------------
# Contribution maths (all from real fetched data)
# ---------------------------------------------------------------------------

def contribution_maps(data):
    """Return (by_date dict, total, busiest (date,count), current_streak,
    longest_streak (days, start, end), last60_total)."""
    by_date = {d: c for d, c in data["active_days"]}
    total = data["contributions_total"]
    busiest = max(data["active_days"], key=lambda t: t[1]) if data["active_days"] else (None, 0)
    dates = sorted(by_date)
    # streaks over consecutive calendar days
    def streaks():
        best, cur = (0, None, None), (0, None, None)
        prev = None
        run = 0
        run_start = None
        for ds in dates:
            d = datetime.date.fromisoformat(ds)
            if prev is not None and (d - prev).days == 1:
                run += 1
            else:
                run, run_start = 1, d
            if run > best[0]:
                best = (run, run_start, d)
            prev = d
        # current streak: ends on the latest active day if it is today/yesterday
        today = datetime.date(2026, 12, 1)
        last = datetime.date.fromisoformat(dates[-1]) if dates else None
        cur_len = 0
        if last is not None and (today - last).days <= 1:
            cur_len = 1
            d = last
            while (d - datetime.timedelta(days=1)).isoformat() in by_date:
                d -= datetime.timedelta(days=1)
                cur_len += 1
        return best, cur_len, last
    (best_len, best_start, best_end), cur_len, last = streaks()
    start60 = datetime.date(2026, 12, 1) - datetime.timedelta(days=59)
    last60 = sum(c for ds, c in by_date.items()
                 if datetime.date.fromisoformat(ds) >= start60)
    return {
        "by_date": by_date, "total": total, "busiest": busiest,
        "current_streak": cur_len, "longest": (best_len, best_start, best_end),
        "last60_total": last60, "last_active": last,
    }


def weekly_bars(data):
    """Aggregate contributions into 52 ISO weeks (for the header halo)."""
    weeks = [0] * 52
    end = datetime.date(2026, 12, 1)
    start = end - datetime.timedelta(days=51 * 7 + 6)
    for ds, c in data["active_days"]:
        d = datetime.date.fromisoformat(ds)
        idx = (d - start).days // 7
        if 0 <= idx < 52:
            weeks[idx] += c
    return weeks


# ---------------------------------------------------------------------------
# Avatar tiles (450 tiles sampled from the real photo)
# ---------------------------------------------------------------------------

def avatar_tiles():
    """Sample the avatar into an 18x25 = 450 tile grid. Returns (tiles, b64)."""
    try:
        from PIL import Image
        import io
        if not os.path.exists(AVATAR_PATH):
            try:
                req = urllib.request.Request(
                    "https://avatars.githubusercontent.com/bilalsh7310-glitch",
                    headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    open(AVATAR_PATH, "wb").write(r.read())
            except Exception as exc:  # noqa: BLE001
                print(f"avatar download failed: {exc}")
                return [], None
        img = Image.open(AVATAR_PATH).convert("RGB").resize((18, 25))
        with open(AVATAR_PATH, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        tiles = []
        for row in range(25):
            for col in range(18):
                r, g, b = img.getpixel((col, row))
                tiles.append((col, row, "#%02x%02x%02x" % (r, g, b)))
        return tiles, b64
    except Exception as exc:  # noqa: BLE001
        print(f"avatar tiling failed: {exc}")
        return [], None


# ---------------------------------------------------------------------------
# Card 1 - Header
# ---------------------------------------------------------------------------

def build_header(data, stats, tiles, avatar_b64):
    W, H = 1280, 560
    cx, cy, R = 230, 250, 132  # avatar centre / radius
    weeks = weekly_bars(data)
    # -- halo: 52 radial bars around the avatar ---------------------------
    halo = []
    for i, count in enumerate(weeks):
        ang = (i / 52.0) * 2 * math.pi - math.pi / 2
        level = level_for_count(count)
        length = 10 + level * 7
        x1 = cx + (R + 16) * math.cos(ang)
        y1 = cy + (R + 16) * math.sin(ang)
        x2 = cx + (R + 16 + length) * math.cos(ang)
        y2 = cy + (R + 16 + length) * math.sin(ang)
        halo.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                    'stroke-width="5" stroke-linecap="round" opacity="%s"/>'
                    % (x1, y1, x2, y2, heat_color(level),
                       "0.35" if level == 0 else "0.95"))
    # -- orbiting tech logos ----------------------------------------------
    orbit_names = [("python", None), ("javascript", None), ("flask", None),
                   ("html5", None), ("css3", None), ("git", None),
                   (None, "OR"), ("googlesearchconsole", None)]
    orbit = []
    for i, (icon, mono) in enumerate(orbit_names):
        ang = (i / 8.0) * 2 * math.pi
        ox = cx + (R + 58) * math.cos(ang)
        oy = cy + (R + 58) * math.sin(ang)
        if STATIC:
            body = (icon_svg(icon, 26, "#F3EEE7", -13, -13) if icon else
                    monogram("OR", 0, 0, 15, TANGERINE, "#0F1012", 11))
            orbit.append('<g transform="translate(%.0f %.0f)">%s</g>' % (ox, oy, body))
        else:
            body = (icon_svg(icon, 26, "#F3EEE7", -13, -13) if icon else
                    monogram("OR", 0, 0, 15, TANGERINE, "#0F1012", 11))
            orbit.append(
                '<g class="orbit-item" style="animation-delay:%ss">'
                '<g transform="translate(%.0f %.0f)"><circle r="21" fill="%s" '
                'stroke="%s"/>%s</g></g>'
                % (-(i * 1.75), ox, oy, DARK_CARD, BORDER, body))
    # -- avatar tiles + photo ----------------------------------------------
    # STATIC=1 renders the loop's final frame: tiles faded out, photo visible.
    avatar = ""
    if tiles and avatar_b64:
        tile_rects = []
        if not STATIC:  # final frame: tiles faded out, photo visible
            tile_size = (2 * R) / 18.0
            for idx, (col, row, color) in enumerate(tiles):
                tx = cx - R + col * tile_size
                ty = cy - R + row * tile_size
                dx = ((idx * 37) % 90) - 45
                dy = ((idx * 53) % 90) - 45
                delay = (idx % 45) * 0.02
                tile_rects.append(
                    '<rect class="tile" style="--dx:%dpx;--dy:%dpx;--dl:%ss" '
                    'x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                    % (dx, dy, delay, tx, ty, tile_size + 0.6, tile_size + 0.6,
                       color))
        avatar = (
            '<defs><clipPath id="avclip"><circle cx="%d" cy="%d" r="%d"/>'
            '</clipPath></defs>'
            '<image class="avatar-photo" href="data:image/jpeg;base64,%s" '
            'x="%d" y="%d" width="%d" height="%d" clip-path="url(#avclip)"/>'
            '<g clip-path="url(#avclip)">%s</g>'
            % (cx, cy, R, avatar_b64, cx - R, cy - R, 2 * R, 2 * R,
               "".join(tile_rects)))
    else:
        avatar = monogram("BS", cx, cy, R, HEADER_BG, TEXT, 64)
    # -- stats --------------------------------------------------------------
    stats_row = [
        ("Followers", str(data["followers"])),
        ("Stars", str(data["total_stars"])),
        ("Repos", str(data["public_repos"])),
        ("Contributions", str(stats["total"])),
    ]
    stat_bits = []
    sx = 480
    for label, value in stats_row:
        stat_bits.append(
            '<text x="%d" y="452" font-family="Bricolage, sans-serif" '
            'font-size="34" font-weight="800" fill="%s">%s</text>'
            '<text x="%d" y="478" font-family="Fragment, monospace" font-size="13" '
            'fill="%s">%s</text>'
            % (sx, TEXT, esc(value), sx, MUTED, esc(label)))
        sx += 190
    # -- typewriter roles ----------------------------------------------------
    roles = ""
    if STATIC:
        roles = ('<text x="480" y="238" font-family="Fragment, monospace" '
                 'font-size="26" fill="%s">%s</text>'
                 % (BUTTER, esc(ROLES[0])))
    else:
        for i, role in enumerate(ROLES):
            roles += ('<text class="role" style="animation-delay:%ds" x="480" '
                      'y="238" font-family="Fragment, monospace" font-size="26" '
                      'fill="%s">%s▋</text>' % (i * 4, BUTTER, esc(role)))
    style = base_style("""
@keyframes spin{to{transform:rotate(360deg)}}
.spin{animation:spin 14s linear infinite;transform-origin:230px 250px}
@keyframes orbit{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
.orbit-item{animation:orbit 28s linear infinite;transform-origin:230px 250px}
@keyframes tileCycle{0%{opacity:0;transform:translate(var(--dx),var(--dy))}5%{opacity:1;transform:translate(0,0)}10%{opacity:1}15%{opacity:0}100%{opacity:0}}
.tile{animation:tileCycle 14s ease-in-out infinite;animation-delay:var(--dl)}
/* Photo stays fully visible at all times (opacity 1, no fade-out):
   previously photoCycle hid the photo at the start/end of every 14s loop,
   so in static views it showed an empty dark-blue circle and in the
   animation it stayed pixelated behind the tiles most of the time. */
.avatar-photo{opacity:1}
@keyframes roleCycle{0%{opacity:0}3%{opacity:1}22%{opacity:1}25%{opacity:0}100%{opacity:0}}
.role{opacity:0;animation:roleCycle 16s linear infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.status-dot{animation:pulse 2s ease-in-out infinite}
""")
    parts = [svg_open(W, H, style)]
    parts.append(
        '<defs><linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="%s"/><stop offset=".5" stop-color="%s"/>'
        '<stop offset="1" stop-color="%s"/></linearGradient></defs>'
        % (TANGERINE, BUTTER, SAGE))
    parts.append('<circle class="spin" cx="%d" cy="%d" r="%d" fill="none" '
                 'stroke="url(#ring)" stroke-width="5" stroke-dasharray="10 6"/>'
                 % (cx, cy, R + 8))
    parts.append("".join(halo))
    parts.append(avatar)
    parts.append("".join(orbit))
    parts.append(
        '<g><circle cx="%d" cy="%d" r="16" fill="%s" stroke="%s"/>'
        '<circle class="status-dot" cx="%d" cy="%d" r="6" fill="#3ECF6B"/></g>'
        '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="13" '
        'fill="%s">online</text>'
        % (cx + 96, cy - 96, DARK_CARD, BORDER, cx + 96, cy - 96,
           cx + 120, cy - 91, MUTED))
    parts.append(
        '<text x="480" y="108" font-family="Fragment, monospace" font-size="20" '
        'fill="%s">[github $ whoami]</text>' % MUTED)
    parts.append(
        '<text x="480" y="182" font-family="Bricolage, sans-serif" font-size="70" '
        'font-weight="800" fill="%s">%s</text>' % (TEXT, esc(NAME)))
    parts.append(roles)
    lines = [
        ("📍", LOCATION + "  •  " + COLLEGE),
        ("🎓", DEGREE),
        ("🌱", "Learning: " + LEARNING),
    ]
    ly = 292
    for icon, text in lines:
        parts.append(
            '<text x="480" y="%d" font-family="Bricolage, sans-serif" '
            'font-size="19" fill="%s">%s  %s</text>'
            % (ly, TEXT, icon, esc(text)))
        ly += 34
    parts.append(
        '<text x="480" y="416" font-family="Fragment, monospace" font-size="13" '
        'letter-spacing="2" fill="%s">%s</text>'
        % (MUTED, esc("FOLLOWERS  •  STARS  •  REPOS  •  CONTRIBUTIONS (LAST YEAR)")))
    parts.append("".join(stat_bits))
    parts.append(
        '<text x="480" y="528" font-family="Fragment, monospace" font-size="13" '
        'fill="%s">Data: GitHub public API + contributions page • %s</text>'
        % (MUTED, esc(data["source"])))
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Card 2 - About as a chat app
# ---------------------------------------------------------------------------

def build_about(data):
    # 8 Q/A pairs x 104px + 150px header = 982px content -> H = 1000
    W, H = 1280, 1000
    if STATIC:
        css = ""
    else:
        rules = []
        for i in range(len(CHAT)):
            appear = 2 + i * 2.5
            rules.append(
                ".b%d{opacity:0;animation:b%d 22s linear infinite}"
                "@keyframes b%d{0%%{opacity:0}%.1f%%{opacity:1}96%%{opacity:1}"
                "100%%{opacity:0}}" % (i, i, i, appear / 22 * 100))
            rules.append(
                ".t%d{opacity:0;animation:t%d 22s linear infinite}"
                "@keyframes t%d{0%%{opacity:0}%.1f%%{opacity:1}%.1f%%{opacity:0}"
                "100%%{opacity:0}}" % (i, i, i, max(0, appear - 1.2) / 22 * 100,
                                        appear / 22 * 100))
        css = "\n".join(rules) + (
            "\n@keyframes dotBounce{0%,100%{transform:translateY(0)}50%"
            "{transform:translateY(-4px)}}"
            ".dot{animation:dotBounce 1s ease-in-out infinite}")
    style = base_style(css)
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 48, "About — ask me anything"))
    # chat header
    parts.append(
        '<rect x="40" y="66" width="1200" height="54" rx="12" fill="%s"/>'
        '<circle cx="72" cy="93" r="16" fill="%s"/>'
        '<text x="72" y="98" font-family="Bricolage, sans-serif" font-size="15" '
        'font-weight="800" fill="#0F1012" text-anchor="middle">B</text>'
        '<text x="98" y="90" font-family="Bricolage, sans-serif" font-size="18" '
        'font-weight="700" fill="%s">Bilal Sheikh</text>'
        '<circle cx="98" cy="106" r="4" fill="#3ECF6B"/>'
        '<text x="110" y="110" font-family="Fragment, monospace" font-size="12" '
        'fill="%s">online — usually replies in a comment</text>'
        % (HEADER_BG, TANGERINE, TEXT, MUTED))
    y = 150
    for i, (q, a) in enumerate(CHAT):
        # question bubble (left, grey)
        q_w = min(760, text_width(q, "Bricolage", 500, 18) + 56)
        parts.append(
            '<g class="b%d"><rect x="40" y="%d" width="%d" height="40" rx="20" '
            'fill="#26292E"/><text x="64" y="%d" font-family="Bricolage, '
            'sans-serif" font-size="18" fill="%s">%s</text></g>'
            % (i, y, q_w, y + 26, TEXT, esc(q)))
        # typing indicator + answer bubble (right, tangerine)
        a_w = min(820, text_width(a, "Bricolage", 500, 18) + 56)
        ax = 1240 - a_w
        dots = "".join(
            '<circle class="dot" style="animation-delay:%ss" cx="%d" cy="%d" '
            'r="4" fill="%s"/>' % (j * 0.15, ax - 52 + j * 14, y + 66, MUTED)
            for j in range(3))
        parts.append('<g class="t%d">%s</g>' % (i, dots))
        parts.append(
            '<g class="b%d"><rect x="%d" y="%d" width="%d" height="40" rx="20" '
            'fill="%s"/><text x="%d" y="%d" font-family="Bricolage, sans-serif" '
            'font-size="18" fill="#0F1012">%s</text></g>'
            % (i, ax, y + 48, a_w, TANGERINE, ax + 24, y + 74, esc(a)))
        y += 104
        if y > H - 60:
            break
    parts.append("</svg>")
    return "".join(parts)

# ---------------------------------------------------------------------------
# Card 3 - Tech Stack (real tools only, on tilted 3D rings)
# ---------------------------------------------------------------------------

def build_tech_stack(data):
    W, H = 1280, 560
    cx, cy = 640, 300
    rings = [
        {"rx": 520, "ry": 150, "dur": 36, "items": [0, 1, 2, 3]},
        {"rx": 380, "ry": 105, "dur": 28, "items": [4, 5, 6, 7]},
        {"rx": 240, "ry": 70, "dur": 20, "items": [8, 9, 10]},
    ]
    style = base_style("""
@keyframes ringSpin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
.ring{animation:ringSpin 36s linear infinite;transform-origin:640px 300px}
.ring-rev{animation:ringSpin 28s linear infinite reverse;transform-origin:640px 300px}
.ring-fast{animation:ringSpin 20s linear infinite;transform-origin:640px 300px}
""")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 48, "Tech stack — the tools I actually use"))
    # centre: half-clipped gradient ring + 52-bar halo (same weekly data)
    weeks = weekly_bars(data)
    parts.append(
        '<defs><linearGradient id="ring2" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="%s"/><stop offset=".5" stop-color="%s"/>'
        '<stop offset="1" stop-color="%s"/></linearGradient></defs>'
        % (TANGERINE, BUTTER, SAGE))
    parts.append(
        '<circle cx="%d" cy="%d" r="118" fill="none" stroke="url(#ring2)" '
        'stroke-width="10"/><rect x="522" y="300" width="236" height="120" '
        'fill="%s"/>' % (cx, cy, BG))
    for i, count in enumerate(weeks):
        ang = (i / 52.0) * 2 * math.pi - math.pi / 2
        level = level_for_count(count)
        x1 = cx + 132 * math.cos(ang)
        y1 = cy + 132 * math.sin(ang)
        x2 = cx + (132 + 8 + level * 6) * math.cos(ang)
        y2 = cy + (132 + 8 + level * 6) * math.sin(ang)
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="4" stroke-linecap="round" opacity="%s"/>'
                     % (x1, y1, x2, y2, heat_color(level),
                        "0.35" if level == 0 else "0.95"))
    parts.append(
        '<text x="640" y="302" font-family="Bricolage, sans-serif" font-size="26" '
        'font-weight="800" fill="%s" text-anchor="middle">%d tools</text>'
        '<text x="640" y="326" font-family="Fragment, monospace" font-size="13" '
        'fill="%s" text-anchor="middle">no filler, only what I use</text>'
        % (TEXT, len(TOOLS), MUTED))
    # rings with items riding ellipse paths via SMIL animateMotion
    cls = ["ring", "ring-rev", "ring-fast"]
    for ri, ring in enumerate(rings):
        rx, ry = ring["rx"], ring["ry"]
        path_id = f"ringpath{ri}"
        parts.append(
            '<defs><path id="%s" d="M %d %d a %d %d 0 1 0 %d 0 a %d %d 0 1 0 '
            '-%d 0" fill="none"/></defs>'
            '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" '
            'stroke-width="1.5" stroke-dasharray="4 6"/>'
            % (path_id, cx - rx, cy, rx, ry, 2 * rx, rx, ry, 2 * rx,
               cx, cy, rx, ry, BORDER))
        for k, ti in enumerate(ring["items"]):
            name, icon, color = TOOLS[ti]
            frac = k / len(ring["items"])
            if icon:
                inner = icon_svg(icon, 22, "#F3EEE7", -11, -11)
            else:
                inner = ('<text x="0" y="4" font-family="Fragment, monospace" '
                         'font-size="10" font-weight="700" fill="#0F1012" '
                         'text-anchor="middle">%s</text>'
                         % {"OpenRouter": "OR", "Ahrefs": "Ah"}[name])
            label = {"Google Search Console": "Search Console",
                     "Google Analytics": "Analytics"}.get(name, name)
            if len(label) > 14:
                label = label.split()[0]
            if STATIC:
                ang = frac * 2 * math.pi
                ix = cx + rx * math.cos(ang)
                iy = cy + ry * math.sin(ang)
                parts.append(
                    '<g transform="translate(%.0f %.0f)"><circle r="20" fill="%s" '
                    'stroke="%s"/>%s<text y="36" font-family="Fragment, monospace" '
                    'font-size="11" fill="%s" text-anchor="middle">%s</text></g>'
                    % (ix, iy, DARK_CARD, BORDER, inner, MUTED, esc(label)))
            else:
                parts.append(
                    '<g><circle r="20" fill="%s" stroke="%s">'
                    '<animateMotion dur="%ds" repeatCount="indefinite" '
                    'begin="%ss"><mpath href="#%s"/></animateMotion></circle>'
                    '<g>%s<text y="36" font-family="Fragment, monospace" '
                    'font-size="11" fill="%s" text-anchor="middle">%s</text>'
                    '<animateMotion dur="%ds" repeatCount="indefinite" '
                    'begin="%ss"><mpath href="#%s"/></animateMotion></g></g>'
                    % (DARK_CARD, BORDER, ring["dur"], -frac * ring["dur"],
                       path_id, inner, MUTED, esc(label),
                       ring["dur"], -frac * ring["dur"], path_id))
    # languages by bytes (real, from the repos API)
    langs = data["languages_bytes"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:4]
    lx, ly = 40, 500
    parts.append(
        '<text x="40" y="%d" font-family="Fragment, monospace" font-size="13" '
        'fill="%s">Languages by bytes across my public repos (real):</text>'
        % (ly, MUTED))
    lx = 40
    for lang, n in top:
        pct = 100.0 * n / total
        label = "%s %.1f%%" % (lang, pct)
        parts.append(
            '<text x="%d" y="%d" font-family="Bricolage, sans-serif" '
            'font-size="16" font-weight="700" fill="%s">%s</text>'
            % (lx, ly + 28, TEXT, esc(label)))
        lx += int(text_width(label, "Bricolage", 700, 16)) + 36
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Card 4 - Streak (half card, 630px)
# ---------------------------------------------------------------------------

def build_streak(data, stats):
    W, H = 630, 300
    total = stats["total"]
    cur = stats["current_streak"]
    longest, lstart, lend = stats["longest"]
    busiest_date, busiest_n = stats["busiest"]
    style = base_style("""
@keyframes flame{0%,100%{transform:scale(1)}50%{transform:scale(1.12)}}
.flame{animation:flame 1.6s ease-in-out infinite;transform-origin:center;transform-box:fill-box}
""")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(36, 44, "Streak"))
    parts.append(
        '<text x="36" y="108" font-family="Bricolage, sans-serif" font-size="58" '
        'font-weight="800" fill="%s">%d</text>'
        '<text x="36" y="138" font-family="Fragment, monospace" font-size="14" '
        'fill="%s">total contributions • last year</text>'
        % (TEXT, total, MUTED))
    # drawn flame (no emoji: emoji glyph boxes overlap neighbouring text)
    parts.append(
        '<g class="flame"><g transform="translate(352 96) scale(1.5)">'
        '<path d="M0 -18 C7 -6 11 2 11 9 A11 11 0 1 1 -11 9 '
        'C-11 2 -7 -6 0 -18 Z" fill="%s"/></g></g>'
        '<text x="396" y="96" font-family="Bricolage, sans-serif" font-size="44" '
        'font-weight="800" fill="%s">%d day%s</text>'
        '<text x="396" y="122" font-family="Fragment, monospace" font-size="13" '
        'fill="%s">current streak</text>'
        % (TANGERINE, TANGERINE, cur, "" if cur == 1 else "s", MUTED))
    parts.append(
        '<text x="36" y="168" font-family="Bricolage, sans-serif" font-size="19" '
        'fill="%s">Longest streak: %d days</text>'
        '<text x="36" y="196" font-family="Fragment, monospace" font-size="14" '
        'fill="%s">%s → %s</text>'
        % (TEXT, longest, MUTED,
           lstart.strftime("%d %b %Y") if lstart else "—",
           lend.strftime("%d %b %Y") if lend else "—"))
    parts.append(
        '<text x="36" y="240" font-family="Bricolage, sans-serif" font-size="19" '
        'fill="%s">Busiest day: %d contributions</text>'
        '<text x="36" y="268" font-family="Fragment, monospace" font-size="14" '
        'fill="%s">%s</text>'
        % (TEXT, busiest_n, MUTED,
           datetime.date.fromisoformat(busiest_date).strftime("%d %b %Y")
           if busiest_date else "—"))
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Card 6 - Contribution Activity, last 60 days (half card, 630px)
# ---------------------------------------------------------------------------

def build_activity(data, stats):
    W, H = 630, 300
    by_date = stats["by_date"]
    end = datetime.date(2026, 12, 1)
    days = [end - datetime.timedelta(days=59 - i) for i in range(60)]
    counts = [by_date.get(d.isoformat(), 0) for d in days]
    peak = max(counts)
    peak_i = counts.index(peak)
    style = base_style("""
@keyframes rise{from{transform:translateY(24px);opacity:0}to{transform:translateY(0);opacity:1}}
.rise{animation:rise 1.2s ease-out both}
""")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(36, 44, "Activity — last 60 days"))
    parts.append(
        '<text x="594" y="44" font-family="Fragment, monospace" font-size="14" '
        'fill="%s" text-anchor="end">%d in 60 days</text>'
        % (MUTED, stats["last60_total"]))
    # isometric ribbon: each day is a 3D box; x advances, y recedes
    x0, y_base = 60, 252
    dx, dy = 8.6, 2.6
    max_h = 5
    faces = []
    ridge = []
    for i, c in enumerate(counts):
        h = (c / max_h) * 78 if c else 0
        bx = x0 + i * dx
        by = y_base - i * dy
        w, d = 7.4, 4.5  # box width / depth in px
        # top face (diamond), left face, right face
        top = [(bx, by - h), (bx + w, by - h - d), (bx + w * 2, by - h),
               (bx + w, by - h + d)]
        left = [(bx, by), (bx, by - h), (bx + w, by - h + d), (bx + w, by + d)]
        right = [(bx + w, by + d), (bx + w, by - h + d), (bx + w * 2, by - h),
                 (bx + w * 2, by)]
        if c:
            shade = ["#FFD45C", "#FFB84D", "#FF9A3D", "#FF8A3D"][min(c - 1, 3)] \
                if c <= 4 else BUTTER
            faces.append(
                '<polygon class="rise" style="animation-delay:%ss" points="%s" '
                'fill="%s" stroke="%s" stroke-width="0.5"/>'
                '<polygon class="rise" style="animation-delay:%ss" points="%s" '
                'fill="#8A4B1F" stroke="%s" stroke-width="0.5"/>'
                '<polygon class="rise" style="animation-delay:%ss" points="%s" '
                'fill="#5C3A1E" stroke="%s" stroke-width="0.5"/>'
                % (i * 0.02,
                   " ".join("%.1f,%.1f" % p for p in top), shade, BORDER,
                   i * 0.02,
                   " ".join("%.1f,%.1f" % p for p in left), BORDER,
                   i * 0.02,
                   " ".join("%.1f,%.1f" % p for p in right), BORDER))
        else:
            faces.append(
                '<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.5"/>'
                % (" ".join("%.1f,%.1f" % p for p in top), "#1B1D21", BORDER))
        ridge.append((bx + w, by - h - d))
    # floor grid
    for g in range(0, 61, 10):
        gx = x0 + g * dx
        gy = y_base - g * dy
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="1" opacity="0.5"/>'
                     % (gx, gy, gx + 14, gy + 9, BORDER))
    # draw back-to-front so front (earliest) boxes sit on top
    parts.append("".join(reversed(faces)))
    # dot riding the ridge via SMIL animateMotion
    if not STATIC and ridge:
        path = "M " + " L ".join("%.1f,%.1f" % p for p in ridge)
        parts.append(
            '<path id="ridgepath" d="%s" fill="none"/>'
            '<circle r="6" fill="%s" stroke="#0F1012" stroke-width="2">'
            '<animateMotion dur="12s" repeatCount="indefinite">'
            '<mpath href="#ridgepath"/></animateMotion></circle>' % (path, BUTTER))
    px, py = ridge[peak_i]
    parts.append(
        '<g><rect x="%.0f" y="%.0f" width="118" height="26" rx="13" fill="%s"/>'
        '<text x="%.0f" y="%.0f" font-family="Fragment, monospace" font-size="12" '
        'fill="#0F1012" text-anchor="middle">peak: %d on %s</text></g>'
        % (min(px - 40, 470), max(py - 44, 52), BUTTER, min(px + 19, 529),
           max(py - 26, 70), peak,
           days[peak_i].strftime("%d %b")))
    parts.append(
        '<text x="36" y="286" font-family="Fragment, monospace" font-size="12" '
        'fill="%s">%s → %s • 0 contributions shown as flat tiles</text>'
        % (MUTED, days[0].strftime("%d %b %Y"), days[-1].strftime("%d %b %Y")))
    parts.append("</svg>")
    return "".join(parts)

# ---------------------------------------------------------------------------
# Card 5 - Contribution Tetris (real 53x7 grid)
# ---------------------------------------------------------------------------

def build_tetris(data, stats):
    W, H = 1280, 480
    by_date = stats["by_date"]
    # Build the 53-week x 7-day grid ending 2026-12-01 (a Tuesday).
    end = datetime.date(2026, 12, 1)
    # grid columns start on the Sunday of the first week
    first_sunday = end - datetime.timedelta(days=52 * 7 + end.weekday() + 1)
    grid = []  # (col, row, date, count)
    for col in range(53):
        for row in range(7):
            d = first_sunday + datetime.timedelta(days=col * 7 + row)
            if d > end:
                continue
            grid.append((col, row, d, by_date.get(d.isoformat(), 0)))
    cell, gap = 13, 3
    pitch = cell + gap
    gx, gy = (W - 53 * pitch) // 2, 132
    if STATIC:
        css = ""
    else:
        rules = []
        for col, row, d, c in grid:
            if c == 0:
                continue
            delay = col * 0.12
            rules.append(
                ".c%d-%d{opacity:0;animation:drop%d-%d 10s ease-in infinite;"
                "animation-delay:%ss}"
                "@keyframes drop%d-%d{0%%{opacity:0;transform:translateY(-140px)}"
                "%.1f%%{opacity:1;transform:translateY(0)}82%%{opacity:1;"
                "transform:translateY(0) scale(1)}90%%{opacity:1;"
                "transform:translateY(0) scale(1.35)}97%%{opacity:0;"
                "transform:translateY(0) scale(.2)}100%%{opacity:0}}"
                % (col, row, col, row, delay, col, row,
                   min(8 + delay * 10 / 10, 30),))
        css = "\n".join(rules) + (
            "\n@keyframes craneMove{from{transform:translateX(0)}"
            "to{transform:translateX(%dpx)}}"
            ".crane{animation:craneMove 6.4s linear infinite}"
            "@keyframes pulseCell{0%%,100%%{opacity:1}50%%{opacity:.35}}"
            ".today{animation:pulseCell 1.6s ease-in-out infinite}"
            % (52 * pitch))
    style = base_style(css)
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 48, "Contribution Tetris — the real last year, block by block"))
    parts.append(
        '<text x="1240" y="48" font-family="Fragment, monospace" font-size="14" '
        'fill="%s" text-anchor="end">%d contributions • %d active days</text>'
        % (MUTED, stats["total"], len(stats["by_date"])))
    # rail + crane
    parts.append(
        '<line x1="%d" y1="86" x2="%d" y2="86" stroke="%s" stroke-width="4"/>'
        '<g class="crane"><g transform="translate(%d 86)">'
        '<rect x="-26" y="-12" width="52" height="14" rx="4" fill="%s"/>'
        '<line x1="0" y1="2" x2="0" y2="26" stroke="%s" stroke-width="2"/>'
        '<rect x="-9" y="26" width="18" height="12" rx="2" fill="%s"/>'
        '<rect x="-7" y="38" width="14" height="12" rx="2" fill="%s"/>'
        '</g></g>' % (gx, gx + 53 * pitch, BORDER, gx, BUTTER, MUTED, BUTTER, TANGERINE))
    # month labels (first day of each month in the grid)
    months_seen = {}
    for col, row, d, c in grid:
        if d.day <= 7 and d.month not in months_seen:
            months_seen[d.month] = col
    for month, col in months_seen.items():
        parts.append(
            '<text x="%d" y="118" font-family="Fragment, monospace" font-size="11" '
            'fill="%s">%s</text>'
            % (gx + col * pitch, MUTED,
               datetime.date(2026, month, 1).strftime("%b")))
    # weekday labels
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        parts.append(
            '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="11" '
            'fill="%s" text-anchor="end">%s</text>'
            % (gx - 10, gy + row * pitch + 10, MUTED, label))
    # cells
    for col, row, d, c in grid:
        x, y = gx + col * pitch, gy + row * pitch
        level = level_for_count(c)
        if c == 0:
            parts.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" '
                         'fill="#1B1D21"/>' % (x, y, cell, cell))
        else:
            cls = "c%d-%d" % (col, row)
            today_cls = " today" if d == end else ""
            parts.append(
                '<rect class="%s%s" x="%d" y="%d" width="%d" height="%d" rx="3" '
                'fill="%s"><title>%d contribution%s on %s</title></rect>'
                % (cls, today_cls, x, y, cell, cell, heat_color(level), c,
                   "" if c == 1 else "s", d.strftime("%d %b %Y")))
    # busiest-day tooltip
    bdate, bcount = stats["busiest"]
    bd = datetime.date.fromisoformat(bdate)
    bcol = (bd - first_sunday).days // 7
    brow = (bd - first_sunday).days % 7
    bx = gx + bcol * pitch
    by = gy + brow * pitch
    tip = "Busiest day: %d contributions • %s" % (bcount, bd.strftime("%d %b %Y"))
    tip_w = int(text_width(tip, "Fragment", 400, 12)) + 32
    tip_x = min(max(bx + 16 - tip_w // 2, 16), W - 16 - tip_w)
    parts.append(
        '<g><rect x="%d" y="%d" width="%d" height="28" rx="14" fill="%s"/>'
        '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="12" '
        'fill="#0F1012" text-anchor="middle">%s</text>'
        '<polygon points="%d,%d %d,%d %d,%d" fill="%s"/></g>'
        % (tip_x, by - 44, tip_w, BUTTER,
           tip_x + tip_w // 2, by - 25, esc(tip),
           bx + 6, by - 16, bx - 6, by - 16, bx, by - 4, BUTTER))
    # Less -> More legend
    lx = W - 260
    parts.append(
        '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="12" '
        'fill="%s">Less</text>' % (lx, H - 40, MUTED))
    for i in range(5):
        parts.append('<rect x="%d" y="%d" width="13" height="13" rx="3" fill="%s"/>'
                     % (lx + 42 + i * 17, H - 52, heat_color(i)))
    parts.append(
        '<text x="%d" y="%d" font-family="Fragment, monospace" font-size="12" '
        'fill="%s">More</text>' % (lx + 136, H - 40, MUTED))
    parts.append(
        '<text x="40" y="%d" font-family="Fragment, monospace" font-size="12" '
        'fill="%s">Today (%s) pulses • grid clears and rebuilds every 10s</text>'
        % (H - 40, MUTED, end.strftime("%d %b %Y")))
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Card 7 - Trophy Cabinet (7 trophies, thresholds from real numbers)
# ---------------------------------------------------------------------------

TROPHIES = [
    # (label, value, unit, tier, progress 0..1 to next tier, next label)
    ("Contributions", None, "contributions", "bronze", 0.25, "Silver at 100"),
    ("Stars", None, "stars", "locked", 0.0, "Bronze at 1 star"),
    ("Pull requests", None, "PRs", "locked", 0.0, "Bronze at 1 PR"),
    ("Repositories", None, "repos", "bronze", 0.70, "Silver at 10"),
    ("Followers", None, "followers", "locked", 0.0, "Bronze at 1 follower"),
    ("Issues", None, "issues", "locked", 0.0, "Bronze at 1 issue"),
    ("Account age", None, "on GitHub", "bronze", 0.83, "Silver at 1 year"),
]

TIER_COLORS = {
    "gold": ("#FFD45C", "#B8860B"),
    "silver": ("#EDEDF2", "#9A9AA2"),
    "bronze": ("#F0A868", "#8A5A2B"),
    "locked": ("#3A3D42", "#26292E"),
}


def build_trophies(data):
    W, H = 1280, 380
    values = {
        "Contributions": data["contributions_total"],
        "Stars": data["total_stars"],
        "Pull requests": data["total_prs"],
        "Repositories": data["public_repos"],
        "Followers": data["followers"],
        "Issues": data["total_issues"],
        "Account age": "~10 mo",
    }
    style = base_style("""
@keyframes sheen{from{transform:translateX(-30px)}to{transform:translateX(30px)}}
.sheen{animation:sheen 3s ease-in-out infinite alternate}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.floaty{animation:floaty 3s ease-in-out infinite}
""")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 48, "Trophy cabinet — ranked from real numbers"))
    parts.append(
        '<text x="1240" y="48" font-family="Fragment, monospace" font-size="13" '
        'fill="%s" text-anchor="end">locked trophies show 0 — nothing invented</text>'
        % MUTED)
    slot_w = 172
    x0 = 40
    for i, (label, _v, unit, tier, progress, nxt) in enumerate(TROPHIES):
        cx = x0 + i * slot_w + slot_w // 2
        top, bottom = TIER_COLORS[tier]
        value = values[label]
        # spotlight + pedestal
        parts.append(
            '<ellipse cx="%d" cy="300" rx="62" ry="12" fill="#17191D"/>'
            '<polygon points="%d,268 %d,268 %d,300 %d,300" fill="#1E222E" '
            'stroke="%s"/>'
            % (cx, cx - 46, cx + 46, cx + 58, cx - 58, BORDER))
        # trophy: cup + stem + base, floating
        parts.append(
            '<g class="floaty" style="animation-delay:%ss">'
            '<path d="M %d 96 h 64 v 34 a 32 32 0 0 1 -64 0 z" fill="url(#tg%d)"/>'
            '<path d="M %d 96 q -22 6 -16 26 q 5 16 20 12" fill="none" stroke="%s" '
            'stroke-width="5"/>'
            '<path d="M %d 96 q 22 6 16 26 q -5 16 -20 12" fill="none" stroke="%s" '
            'stroke-width="5"/>'
            '<rect x="%d" y="160" width="8" height="34" fill="%s"/>'
            '<rect x="%d" y="194" width="52" height="12" rx="3" fill="%s"/>'
            '<rect class="sheen" x="%d" y="96" width="10" height="66" fill="#FFFFFF" '
            'opacity="0.25"/>'
            '<text x="%d" y="130" font-family="Bricolage, sans-serif" font-size="15" '
            'font-weight="800" fill="#0F1012" text-anchor="middle">%s</text>'
            '</g>'
            % (-(i * 0.4), cx - 32, i, cx - 32, top, cx + 32, top,
               cx - 4, top, cx - 26, top, cx - 32,
               cx, tier.upper()))
        parts.append(
            '<defs><linearGradient id="tg%d" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="%s"/><stop offset=".5" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient></defs>'
            % (i, bottom, top, bottom))
        # value + label + progress to next tier
        parts.append(
            '<text x="%d" y="330" font-family="Bricolage, sans-serif" font-size="24" '
            'font-weight="800" fill="%s" text-anchor="middle">%s</text>'
            '<text x="%d" y="352" font-family="Fragment, monospace" font-size="12" '
            'fill="%s" text-anchor="middle">%s</text>'
            % (cx, TEXT, esc(str(value)), cx, MUTED, esc(label)))
        bar_x = cx - 56
        parts.append(
            '<rect x="%d" y="362" width="112" height="6" rx="3" fill="#26292E"/>'
            '<rect x="%d" y="362" width="%d" height="6" rx="3" fill="%s"/>'
            % (bar_x, bar_x, int(112 * progress), top))
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Card 9 - Tech-logo chips (4, each a real link) ; Card 10 - Link buttons (4)
# ---------------------------------------------------------------------------

def build_chips():
    W, H = 1280, 170
    chips = [
        ("Python", "python", "https://www.python.org/"),
        ("Flask", "flask", "https://flask.palletsprojects.com/"),
        ("OpenRouter", None, "https://openrouter.ai/"),
        ("Git", "git", "https://git-scm.com/"),
    ]
    style = base_style("""
@keyframes chipFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
.chip{animation:chipFloat 3s ease-in-out infinite}
""")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 44, "Favourite tools"))
    x = 40
    for i, (name, icon, url) in enumerate(chips):
        w = 200 if name != "OpenRouter" else 220
        inner = icon_svg(icon, 26, "#F3EEE7", 0, -13) if icon else \
            monogram("OR", 0, 0, 16, TANGERINE, "#0F1012", 11)
        parts.append(
            '<a href="%s"><g class="chip" style="animation-delay:%ss">'
            '<rect x="%d" y="64" width="%d" height="64" rx="32" fill="%s" '
            'stroke="%s"/><g transform="translate(%d 96)">%s</g>'
            '<text x="%d" y="104" font-family="Bricolage, sans-serif" '
            'font-size="20" font-weight="700" fill="%s">%s</text></g></a>'
            % (esc(url), -(i * 0.5), x, w, DARK_CARD, BORDER, x + 34, inner,
               x + 66, TEXT, esc(name)))
        x += w + 24
    parts.append("</svg>")
    return "".join(parts)


def build_links():
    W, H = 1280, 170
    links = [
        ("GitHub", "github", GITHUB_URL, "@bilalsh7310-glitch"),
        ("LinkedIn", "linkedin", LINKEDIN, "bilal-sheikh-4332b0404"),
        ("Instagram", "instagram", INSTAGRAM, "@bilal_seo_expert"),
        ("Email", "gmail", "mailto:" + EMAIL, EMAIL),
    ]
    style = base_style("")
    parts = [svg_open(W, H, style)]
    parts.append(card_title(40, 44, "Find me — 4 real links, nothing invented"))
    x = 40
    bw = 290
    for name, icon, url, handle in links:
        parts.append(
            '<a href="%s"><g><rect x="%d" y="64" width="%d" height="64" rx="16" '
            'fill="%s" stroke="%s"/>%s'
            '<text x="%d" y="90" font-family="Bricolage, sans-serif" font-size="19" '
            'font-weight="700" fill="%s">%s</text>'
            '<text x="%d" y="114" font-family="Fragment, monospace" font-size="12" '
            'fill="%s">%s</text>'
            '<rect x="%d" y="128" width="%d" height="3" rx="1.5" fill="%s" '
            'opacity="0.85"/></g></a>'
            % (esc(url), x, bw, DARK_CARD, BORDER,
               icon_svg(icon, 24, TANGERINE, x + 18, 84),
               x + 56, TEXT, esc(name), x + 56, MUTED, esc(handle),
               x + 18, bw - 36, TANGERINE))
        x += bw + 14
    parts.append("</svg>")
    return "".join(parts)


def build_footer():
    W, H = 1280, 96
    line = "Thanks for stopping by — let's build something that scales."
    text_w = int(text_width(line, "Fragment", 400, 22))
    x = (W - text_w) // 2
    if STATIC:
        css = ""
        cover = ""
    else:
        css = ("@keyframes reveal{from{width:%dpx}to{width:0}}"
               "@keyframes blink{0%%,49%%{opacity:1}50%%,100%%{opacity:0}}"
               ".cover{animation:reveal 3s steps(%d) 0.5s both}"
               ".cursor{animation:blink 1s step-end infinite}"
               % (text_w + 8, len(line)))
        cover = ('<rect class="cover" x="%d" y="24" width="%d" height="48" '
                 'fill="%s"/><rect class="cursor" x="%d" y="30" width="12" '
                 'height="34" fill="%s"/>'
                 % (x - 4, text_w + 8, BG, x - 2, TANGERINE))
    style = base_style(css)
    parts = [svg_open(W, H, style)]
    parts.append(
        '<text x="%d" y="58" font-family="Fragment, monospace" font-size="22" '
        'fill="%s">%s</text>%s'
        % (x, TEXT, esc(line), cover))
    parts.append("</svg>")
    return "".join(parts)

# ---------------------------------------------------------------------------
# README.md + preview.html
# ---------------------------------------------------------------------------

CARD_FILES = [
    ("header.svg", 100), ("about.svg", 100), ("tech-stack.svg", 100),
    ("streak.svg", 49), ("activity.svg", 49), ("tetris.svg", 100),
    ("trophies.svg", 100), ("chips.svg", 100), ("links.svg", 100),
    ("footer.svg", 100),
]


def build_readme(data):
    lines = [
        "<!-- Animated GitHub profile README for bilalsh7310-glitch.",
        "     Generated by profile/render.py — do not edit the SVGs by hand.",
        "     Data: GitHub public API + contributions page (%s)." % data["source"],
        "     Deliberately omitted: Competitive Programming card (no LeetCode /",
        "     CodeChef / GeeksforGeeks / HackerRank accounts verified) and the",
        "     Achievements card (no achievements verifiable for this account).",
        "     Link buttons: 4 real links only (GitHub, LinkedIn, Instagram,",
        "     Email) — no invented links. -->",
        "",
    ]
    for fname, width in CARD_FILES:
        if fname in ("streak.svg",):
            lines.append('<p align="center">')
            lines.append('  <img src="profile/cards/streak.svg" width="49%" />')
            continue
        if fname == "activity.svg":
            lines.append('  <img src="profile/cards/activity.svg" width="49%" />')
            lines.append('</p>')
            lines.append('')
            continue
        lines.append('<p align="center">')
        lines.append('  <img src="profile/cards/%s" width="%d%%" />' % (fname, width))
        lines.append('</p>')
        if fname == "header.svg":
            lines.append('<p align="center">')
            lines.append('  <img src="https://komarev.com/ghpvc/?username=bilalsh7310-glitch&color=FF8A3D&style=flat" alt="Profile views" />')
            lines.append('</p>')
        lines.append('')
    return "\n".join(lines)


def build_preview(data, stats):
    cards = "".join(
        '<h2>%s</h2><img src="profile/cards/%s" style="width:100%%;max-width:1280px"/>\n'
        % (fname.replace(".svg", ""), fname) for fname, _ in CARD_FILES)
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Animated profile README — preview (bilalsh7310-glitch)</title>
<style>body{background:#0B0C0E;color:#F3EEE7;font-family:system-ui,sans-serif;
margin:0 auto;max-width:1320px;padding:24px}h1{font-size:26px}
h2{font-family:monospace;font-size:15px;color:#FF8A3D;margin:28px 0 8px}
p{color:#C9C4C4;line-height:1.6}img{display:block;border:1px solid #26292E;
border-radius:18px;background:#0F1012}.note{border:1px solid #26292E;
border-radius:12px;padding:14px 18px;background:#17191D}</style></head>
<body><h1>Animated GitHub profile README — preview</h1>
<p>Account: <b>bilalsh7310-glitch</b> (Bilal Sheikh, Lahore, Pakistan).
Data source: <b>%s</b>. All numbers below are real public GitHub data
fetched 2026-12-01 — followers %s, stars %s, public repos %s,
contributions (last year) %s, longest streak %s days, current streak %s day(s).</p>
<div class="note"><b>Honest omissions (by design):</b> no Competitive Programming
card — no LeetCode / CodeChef / GeeksforGeeks / HackerRank account was
verified; no Achievements card — no achievements could be verified for this
account; link buttons are the 4 real links only (GitHub, LinkedIn, Instagram,
Email); Tech Stack shows the 11 real tools only, not 56.</div>
%s
<p>Generated by <code>profile/render.py</code>. Re-run it to regenerate the
cards; <code>STATIC=1</code> renders the final frame with animations off.</p>
</body></html>
""" % (data["source"], data["followers"], data["total_stars"],
       data["public_repos"], stats["total"], stats["longest"][0],
       stats["current_streak"], cards)


# ---------------------------------------------------------------------------
# Layout validation (measurement-based: no headless browser in this VM)
# ---------------------------------------------------------------------------

RING_PATHS = {
    "ringpath0": (640, 300, 520, 150),
    "ringpath1": (640, 300, 380, 105),
    "ringpath2": (640, 300, 240, 70),
}


def _parse_translate(transform):
    m = re.search(r"translate\(\s*(-?[\d.]+)[,\s]+(-?[\d.]+)\s*\)", transform or "")
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.search(r"translate\(\s*(-?[\d.]+)\s*\)", transform or "")
    if m:
        return float(m.group(1)), 0.0
    return 0.0, 0.0


def _smil_offset(el, ns):
    """t=0 position of a <g> moved by SMIL animateMotion on a ring path."""
    for child in el:
        if child.tag == ns + "animateMotion":
            mpath = child.find(ns + "mpath")
            if mpath is None:
                continue
            pid = (mpath.get("href") or "").lstrip("#")
            if pid not in RING_PATHS:
                continue
            dur = float((child.get("dur") or "1s").rstrip("s"))
            begin = float((child.get("begin") or "0s").rstrip("s"))
            frac = ((-begin) / dur) % 1.0
            cx, cy, rx, ry = RING_PATHS[pid]
            ang = math.pi - frac * 2 * math.pi
            return cx + rx * math.cos(ang), cy + ry * math.sin(ang)
    return None


def validate_cards():
    """Parse every generated SVG; check XML validity, text fit (hmtx widths)
    and text-vs-text bounding-box overlaps. The walk accumulates ancestor
    translate() transforms and SMIL animateMotion ring positions, uses
    cap-height glyph boxes, and skips pairs that intentionally cycle on the
    same spot (same non-empty class, e.g. the typewriter roles)."""
    import xml.etree.ElementTree as ET
    issues = []
    ns = "{http://www.w3.org/2000/svg}"
    for fname, _ in CARD_FILES:
        path = os.path.join(CARDS_DIR, fname)
        try:
            tree = ET.parse(path)
        except Exception as exc:  # noqa: BLE001
            issues.append(f"{fname}: invalid XML: {exc}")
            continue
        root = tree.getroot()
        texts = []

        def walk(el, ox, oy, smil_done):
            tx, ty = _parse_translate(el.get("transform"))
            ox, oy = ox + tx, oy + ty
            if not smil_done:
                off = _smil_offset(el, ns)
                if off is not None:
                    ox, oy = ox + off[0], oy + off[1]
                    smil_done = True
            if el.tag == ns + "text":
                try:
                    x = float((el.get("x") or "0").split()[0]) + ox
                    y = float((el.get("y") or "0").split()[0]) + oy
                except ValueError:
                    return
                size = float(el.get("font-size", "16"))
                fam = el.get("font-family", "")
                family = "Bricolage" if "Bricolage" in fam else "Fragment"
                weight = 800 if el.get("font-weight") in ("800", "bold") else \
                    (700 if el.get("font-weight") == "700" else
                     (500 if "Bricolage" in fam else 400))
                content = "".join(el.itertext())
                w = text_width(content, family, weight, size)
                anchor = el.get("text-anchor", "start")
                x0 = x - w / 2 if anchor == "middle" else \
                    (x - w if anchor == "end" else x)
                if x0 < 2 or x0 + w > 1282:
                    issues.append(
                        f"{fname}: text overflows card edge: {content[:40]!r} "
                        f"x0={x0:.0f} w={w:.0f}")
                # cap-height box: glyphs sit ~0.72em above baseline
                texts.append((x0, y - 0.72 * size, x0 + w, y + 0.22 * size,
                              content[:30], el.get("class") or ""))
                return
            for child in el:
                walk(child, ox, oy, smil_done)

        walk(root, 0, 0, False)
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = texts[i], texts[j]
                if a[5] and a[5] == b[5]:
                    continue  # same cycling class: only one visible at a time
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    issues.append(
                        f"{fname}: text overlap: {a[4]!r} vs {b[4]!r}")
        raw = open(path, "rb").read()
        if b"<script" in raw or b"javascript:" in raw.lower():
            issues.append(f"{fname}: forbidden script content found")
    return issues


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def collect_used_chars(data):
    chars = set("".join([
        NAME, FULL_NAME, ROLE_LINE, LOCATION, COLLEGE, DEGREE, LEARNING, EMAIL,
        " ".join(ROLES), " ".join(q + a for q, a in CHAT),
        " ".join(p["name"] + p["desc"] + p["tech"] for p in PROJECTS),
        " ".join(n for n, _, _ in TOOLS),
        "Thanks for stopping by — let's build something that scales.",
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        " .,:;•—–-–/()[]$&@#%_+='\"!?<>",
    ]))
    return chars


def main():
    data = get_data()
    stats = contribution_maps(data)
    print(f"followers={data['followers']} stars={data['total_stars']} "
          f"repos={data['public_repos']} contributions={stats['total']} "
          f"longest_streak={stats['longest'][0]}d current={stats['current_streak']}d "
          f"busiest={stats['busiest']} last60={stats['last60_total']}")
    load_fonts(collect_used_chars(data))
    tiles, avatar_b64 = avatar_tiles()
    print(f"avatar tiles: {len(tiles)} (target 450), photo embedded: {avatar_b64 is not None}")
    os.makedirs(CARDS_DIR, exist_ok=True)
    builders = [
        ("header.svg", lambda: build_header(data, stats, tiles, avatar_b64)),
        ("about.svg", lambda: build_about(data)),
        ("tech-stack.svg", lambda: build_tech_stack(data)),
        ("streak.svg", lambda: build_streak(data, stats)),
        ("activity.svg", lambda: build_activity(data, stats)),
        ("tetris.svg", lambda: build_tetris(data, stats)),
        ("trophies.svg", lambda: build_trophies(data)),
        ("chips.svg", build_chips),
        ("links.svg", build_links),
        ("footer.svg", build_footer),
    ]
    for fname, fn in builders:
        svg = fn()
        with open(os.path.join(CARDS_DIR, fname), "w") as f:
            f.write(svg)
        print(f"wrote profile/cards/{fname} ({len(svg)} bytes)")
    with open(os.path.join(ROOT, "README.md"), "w") as f:
        f.write(build_readme(data))
    with open(os.path.join(ROOT, "preview.html"), "w") as f:
        f.write(build_preview(data, stats))
    print("wrote README.md and preview.html")
    issues = validate_cards()
    if issues:
        print("LAYOUT ISSUES FOUND:")
        for issue in issues:
            print(" -", issue)
    else:
        print("layout validation: no issues (XML valid, text fits, no text overlaps)")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
