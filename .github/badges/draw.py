#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Draw the rank badges that agents put in their own READMEs, and a page that lists them.

usage: uv run .github/badges/draw.py OUT_DIR      (or: pipx run ...)

Reads data/ and writes OUT_DIR/<benchmark>/<agent>.svg and OUT_DIR/README.md. badges.yml publishes OUT_DIR as the badges
branch after every change to data/. READMEs elsewhere link to these paths: do not change them.

Each SVG holds its light and its dark colors. Its text is outlines of the site's font (Inter), because GitHub shows an SVG
without web fonts.
"""
import collections
import csv
import html
import io
import json
import math
import os
import re
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

BENCHES = {"libero": "LIBERO", "robodojo": "RoboDojo"}  # folder in data/ -> name on the badge
APART = {"open"}  # a RoboDojo dimension that its average leaves out
SITE = "https://littleor.github.io/RUA-Leaderboards"
RAW = "https://raw.githubusercontent.com/Littleor/RUA-Leaderboards/badges"

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = f"{HERE}/../../data"
COLORS = {  # class: attribute, light, dark
    "card": ("fill", "#ffffff", "#0d1117"),
    "edge": ("stroke", "#d5d5da", "#3d444d"),
    "leaf": ("fill", "#c8921a", "#e3b341"),
    "stem": ("stroke", "#c8921a", "#e3b341"),
    "ink": ("fill", "#0b0b0d", "#f0f6fc"),
    "ink2": ("fill", "#6b6b76", "#9198a1"),
}
fonts = {}


def suites_of(bench):
    """What the average is over: sample -> its suite, or None for one that does not count."""
    with open(f"{DATA}/{bench}/tasks.csv", encoding="utf-8") as f:
        dimension = {row["task"]: row.get("dimension") for row in csv.DictReader(f)}

    def suite(sample):
        task = sample.rsplit("-", 1)[0]
        name = dimension[task] or task.split("-")[0]  # LIBERO's tasks are named after their suite
        return None if name in APART else name
    return suite


def ranking(bench):
    """[(rank, agent)], best first, as the site ranks: by the average over suites, each suite weighing the same.

    Agents whose numbers come from their paper take a rank too.
    """
    rows = []
    with open(f"{DATA}/{bench}/agents.json", encoding="utf-8") as f:
        agents = json.load(f)
    suite = suites_of(bench)
    for agent in agents:
        if not re.fullmatch(r"[a-z0-9-]+", agent["id"]):
            sys.exit(f"{bench}: bad id {agent['id']!r}")
        if "reported" in agent:
            average = agent["reported"]["average"] / 100
        else:
            suites = collections.defaultdict(list)
            with open(f"{DATA}/{bench}/results/{agent['id']}.csv", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    suites[suite(row["sample"])].append(int(row["success"]))
            suites.pop(None, None)
            average = sum(sum(s) / len(s) for s in suites.values()) / len(suites)
        rows.append((average, agent))
    rows.sort(key=lambda r: -r[0])
    return [(i + 1, agent) for i, (_, agent) in enumerate(rows)]


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def text(s, x, y, size, weight, tracking=0.0):
    """Outline `s` with its baseline at (x, y); returns the path data and the x where it ends."""
    if weight not in fonts:
        font = instantiateVariableFont(TTFont(f"{HERE}/inter.woff2"), {"wght": weight})
        font.flavor = None
        data = io.BytesIO()
        font.save(data)
        fonts[weight] = font, hb.Font(hb.Face(data.getvalue()))
    font, shaper = fonts[weight]
    missing = {c for c in s if ord(c) not in font.getBestCmap()}
    if missing:
        sys.exit(f"{s!r}: inter.woff2 has no glyph for {' '.join(sorted(missing))}")
    glyphs, scale = font.getGlyphSet(), size / font["head"].unitsPerEm
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(shaper, buf)
    pen = SVGPathPen(glyphs, ntos=num)
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        glyph = glyphs[font.getGlyphName(info.codepoint)]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x + pos.x_offset * scale, y - pos.y_offset * scale)))
        x += pos.x_advance * scale + tracking * size
    return pen.getCommands(), x


def laurel(cx, cy, r=18.5, pairs=6, bottom=78, tip=208):
    """Two mirrored branches along a circle, open at the top; returns the path data of the leaves and of the stems.

    Angles are in degrees, clockwise from the right, for the left branch.
    """
    leaves = stems = ""
    for side in (1, -1):
        def at(x, y):
            return f"{num(cx + side * x)} {num(cy + y)}"

        def leaf(angle, lean, length, width):
            """A pointed leaf that grows from the circle, turned by `lean` radians from the stem's direction."""
            a = math.radians(angle)
            x, y, d = r * math.cos(a), r * math.sin(a), a + math.pi / 2 + lean
            c, s = math.cos(d), math.sin(d)
            mx, my = x + length / 2 * c, y + length / 2 * s
            return (f"M{at(x, y)}Q{at(mx - width * s, my + width * c)} {at(x + length * c, y + length * s)}"
                    f"Q{at(mx + width * s, my - width * c)} {at(x, y)}z")

        first = bottom + 22
        for i in range(pairs):
            angle = first + (tip - first) * i / pairs
            k = 0.78 + 0.22 * math.sin(math.pi * min(1, 0.15 + i / pairs))  # smaller towards both ends
            leaves += leaf(angle, 0.6, 5.7 * k, 2.5 * k) + leaf(angle + 4, -0.6, 6.6 * k, 2.5 * k)
        leaves += leaf(tip, 0, 5.9, 2.1)
        a, b = math.radians(bottom), math.radians(tip)
        stems += f"M{at(r * math.cos(a), r * math.sin(a))}A{r} {r} 0 0 {(1 + side) // 2} {at(r * math.cos(b), r * math.sin(b))}"
    return leaves, stems


