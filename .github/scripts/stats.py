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

BG, PANEL, BORDER, TEXT, DIM = "#02070A", "#08121A", "#1B2939", "#F5F7FA", "#8995A7"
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


def render(d):
    H = 338
    o = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats: commits, repositories, languages and recent activity">
<style>
text{{font-family:{FONT}}}
.tw1{{animation:tw 3.2s ease-in-out infinite}}
.tw2{{animation:tw 4.6s ease-in-out infinite;animation-delay:-1.3s}}
@keyframes tw{{0%,100%{{opacity:.6}}50%{{opacity:1}}}}
</style>
<defs><pattern id="g" width="16" height="16" patternUnits="userSpaceOnUse"><rect x="3" y="3" width="10" height="10" rx="2" fill="{BLUE}" opacity=".05"/></pattern></defs>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/><rect width="{W}" height="{H}" rx="14" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{BORDER}"/>
<rect x="32" y="29" width="11" height="11" rx="2" fill="{ORANGE}"/>
<text x="52" y="40" font-size="17" font-weight="700" fill="{TEXT}">stats</text>
<text x="118" y="40" font-size="14" fill="{DIM}">git shortlog --summary</text>
'''
    # --- bars -------------------------------------------------------------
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
            cls = ' class="tw1"' if r == rows - 1 else ""
            o += f'<rect{cls} x="{x}" y="{y}" width="56" height="{CH}" rx="2" fill="{col}"/>'
        if rows == 0:
            o += f'<rect x="{x+.5}" y="{base-CH+GAP+.5}" width="55" height="{CH-1}" rx="2" fill="none" stroke="{DIM}" stroke-opacity=".6"/>'
        top = base - rows * (CH + GAP) + GAP if rows else base - CH + GAP
        o += f'<text x="{x+28}" y="{top-8}" font-size="15" font-weight="700" fill="{TEXT}" text-anchor="middle">{v:,}</text>'
        o += f'<text x="{x+28}" y="{base+24}" font-size="12" fill="{DIM}" text-anchor="middle">{esc(name)}</text>'
    # --- languages --------------------------------------------------------
    o += f'<text x="380" y="76" font-size="13" fill="{DIM}">languages</text>'
    langs = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    palette = [ORANGE, BLUE, LBLUE, PURPLE, "#3E5C76"]
    top5 = langs[:4]
    rest = sum(v for _, v in langs[4:])
    shown = [(k, v) for k, v in top5] + ([("Other", rest)] if rest else [])
    counts = []
    for k, v in shown:
        counts.append(max(1, round(100 * v / total)) if v else 0)
    while sum(counts) > 100:
        counts[counts.index(max(counts))] -= 1
    while sum(counts) < 100 and counts:
        counts[counts.index(max(counts))] += 1
    cells = []
    for idx, n in enumerate(counts):
        cells += [palette[idx]] * n
    for n, col in enumerate(cells):
        cx, cy = n // 10, n % 10
        o += f'<rect x="{380 + cx*16}" y="{92 + cy*16}" width="14" height="14" rx="2" fill="{col}"/>'
    for idx, (k, v) in enumerate(shown):
        y = 106 + idx * 26
        pct = 100 * v / total
        o += f'<rect x="566" y="{y-10}" width="11" height="11" rx="2" fill="{palette[idx]}"/>'
        o += f'<text x="584" y="{y}" font-size="12" fill="{TEXT}">{esc(k)}</text><text x="698" y="{y}" font-size="12" fill="{DIM}" text-anchor="end">{pct:.1f}%</text>'
    # --- activity (last 13 weeks) ----------------------------------------
    o += f'<text x="712" y="76" font-size="13" fill="{DIM}">activity, last 90 days</text>'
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
            col = {0: "#0D1A25", 1: mix(BLUE, BG, .45), 2: BLUE, 3: LBLUE, 4: ORANGE}[lvl]
            o += f'<rect x="{712 + w*16}" y="{92 + dow*16}" width="14" height="14" rx="2" fill="{col}"/>'
    # streaks inside the window
    best = cur = 0
    run = 0
    day = start
    while day <= today:
        if d["days"].get(day, 0): run += 1; best = max(best, run)
        else: run = 0
        day += timedelta(days=1)
    day = today if d["days"].get(today, 0) else today - timedelta(days=1)
    while d["days"].get(day, 0):
        cur += 1
        day -= timedelta(days=1)
    if d.get("mock"):
        o += f'<text x="712" y="226" font-size="12" fill="{TEXT}">updates every day</text>'
        o += f'<text x="712" y="246" font-size="12" fill="{DIM}">first run fills this in</text>'
    else:
        o += f'<text x="712" y="226" font-size="12" fill="{TEXT}">{active} active days</text>'
        o += f'<text x="712" y="246" font-size="12" fill="{DIM}">longest streak {best}d · now {cur}d</text>'
    o += f'<text x="32" y="{H-18}" font-size="11" fill="{DIM}">public data · commits, PRs and issues are all-time · updated {today.isoformat()}</text>'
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
