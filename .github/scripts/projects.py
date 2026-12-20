#!/usr/bin/env python3
"""Builds the project cards and README.md from projects.json.

Edit projects.json (add, remove or reorder items), commit, and the GitHub Action
runs this script: it redraws every card in assets/projects/ and rewrites README.md.

Item fields:
  name         card title
  description  one or two short sentences
  status       "in progress", "planned" or "completed"
  url          optional: a card with a url becomes a link, without it the card is not clickable
  icon         optional: one of the names listed in ICONS below
Section fields: title (shown as a pixel heading) and items.

The README is a single line of HTML on purpose: any whitespace between the images
would show up as gaps. Do not edit README.md by hand, change this script instead.
"""
import glob, html, json, os, random, re
from xml.sax.saxutils import escape as esc

DATA = json.loads(r'''{"icons": {"book-open": "<path d=\"M12 5v16\" />\n  <path d=\"M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z\" />", "shield-check": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\" />\n  <path d=\"m9 12 2 2 4-4\" />", "gamepad-2": "<line x1=\"6\" x2=\"10\" y1=\"11\" y2=\"11\" />\n  <line x1=\"8\" x2=\"8\" y1=\"9\" y2=\"13\" />\n  <line x1=\"15\" x2=\"15.01\" y1=\"12\" y2=\"12\" />\n  <line x1=\"18\" x2=\"18.01\" y1=\"10\" y2=\"10\" />\n  <path d=\"M17.32 5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5\" />", "thermometer": "<path d=\"M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0\" />", "globe": "<circle cx=\"12\" cy=\"12\" r=\"10\" />\n  <path d=\"M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20\" />\n  <path d=\"M2 12h20\" />", "code-xml": "<path d=\"m18 16 4-4-4-4\" />\n  <path d=\"m6 8-4 4 4 4\" />\n  <path d=\"m14.5 4-5 16\" />", "terminal": "<path d=\"M12 19h8\" />\n  <path d=\"m4 17 6-6-6-6\" />", "database": "<ellipse cx=\"12\" cy=\"5\" rx=\"9\" ry=\"3\" />\n  <path d=\"M3 5v14a9 3 0 0 0 18 0V5\" />\n  <path d=\"M3 12a9 3 0 0 0 18 0\" />", "bug": "<path d=\"M12 20v-9\" />\n  <path d=\"M14 7a4 4 0 0 1 4 4v3a6 6 0 0 1-12 0v-3a4 4 0 0 1 4-4z\" />\n  <path d=\"M14.12 3.88 16 2\" />\n  <path d=\"M21 21a4 4 0 0 0-3.81-4\" />\n  <path d=\"M21 5a4 4 0 0 1-3.55 3.97\" />\n  <path d=\"M22 13h-4\" />\n  <path d=\"M3 21a4 4 0 0 1 3.81-4\" />\n  <path d=\"M3 5a4 4 0 0 0 3.55 3.97\" />\n  <path d=\"M6 13H2\" />\n  <path d=\"m8 2 1.88 1.88\" />\n  <path d=\"M9 7.13V6a3 3 0 1 1 6 0v1.13\" />", "wrench": "<path d=\"M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.106-3.105c.32-.322.863-.22.983.218a6 6 0 0 1-8.259 7.057l-7.91 7.91a1 1 0 0 1-2.999-3l7.91-7.91a6 6 0 0 1 7.057-8.259c.438.12.54.662.219.984z\" />", "file-text": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\" />\n  <path d=\"M14 2v5a1 1 0 0 0 1 1h5\" />\n  <path d=\"M10 9H8\" />\n  <path d=\"M16 13H8\" />\n  <path d=\"M16 17H8\" />", "package": "<path d=\"M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z\" />\n  <path d=\"M12 22V12\" />\n  <polyline points=\"3.29 7 12 12 20.71 7\" />\n  <path d=\"m7.5 4.27 9 5.15\" />", "rocket": "<path d=\"M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5\" />\n  <path d=\"M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09\" />\n  <path d=\"M9 12a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.4 22.4 0 0 1-4 2z\" />\n  <path d=\"M9 12H4s.55-3.03 2-4c1.62-1.08 5 .05 5 .05\" />", "layers": "<path d=\"M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z\" />\n  <path d=\"M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12\" />\n  <path d=\"M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17\" />", "cpu": "<path d=\"M12 20v2\" />\n  <path d=\"M12 2v2\" />\n  <path d=\"M17 20v2\" />\n  <path d=\"M17 2v2\" />\n  <path d=\"M2 12h2\" />\n  <path d=\"M2 17h2\" />\n  <path d=\"M2 7h2\" />\n  <path d=\"M20 12h2\" />\n  <path d=\"M20 17h2\" />\n  <path d=\"M20 7h2\" />\n  <path d=\"M7 20v2\" />\n  <path d=\"M7 2v2\" />\n  <rect x=\"4\" y=\"4\" width=\"16\" height=\"16\" rx=\"2\" />\n  <rect x=\"8\" y=\"8\" width=\"8\" height=\"8\" rx=\"1\" />", "lock": "<rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\" />\n  <path d=\"M7 11V7a5 5 0 0 1 10 0v4\" />", "folder": "<path d=\"M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z\" />", "arrow-up-right": "<path d=\"M7 7h10v10\" />\n  <path d=\"M7 17 17 7\" />", "radar": "<path d=\"M19.07 4.93A10 10 0 0 0 6.99 3.34\" />\n  <path d=\"M4 6h.01\" />\n  <path d=\"M2.29 9.62a10 10 0 1 0 19.02-1.27\" />\n  <path d=\"M16.24 7.76a6 6 0 1 0-8.01 8.91\" />\n  <path d=\"M12 18h.01\" />\n  <path d=\"M17.99 11.66a6 6 0 0 1-2.22 5.01\" />\n  <circle cx=\"12\" cy=\"12\" r=\"2\" />\n  <path d=\"m13.41 10.59 5.66-5.66\" />", "key-round": "<path d=\"M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z\" />\n  <circle cx=\"16.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\" />", "network": "<rect x=\"16\" y=\"16\" width=\"6\" height=\"6\" rx=\"1\" />\n  <rect x=\"2\" y=\"16\" width=\"6\" height=\"6\" rx=\"1\" />\n  <rect x=\"9\" y=\"2\" width=\"6\" height=\"6\" rx=\"1\" />\n  <path d=\"M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3\" />\n  <path d=\"M12 12V8\" />", "server": "<rect width=\"20\" height=\"8\" x=\"2\" y=\"2\" rx=\"2\" ry=\"2\" />\n  <rect width=\"20\" height=\"8\" x=\"2\" y=\"14\" rx=\"2\" ry=\"2\" />\n  <line x1=\"6\" x2=\"6.01\" y1=\"6\" y2=\"6\" />\n  <line x1=\"6\" x2=\"6.01\" y1=\"18\" y2=\"18\" />", "smartphone": "<rect x=\"6\" y=\"2\" width=\"12\" height=\"20\" rx=\"2\" ry=\"2\" />\n  <path d=\"M12 18h.01\" />", "monitor": "<rect width=\"20\" height=\"14\" x=\"2\" y=\"3\" rx=\"2\" />\n  <line x1=\"8\" x2=\"16\" y1=\"21\" y2=\"21\" />\n  <line x1=\"12\" x2=\"12\" y1=\"17\" y2=\"21\" />", "palette": "<path d=\"M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z\" />\n  <circle cx=\"13.5\" cy=\"6.5\" r=\".5\" fill=\"currentColor\" />\n  <circle cx=\"17.5\" cy=\"10.5\" r=\".5\" fill=\"currentColor\" />\n  <circle cx=\"6.5\" cy=\"12.5\" r=\".5\" fill=\"currentColor\" />\n  <circle cx=\"8.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\" />", "brain": "<path d=\"M12 18V5\" />\n  <path d=\"M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4\" />\n  <path d=\"M17.707 6.294A3 3 0 1 0 12 5a3 3 0 1 0-5.707 1.294\" />\n  <path d=\"M17.996 5.125a4 4 0 0 1 2.526 5.77\" />\n  <path d=\"M18 18a4 4 0 0 0 2-7.465\" />\n  <path d=\"M19.967 17.482a4 4 0 1 1-7.967.517 4 4 0 1 1-7.967-.517\" />\n  <path d=\"M6 18a4 4 0 0 1-2-7.465\" />\n  <path d=\"M6.004 5.125a4 4 0 0 0-2.526 5.77\" />", "map": "<path d=\"M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z\" />\n  <path d=\"M15 5.764v15\" />\n  <path d=\"M9 3.236v15\" />", "activity": "<path d=\"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2\" />", "calendar": "<path d=\"M8 2v3\" />\n  <path d=\"M16 2v3\" />\n  <rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\" />\n  <path d=\"M3 9h18\" />", "heart": "<path d=\"M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5\" />", "zap": "<path d=\"M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z\" />", "pen-line": "<path d=\"M13 21h8\" />\n  <path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\" />"}, "font": {"A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"], "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"], "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"], "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"], "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"], "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"], "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"], "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"], "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"], "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"], "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"], "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"], "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"], "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"], "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"], "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"], "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"], "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"], "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"], "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"], "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"], "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"], "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"], "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"], "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"], "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"]}}''')
ICONS, PF = DATA["icons"], DATA["font"]

