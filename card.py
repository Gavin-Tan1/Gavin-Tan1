#!/usr/bin/env python3
"""
Draws profile.svg: a terminal window like the one on gavintan.ca, running `whoami`, with the ASCII
portrait on the left and the facts plus live GitHub stats on the right.

    python3 card.py

The GitHub Action in .github/workflows/profile.yml runs this every day and commits the new card.
Locally it uses GITHUB_TOKEN / GH_TOKEN, or the GitHub CLI's login.
"""
import base64
import datetime
import json
import os
import pathlib
import subprocess
import urllib.request
from xml.sax.saxutils import escape

USER = "Gavin-Tan1"
ROOT = pathlib.Path(__file__).resolve().parent

# the text on the right. A row is (key, value); a lone string is a section heading; None is a gap.
ABOUT = [
    ("role", "Simulation Manager, Aerospace Design Team"),
    ("building", "an autonomous race drone for ICUAS 2027"),
    ("focus", "UAV autonomy · robotics · embedded"),
    ("side project", "a TurtleBot that maps rooms it’s never seen"),
    None,
    ("languages", "C++ · Python · C"),
    ("robotics", "ROS 2 · Nav2 · PX4 · Gazebo · RViz"),
    ("tools", "Linux · Docker · Git · CMake"),
    None,
    "contact",
    ("web", "gavintan.ca"),
    ("email", "contact@gavintan.ca"),
    ("linkedin", "linkedin.com/in/gavintan06"),
]

# the site's terminal colours
BG, BAR, LINE = "#0f1419", "#161c23", "rgba(255,255,255,0.08)"
TEXT, DIM, WHITE, ACCENT = "#d3d9e0", "#8b949e", "#ffffff", "#63a4f0"


def token():
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def stats():
    query = """query($login: String!) { user(login: $login) {
      repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
      contributionsCollection { contributionCalendar { totalContributions
        weeks { contributionDays { date contributionCount } } } } } }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json"},
    )
    user = json.load(urllib.request.urlopen(req))["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    # streaks: today doesn't break one until it's over
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"]:
            current += 1
        elif i > 0:
            break
    return {
        "repos": user["repositories"]["totalCount"],
        "contributions": cal["totalContributions"],
        "current": current,
        "longest": longest,
    }


def font(weight):
    data = base64.b64encode((ROOT / "fonts" / f"JetBrainsMono-{weight}.woff2").read_bytes()).decode()
    return f"@font-face{{font-family:'JBM';font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def card(s):
    W = 1000
    ascii_rows = (ROOT / "ascii.txt").read_text().rstrip("\n").split("\n")
    cols = max(len(r) for r in ascii_rows)

    # portrait: 8px characters, stretched to an exact width so any monospace font lines up
    AX, AY, AFS, ALH = 30, 112, 8.0, 9.25
    aw = cols * AFS * 0.6

    # facts column
    X, KEYW, FS, LH = 432, 134, 14.5, 22
    rows = ABOUT + [None, "github", *[
        ("contributions", f"{s['contributions']:,} in the past year"),
        ("streak", f"{plural(s['current'], 'day')} now · {plural(s['longest'], 'day')} best"),
        ("public repos", str(s["repos"])),
    ]]

    out = []
    y = 116
    out.append(f'<text x="{X}" y="{y}" class="b" font-size="24" fill="{WHITE}">Gavin Tan</text>')
    y += 26
    out.append(f'<text x="{X}" y="{y}" font-size="13.5" fill="{DIM}">Computer Engineering · Queen’s University ’28 · Kingston, ON</text>')
    y += 16
    out.append(f'<line x1="{X}" y1="{y}" x2="{W - 32}" y2="{y}" stroke="{LINE}"/>')
    y += 26
    for r in rows:
        if r is None:
            y += 10
        elif isinstance(r, str):
            out.append(f'<text x="{X}" y="{y}" font-size="12" fill="{DIM}" letter-spacing="1.5">{escape(r.upper())}</text>')
            y += LH
        else:
            k, v = r
            out.append(f'<text x="{X}" y="{y}" font-size="{FS}" fill="{ACCENT}">{escape(k)}</text>')
            out.append(f'<text x="{X + KEYW}" y="{y}" font-size="{FS}" fill="{TEXT}">{escape(v)}</text>')
            y += LH
    facts_bottom = y

    art = [
        f'<text x="{AX}" y="{AY + i * ALH:.2f}" textLength="{aw:.1f}" lengthAdjust="spacingAndGlyphs">{escape(r.ljust(cols))}</text>'
        for i, r in enumerate(ascii_rows)
    ]
    art_bottom = AY + len(ascii_rows) * ALH

    # a prompt with a blinking cursor at the bottom, like it's waiting for the next command
    py = max(facts_bottom, art_bottom) + 26
    H = int(py + 28)
    today = datetime.date.today().strftime("%b %-d, %Y")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="JBM, 'JetBrains Mono', Consolas, 'DejaVu Sans Mono', monospace">
<title>gavin@gavintan:~$ whoami. Gavin Tan, Computer Engineering at Queen’s University ’28.</title>
<style>{font(400)}{font(700)}
text {{ white-space: pre; font-variant-ligatures: none; font-feature-settings: 'calt' 0, 'liga' 0; }} .b {{ font-weight: 700; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }} .cursor {{ animation: blink 1.06s steps(1) infinite; }}
</style>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>
<path d="M14 0H{W - 14}A14 14 0 0 1 {W} 14V40H0V14A14 14 0 0 1 14 0Z" fill="{BAR}"/>
<line x1="0" y1="40.5" x2="{W}" y2="40.5" stroke="{LINE}"/>
<circle cx="22" cy="20" r="6" fill="#ff5f57"/><circle cx="42" cy="20" r="6" fill="#febc2e"/><circle cx="62" cy="20" r="6" fill="#28c840"/>
<text x="{W / 2}" y="24.5" text-anchor="middle" font-size="12.5" fill="{DIM}">gavin@gavintan: ~</text>
<text x="30" y="78" font-size="15"><tspan fill="{ACCENT}">gavin@gavintan:~$</tspan><tspan fill="{WHITE}"> whoami</tspan></text>
<g font-size="{AFS}" fill="{TEXT}">
{chr(10).join(art)}
</g>
{chr(10).join(out)}
<text x="30" y="{py:.0f}" font-size="15"><tspan fill="{ACCENT}">gavin@gavintan:~$</tspan></text>
<rect class="cursor" x="{30 + 18 * 15 * 0.6:.1f}" y="{py - 13:.0f}" width="9" height="17" fill="{ACCENT}"/>
<text x="{W - 32}" y="{py:.0f}" text-anchor="end" font-size="11.5" fill="{DIM}">updated {today}</text>
</svg>
"""


if __name__ == "__main__":
    s = stats()
    (ROOT / "profile.svg").write_text(card(s))
    print("profile.svg:", s)
