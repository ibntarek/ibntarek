#!/usr/bin/env python3
"""Generates assets/stats.svg from public GitHub data (REST API only).

Runs inside the daily GitHub Action. If any request fails, the script exits
with an error and leaves the previous assets/stats.svg untouched.
Set STATS_MOCK=1 to render with sample numbers (no network needed).
"""
import json, math, os, sys, time, urllib.request, urllib.error
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape as esc

USER = os.environ.get("STATS_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "ibntarek"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("STATS_OUT", "assets/stats.svg")

BG, PANEL, BORDER, TEXT, DIM = "#000000", "#08121A", "#1B2939", "#F5F7FA", "#AEB9C8"
BLUE, ORANGE, LBLUE, PURPLE = "#0297DE", "#FC734D", "#5CC8FF", "#9B5CFF"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
W = 960


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "profile-stats")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    if os.environ.get("STATS_MOCK"):
        today = datetime.now(timezone.utc).date()
        return dict(commits=109, repos=9, prs=0, issues=0,
                    langs={"JavaScript": 3946, "HTML": 259},
                    days={}, today=today, mock=True)
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    repos = [r for r in repos if not r["fork"]]
    langs = Counter()
    for r in repos:
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[k] += v
    time.sleep(1)
    commits = api(f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
    time.sleep(2)
    prs = api(f"/search/issues?q=author:{USER}+type:pr&per_page=1")["total_count"]
    time.sleep(2)
    issues = api(f"/search/issues?q=author:{USER}+type:issue&per_page=1")["total_count"]
    today = datetime.now(timezone.utc).date()
    days = defaultdict(int)
    for page in (1, 2, 3):
        try:
            events = api(f"/users/{USER}/events/public?per_page=100&page={page}")
        except urllib.error.HTTPError:
            break
        for e in events:
            d = datetime.strptime(e["created_at"], "%Y-%m-%dT%H:%M:%SZ").date()
            n = len(e.get("payload", {}).get("commits", [])) if e["type"] == "PushEvent" else 1
            days[d] += max(n, 1)
        if len(events) < 100:
            break
    return dict(commits=commits, repos=len(repos), prs=prs, issues=issues,
                langs=dict(langs), days=days, today=today)


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


import random
PF = {
 "S": ["01111","10000","10000","01110","00001","00001","11110"],
 "T": ["11111","00100","00100","00100","00100","00100","00100"],
 "A": ["01110","10001","10001","11111","10001","10001","10001"],
}


def pixel_word(txt, x0, y0, c, rnd):
    pal = ["#7DD3FF", "#5CC8FF", "#35B2F2", "#1FA5E8", "#0297DE", "#0288CB", "#0279B8"]
    out, x = "", x0
    for ch in txt.upper():
        for ry, row in enumerate(PF[ch]):
            for cx, v in enumerate(row):
                if v == "1":
                    out += (f'<rect class="fade" style="animation-delay:{0.1 + rnd.random()*0.9:.2f}s" '
                            f'x="{x + cx*c:.1f}" y="{y0 + ry*c:.1f}" width="{c-0.9:.1f}" height="{c-0.9:.1f}" rx="1" fill="{pal[ry]}"/>')
        x += 6 * c
    return out


def render(d):
    rnd = random.Random(5)
    H = 332
    o = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats: commits, repositories, languages and recent activity">
<style>
text{{font-family:{FONT}}}
.left{{opacity:0;animation:dis 1s ease-out forwards}}
.fade{{opacity:0;animation:fade .8s ease-out forwards}}
.top{{animation:pulse 2s ease-in-out infinite}}
@keyframes dis{{from{{opacity:0;filter:blur(6px)}}to{{opacity:1;filter:blur(0)}}}}
@keyframes fade{{to{{opacity:1}}}}
@keyframes pulse{{0%,100%{{opacity:.6}}50%{{opacity:1}}}}
</style>
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect class="fade" style="animation-delay:.1s" x="32" y="31" width="13" height="13" rx="2" fill="{ORANGE}"/>
{pixel_word("stats", 54, 18, 5.5, rnd)}
'''
    # --- bars: each square pops in from the bottom up --------------------
    bars = [("commits", d["commits"]), ("repos", d["repos"]), ("PRs", d["prs"]), ("issues", d["issues"])]
    mx = max(v for _, v in bars) or 1
    ROWS, CH, GAP = 10, 14, 3
    base = 262
    for i, (name, v) in enumerate(bars):
        x = 40 + i * 84
        rows = 0 if v == 0 else max(1, round(ROWS * math.sqrt(v / mx)))
        for r in range(rows):
            y = base - (r + 1) * (CH + GAP) + GAP
            t = r / max(ROWS - 1, 1)
            col = ORANGE if r == rows - 1 and rows > 1 else mix(BLUE, LBLUE, t)
            cls = "fade"
            delay = 0.3 + i * 0.12 + r * 0.06
            rect = f'<rect class="{cls}" style="animation-delay:{delay:.2f}s" x="{x}" y="{y}" width="56" height="{CH}" rx="2" fill="{col}"/>'
            if r == rows - 1 and rows > 1:
                o += f'<g class="top" style="animation-delay:{i*0.3:.1f}s">{rect}</g>'
            else:
                o += rect
        if rows == 0:
            o += f'<rect class="fade" style="animation-delay:{0.3+i*0.12:.2f}s" x="{x+.5}" y="{base-CH+GAP+.5}" width="55" height="{CH-1}" rx="2" fill="none" stroke="{DIM}" stroke-opacity=".6"/>'
        top = base - rows * (CH + GAP) + GAP if rows else base - CH + GAP
        o += f'<g class="fade" style="animation-delay:{0.5+i*0.12:.2f}s"><text x="{x+28}" y="{top-8}" font-size="16" font-weight="700" fill="{TEXT}" text-anchor="middle">{v:,}</text></g>'
        o += f'<g class="fade" style="animation-delay:{0.5+i*0.12:.2f}s"><text x="{x+28}" y="{base+24}" font-size="13" font-weight="700" fill="{TEXT}" text-anchor="middle">{esc(name)}</text></g>'
    # --- languages: grid fills column by column ---------------------------
    langs = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    palette = [ORANGE, BLUE, LBLUE, PURPLE, "#3E5C76"]
    top4 = langs[:4]
    rest = sum(v for _, v in langs[4:])
    shown = list(top4) + ([("Other", rest)] if rest else [])
    counts = [max(1, round(100 * v / total)) if v else 0 for _, v in shown]
    while sum(counts) > 100:
        counts[counts.index(max(counts))] -= 1
    while sum(counts) < 100 and counts:
        counts[counts.index(max(counts))] += 1
    cells = []
    for idx, n in enumerate(counts):
        cells += [palette[idx]] * n
    for n, col in enumerate(cells):
        cx, cy = n // 10, n % 10
        o += f'<rect class="fade" style="animation-delay:{0.4+rnd.random()*1.5:.2f}s" x="{380 + cx*16}" y="{86 + cy*16}" width="14" height="14" rx="2" fill="{col}"/>'
    for idx, (k, v) in enumerate(shown):
        y = 100 + idx * 26
        pct = 100 * v / total
        o += (f'<g class="left" style="animation-delay:{0.8+idx*0.12:.2f}s"><rect x="558" y="{y-10}" width="11" height="11" rx="2" fill="{palette[idx]}"/>'
              f'<text x="576" y="{y}" font-size="13" font-weight="700" fill="{TEXT}">{esc(k)}</text><text x="702" y="{y}" font-size="13" font-weight="600" fill="{DIM}" text-anchor="end">{pct:.1f}%</text></g>')
    # --- activity (last 13 weeks) ----------------------------------------
    today = d["today"]
    start = today - timedelta(days=(today.weekday() + 1) % 7 + 7 * 12)
    active = 0
    for w in range(13):
        for dow in range(7):
            day = start + timedelta(days=w * 7 + dow)
            if day > today:
                continue
            n = d["days"].get(day, 0)
            if n: active += 1
            lvl = 0 if n == 0 else 1 if n < 2 else 2 if n < 5 else 3 if n < 10 else 4
            col = {0: "#0B1620", 1: mix(BLUE, BG, .45), 2: BLUE, 3: LBLUE, 4: ORANGE}[lvl]
            o += f'<rect class="fade" style="animation-delay:{0.4+rnd.random()*1.5:.2f}s" x="{712 + w*16}" y="{86 + dow*16}" width="14" height="14" rx="2" fill="{col}"/>'
    best = cur = run = 0
    day = start
    while day <= today:
        if d["days"].get(day, 0):
            run += 1; best = max(best, run)
        else:
            run = 0
        day += timedelta(days=1)
    day = today if d["days"].get(today, 0) else today - timedelta(days=1)
    while d["days"].get(day, 0):
        cur += 1
        day -= timedelta(days=1)
    if not d.get("mock"):
        o += f'<g class="fade" style="animation-delay:1.4s"><text x="712" y="222" font-size="14" font-weight="700" fill="{TEXT}">{active} active days</text>'
        o += f'<text x="712" y="244" font-size="14" font-weight="700" fill="{TEXT}">{cur} day streak</text></g>'
    return o + "</svg>\n"


if __name__ == "__main__":
    try:
        data = collect()
    except Exception as exc:  # keep the previous file if anything fails
        print("stats not updated:", exc, file=sys.stderr)
        sys.exit(1)
    svg = render(data)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", OUT)