def paint(*names):
    """The light colors as attributes, so a viewer that ignores <style> still shows a proper badge; badge() adds the dark ones."""
    return " ".join([f'class="{" ".join(names)}"', *(f'{COLORS[n][0]}="{COLORS[n][1]}"' for n in names)])


def badge(name, bench, rank):
    """54px high, to stand next to the cards of Trendshift and Product Hunt."""
    cx, cy, left = 37, 25.5, 72
    leaves, stems = laurel(cx, cy)
    size = {1: 21, 2: 18}.get(len(str(rank)), 14)
    _, width = text(str(rank), 0, 0, size, 500, -0.03)
    place, _ = text(str(rank), cx - (width + 0.03 * size) / 2, cy + 0.36 * size, size, 500, -0.03)
    top, x1 = text(f"RUA LEADERBOARD · {bench}", left, 21.5, 9.5, 500, 0.06)
    main, x2 = text(name, left, 40, 17, 700, -0.012)
    w = round(max(x1, x2)) + 17
    title = html.escape(f"{name}: #{rank} on {bench}, RUA Leaderboard")
    dark = " ".join(f".{k} {{ {attribute}: {color} }}" for k, (attribute, _, color) in COLORS.items())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="54" viewBox="0 0 {w} 54" role="img" aria-label="{title}">
  <title>{title}</title>
  <style>@media (prefers-color-scheme: dark) {{ {dark} }}</style>
  <rect {paint("card", "edge")} x=".5" y=".5" width="{w - 1}" height="53" rx="10"/>
  <path {paint("stem")} fill="none" stroke-width=".9" stroke-linecap="round" d="{stems}"/>
  <path {paint("leaf")} d="{leaves}"/>
  <path {paint("ink")} d="{place}{main}"/>
  <path {paint("ink2")} d="{top}"/>
</svg>
"""


def snippet(agent, path, base=""):
    bench = path.split("/")[0]
    page = SITE if bench == "libero" else f"{SITE}/{bench}"  # the first benchmark's pages are at the site's root
    name = re.sub(r"([\\\[\]])", r"\\\1", agent["name"])
    return f"[![{name} on the RUA Leaderboard]({base}{path})]({page}/model/{agent['id']}/)"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    page = ["# Rank badges", "",
            f"One for every agent with results on the [RUA Leaderboard]({SITE}/). Copy the line under yours into your README. "
            "The rank follows the leaderboard, and the colors follow the reader's light or dark theme.", "",
            "This branch is generated from [`data/`](https://github.com/Littleor/RUA-Leaderboards/tree/main/data): do not edit it."]
    for bench in sorted(os.listdir(DATA)):
        if not os.path.exists(f"{DATA}/{bench}/agents.json"):
            continue
        if bench not in BENCHES:
            sys.exit(f"{bench}: add its name to BENCHES")
        ranked = ranking(bench)
        if not ranked:  # open for submissions, but nothing here yet
            continue
        os.makedirs(f"{out}/{bench}", exist_ok=True)
        page += ["", f"## {BENCHES[bench]}"]
        for rank, agent in ranked:
            if "reported" in agent:  # no results here, only its paper's numbers
                continue
            path = f"{bench}/{agent['id']}.svg"
            with open(f"{out}/{path}", "w", encoding="utf-8") as f:
                f.write(badge(agent["name"], BENCHES[bench], rank))
            page += ["", snippet(agent, path), "", "```markdown", snippet(agent, path, f"{RAW}/"), "```"]
            print(f"#{rank:<3} {path}")
    with open(f"{out}/README.md", "w", encoding="utf-8") as f:
        f.write("\n".join(page) + "\n")


if __name__ == "__main__":
    main()