BG, PANEL, BORDER, TEXT, DIM = "#000000", "#070D14", "#14202C", "#F5F7FA", "#AEB9C8"
BLUE, ORANGE, LBLUE = "#0297DE", "#FC734D", "#5CC8FF"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
STATUS = {"in progress": ("In progress", ORANGE), "planned": ("Planned", "#8FA0B5"), "completed": ("Completed", BLUE)}

BUTTONS = [  # file, link, label
    ("btn-website.svg", "https://zead-portfolio.pages.dev", "Website"),
    ("btn-blog.svg", "https://zead-portfolio.pages.dev/blog", "Blog"),
]
TOP_ALT = "Zead, Web Application Security Researcher. About, focus and skills."
BOTTOM_ALT = "GitHub stats, blog and security research note."

CSS = """text{font-family:%s}
.fade{opacity:0;animation:fade .9s ease-out forwards}
.dis{opacity:0;animation:dis 1s ease-out forwards}
.bob{animation:bob 3.6s ease-in-out infinite}
.pulse{animation:pulse 2.2s ease-in-out infinite}
@keyframes fade{to{opacity:1}}
@keyframes dis{from{opacity:0;filter:blur(6px)}to{opacity:1;filter:blur(0)}}
@keyframes bob{0%%,100%%{transform:translateY(0)}50%%{transform:translateY(-3px)}}
@keyframes pulse{0%%,100%%{opacity:.6}50%%{opacity:1}}
""" % FONT


