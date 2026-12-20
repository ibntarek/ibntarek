#!/usr/bin/env python3
"""Stacks the section SVGs in assets/ into two seamless images: assets/page-top.svg and assets/page-bottom.svg.

Sections are separate files so each one stays easy to edit. Run this after
changing any of them (the daily GitHub Action does it automatically after
refreshing assets/stats.svg).
"""
import re
from xml.sax.saxutils import escape

GROUPS = {
    "page-top": ["hero", "about", "skills"],
    "page-bottom": ["stats", "blog", "footer"],
}
W = 960
LABELS = {
    "page-top": "Zead, Web Application Security Researcher. About, focus and skills.",
    "page-bottom": "GitHub stats, blog and security research note.",
}


def build(out, names):
    styles, bodies, y = [], [], 0
    for name in names:
        s = open(f"assets/{name}.svg", encoding="utf-8").read()
        h = int(re.search(r'viewBox="0 0 \d+ (\d+)"', s).group(1))
        for st in re.findall(r"<style>.*?</style>", s, re.S):
            if st not in styles:
                styles.append(st)
        body = s[s.index("</style>") + len("</style>"): s.rindex("</svg>")]
        body = re.sub(r"<style>.*?</style>", "", body, flags=re.S)
        bodies.append(f'<g transform="translate(0,{y})">{body}</g>')
        y += h
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{y}" viewBox="0 0 {W} {y}" '
           f'role="img" aria-label="{escape(LABELS[out])}">\n' + "\n".join(styles) + "\n" + "\n".join(bodies) + "\n</svg>\n")
    with open(f"assets/{out}.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote assets/{out}.svg", W, "x", y)


for out, names in GROUPS.items():
    build(out, names)
