import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

LOGIN = "erdemyanik2"
OUT = Path(__file__).resolve().parent.parent / "assets"
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "dark": dict(bg1="#071a2f", bg2="#103a5f", edge="#1c4a6e", title="#ffffff", sub="#a9cfe0", empty="#17405f",
                 top=["#2b7f95", "#2f9fb3", "#2cc5d6", "#8ff0f7"], front=["#1c5c70", "#1f7587", "#1f95a5", "#2cc5d6"],
                 side=["#134556", "#155866", "#16707e", "#1f95a5"]),
    "light": dict(bg1="#f7fbfd", bg2="#dcecf5", edge="#bcd5e2", title="#0a2540", sub="#2c5468", empty="#cfe1eb",
                  top=["#a5d3dc", "#6dbccb", "#2f9fb3", "#0b8597"], front=["#86c0cc", "#4aa5b6", "#1c8698", "#066878"],
                  side=["#6cabb9", "#358fa1", "#126f80", "#045260"]),
}
X0, Y0, STEP, W, DX, DY, HMAX = 50, 238, 16.4, 12, 4.6, 8.5, 100


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json", "User-Agent": "profile-skyline"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(cal, c):
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    peak = max(d["contributionCount"] for d in days) or 1
    active = sum(d["contributionCount"] > 0 for d in days)
    tx, ty = DX * .8, DY * .8
    groups, months, last = [], [], -9
    for i, week in enumerate(weeks):
        cells = []
        for d in sorted(week, key=lambda d: d["weekday"]):
            back = 6 - d["weekday"]
            x, y = X0 + i * STEP + back * DX, Y0 - back * DY
            n = d["contributionCount"]
            h = 7 + (HMAX - 7) * (n / peak) ** .5 if n else 0
            k = max(LEVELS.index(d["contributionLevel"]), 1) if n else 0
            t = y - h
            cells.append(f'<path class="t{k}" d="M{x:.1f} {t:.1f}h{W}l{tx:.1f}-{ty:.1f}h-{W}z"/>')
            if n:
                cells.append(f'<path class="f{k}" d="M{x:.1f} {t:.1f}h{W}v{h:.1f}h-{W}z"/>'
                             f'<path class="s{k}" d="M{x + W:.1f} {t:.1f}l{tx:.1f}-{ty:.1f}v{h:.1f}l-{tx:.1f} {ty:.1f}z"/>')
        groups.append(f'<g style="animation-delay:{i * .018:.2f}s">{"".join(cells)}</g>')
        first = date.fromisoformat(week[0]["date"])
        if first.day <= 7 and i - last >= 3 and i < len(weeks) - 1:
            months.append(f'<text class="m" x="{X0 + i * STEP:.1f}" y="{Y0 + 22}">{first:%b}</text>')
            last = i
    css = "".join(f".t{k}{{fill:{c['top'][k - 1]}}}.f{k}{{fill:{c['front'][k - 1]}}}.s{k}{{fill:{c['side'][k - 1]}}}" for k in range(1, 5))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 280" role="img" aria-labelledby="a">
<title id="a">{cal["totalContributions"]:,} contributions in the last year, on {active} active days</title>
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c['bg1']}"/><stop offset="1" stop-color="{c['bg2']}"/></linearGradient></defs>
<style>
text{{font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif}}
.m{{font-size:14px;fill:{c['sub']}}}.t0{{fill:{c['empty']}}}{css}
g{{animation:r .5s ease-out backwards}}
@keyframes r{{from{{opacity:0;transform:translateY(14px)}}}}
@media (prefers-reduced-motion:reduce){{g{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="999" height="279" rx="14" fill="url(#g)" stroke="{c['edge']}"/>
<text x="48" y="58" font-size="30" font-weight="700" fill="{c['title']}">{cal["totalContributions"]:,} contributions</text>
<text x="48" y="84" font-size="17" fill="{c['sub']}">in the last year, on {active} active days</text>
{chr(10).join(groups)}
{"".join(months)}
</svg>
'''


if __name__ == "__main__":
    calendar = fetch()
    for name, theme in THEMES.items():
        (OUT / f"skyline-{name}.svg").write_text(render(calendar, theme), encoding="utf-8", newline="\n")
    print(calendar["totalContributions"])