def wrap(text, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:max(0, width - 1)].rstrip() + "…"
    return lines


def icon(name, x, y, size, color):
    inner = ICONS.get(name) or ICONS["folder"]
    return (f'<g transform="translate({x},{y}) scale({size/24:.3f})" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</g>')


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{esc(label)}">\n<style>\n{CSS}</style>\n<rect width="{w}" height="{h}" fill="{BG}"/>\n{body}</svg>\n')


def card(item, idx):
    W, H = 480, 176
    name = item["name"]
    if len(name) > 30:
        name = name[:29].rstrip() + "…"
    label, col = STATUS.get(item.get("status", "").lower(), (item.get("status", "").title(), BLUE))
    url = item.get("url", "")
    d = 0.5 + idx * 0.2
    b = (f'<rect x="8" y="8" width="{W-16}" height="{H-16}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
         f'<rect x="8" y="8" width="5" height="{H-16}" rx="2" fill="{col}"/>'
         f'<g class="bob" style="animation-delay:{idx*0.6:.1f}s">{icon(item.get("icon","folder"), W-62, 26, 32, col)}</g>'
         f'<text x="34" y="46" font-size="18" font-weight="700" fill="{TEXT}">{esc(name)}</text>')
    if label:
        cw = len(label) * 8.2 + 24
        b += (f'<g class="pulse" style="animation-delay:{idx*0.4:.1f}s"><rect x="34" y="58" width="{cw:.0f}" height="24" rx="6" '
              f'fill="{col}" fill-opacity=".16" stroke="{col}"/><text x="46" y="75" font-size="12.5" font-weight="700" fill="{col}">{esc(label)}</text></g>')
    for j, line in enumerate(wrap(item.get("description", ""), 41, 3)):
        b += f'<text x="34" y="{108 + j*21}" font-size="14" font-weight="600" fill="{DIM}">{esc(line)}</text>'
    if url:
        b += icon("arrow-up-right", W - 54, H - 52, 28, col)
    return svg(W, H, f'<g class="dis" style="animation-delay:{d:.2f}s">{b}</g>', f"{item['name']}: {item.get('description','')}")


def title_svg(text):
    rnd = random.Random(text)
    pal = ["#7DD3FF", "#5CC8FF", "#35B2F2", "#1FA5E8", "#0297DE", "#0288CB", "#0279B8"]
    c, x = 5.5, 54
    out = f'<rect class="fade" style="animation-delay:.1s" x="32" y="23" width="13" height="13" rx="2" fill="{ORANGE}"/>'
    for ch in text.upper():
        if ch not in PF:
            x += 3 * c; continue
        for ry, row in enumerate(PF[ch]):
            for cx, v in enumerate(row):
                if v == "1":
                    out += (f'<rect class="fade" style="animation-delay:{0.1 + rnd.random()*0.9:.2f}s" x="{x + cx*c:.1f}" y="{10 + ry*c:.1f}" '
                            f'width="{c-0.9:.1f}" height="{c-0.9:.1f}" rx="1" fill="{pal[ry]}"/>')
        x += 6 * c
    return svg(960, 64, out, text)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "item"


def img(src, width, alt, title=None):
    t = f' title="{html.escape(title, quote=True)}"' if title else ""
    return f'<img align="middle" src="{src}" width="{width}" alt="{html.escape(alt, quote=True)}"{t}>'


def main():
    with open("projects.json", encoding="utf-8") as f:
        data = json.load(f)
    os.makedirs("assets/projects", exist_ok=True)
    for old in glob.glob("assets/projects/*.svg"):
        os.remove(old)
    with open("assets/projects/_fill.svg", "w", encoding="utf-8") as f:
        f.write(svg(480, 176, "", "")) 
    parts = []
    for b_file, link, label in BUTTONS:
        parts.append(f'<a href="{link}">{img("assets/" + b_file, "49.9%", label, label)}</a>')
    parts.append(img("assets/page-top.svg", "100%", TOP_ALT, "Zead"))
    for sec in data["sections"]:
        t = slug(sec["title"])
        with open(f"assets/projects/_title-{t}.svg", "w", encoding="utf-8") as f:
            f.write(title_svg(sec["title"]))
        parts.append(img(f"assets/projects/_title-{t}.svg", "100%", sec["title"]))
        items = sec.get("items", [])
        for i, item in enumerate(items):
            name = f"{t}-{slug(item['name'])}.svg"
            with open(f"assets/projects/{name}", "w", encoding="utf-8") as f:
                f.write(card(item, i))
            tag = img(f"assets/projects/{name}", "49.9%", f"{item['name']}: {item.get('description','')}", item["name"])
            parts.append(f'<a href="{html.escape(item["url"], quote=True)}">{tag}</a>' if item.get("url") else tag)
        if len(items) % 2:
            parts.append(img("assets/projects/_fill.svg", "49.9%", ""))
    parts.append(img("assets/page-bottom.svg", "100%", BOTTOM_ALT, "Zead"))
    with open("README.md", "w", encoding="utf-8") as f:
        f.write('<p align="center">' + "".join(parts) + "</p>\n")
    print("wrote README.md and", len(glob.glob("assets/projects/*.svg")), "project images")


if __name__ == "__main__":
    main()
