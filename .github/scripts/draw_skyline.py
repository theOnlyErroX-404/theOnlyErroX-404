"""Draw the write-ups skyline: one cube per write-up, one stack per day.

Reads the same local checkout of theOnlyErroX-404/cve-writeups as
update_writeups.py (path given as the first argument) and writes
assets/skyline-*.svg. Solid cubes are CVEs, light cubes are everything else.
Standard library only.
"""
import math
import pathlib
import sys
from datetime import date, timedelta

from update_writeups import CVE, meta

LOOP = 24                       # seconds for one slow camera swing
STEPS = 24                      # sampled camera positions per loop
TILT = math.radians(30)
MAX_STACK = 12
GAP = 1.5
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SIZES = {"": (1200, 28, 20), "-phone": (720, 14, 26)}  # width, days, text size
THEMES = {
    "light": {"text": "#59636e", "ground": "#f3f3f3", "edge": "#d0d0d0", "line": "#1f2328",
              "light": ("#ffffff", "#ececec", "#d2d2d2"), "solid": ("#4a4a4a", "#262626", "#0c0c0c"),
              "solid_line": "#000000"},
    "dark": {"text": "#9198a1", "ground": "#161616", "edge": "#3a3a3a", "line": "#8d8d8d",
             "light": ("#3b3b3b", "#292929", "#1b1b1b"), "solid": ("#ffffff", "#dcdcdc", "#b0b0b0"),
             "solid_line": "#ffffff"},
}


def load(root):
    """Return {day: [number of CVEs, number of other write-ups]}."""
    days = {}
    for f in pathlib.Path(root).glob("[0-9][0-9][0-9][0-9]/*/README.md"):
        published = meta(f.read_text(encoding="utf-8")).get("published")
        if published:
            row = days.setdefault(date.fromisoformat(published), [0, 0])
            row[0 if CVE.match(f.parent.name) else 1] += 1
    return days


def num(v):
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def angles():
    return [math.radians(15 + 6 * math.sin(2 * math.pi * i / STEPS)) for i in range(STEPS + 1)]


def project(x, y, z, a):
    return (x * math.cos(a) - y * math.sin(a),
            (x * math.sin(a) + y * math.cos(a)) * math.sin(TILT) - z * math.cos(TILT))


def animated(values, tag):
    if len(set(values)) == 1:
        return ""
    return f'<animate{tag} values="{";".join(values)}" dur="{LOOP}s" repeatCount="indefinite"/>'


def polygon(corners, scale, attrs, move):
    frames = [" ".join(",".join(num(c * scale) for c in project(*p, a)) for p in corners) for a in angles()]
    inner = animated(frames, ' attributeName="points"') if move else ""
    return f'<polygon {attrs} points="{frames[0]}">{inner}</polygon>'


def placed(point, scale, body, move):
    frames = [" ".join(num(c * scale) for c in project(*point, a)) for a in angles()]
    inner = animated(frames, 'Transform attributeName="transform" type="translate"') if move else ""
    return f'<g transform="translate({frames[0]})">{inner}{body}</g>'


def scene(days, span, scale, size, c, move):
    k = "m" if move else "s"
    last = max(days)
    first = max(min(days), last - timedelta(days=span - 1))
    n = (last - first).days + 1
    x_of = lambda i: (i - (n - 1) / 2) * GAP
    h, r = .47, n * GAP / 2
    out = ["<defs>"]
    for kind in ("light", "solid"):
        line = c["line"] if kind == "light" else c["solid_line"]
        out.append(f'<g id="{k}{kind}" stroke="{line}" stroke-width="1.1" stroke-linejoin="round">')
        for fill, face in zip(c[kind], (
                [(-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)],
                [(h, -h, h), (h, h, h), (h, h, -h), (h, -h, -h)],
                [(-h, h, h), (h, h, h), (h, h, -h), (-h, h, -h)])):
            out.append(polygon(face, scale, f'fill="{fill}"', move))
        out.append("</g>")
    out.append("</defs>")
    ground = [(-r, -1, 0), (r, -1, 0), (r, 1, 0), (-r, 1, 0)]
    out.append(polygon(ground, scale, f'fill="{c["ground"]}" stroke="{c["edge"]}"', move))
    every = 7 if n > 14 else 3
    for i in range(n):
        day = first + timedelta(days=i)
        cves, other = days.get(day, (0, 0))
        stack = (["solid"] * cves + ["light"] * other)[:MAX_STACK]
        for z, kind in enumerate(stack):
            out.append(placed((x_of(i), 0, z + .5), scale, f'<use href="#{k}{kind}"/>', move))
        if (n - 1 - i) % every == 0:
            label = f'<text y="{size}" text-anchor="middle">{day.day} {day:%b}</text>'
            out.append(placed((x_of(i), 1.35, 0), scale, label, move))
    return "".join(out), n


def draw(days, theme, width, span, size):
    c = THEMES[theme]
    last = max(days)
    first = max(min(days), last - timedelta(days=span - 1))
    n = (last - first).days + 1
    shown = [first + timedelta(days=i) for i in range(n)]
    # Fit the widest camera position inside the picture, labels included.
    scale = min(46, (width - 3.4 * size) / (n * GAP + 1))
    top = bottom = 0
    for a in angles():
        for i, day in enumerate(shown):
            x = (i - (n - 1) / 2) * GAP
            tall = min(MAX_STACK, sum(days.get(day, (0, 0))))
            top = min(top, project(x - .5, -.5, tall, a)[1])
            bottom = max(bottom, project(x + .5, 1.35, 0, a)[1])
    y0 = -top * scale + 14
    legend_y = y0 + bottom * scale + size * 3
    height = round(legend_y + size * .8)
    key = lambda x, kind, label: (
        f'<rect x="{x}" y="{legend_y - size * .75:.1f}" width="{size * .8:.1f}" height="{size * .8:.1f}" '
        f'fill="{c[kind][0 if kind == "light" or theme == "dark" else 1]}" stroke="{c["line"]}"/>'
        f'<text x="{x + size * 1.3:.1f}" y="{legend_y:.1f}">{label}</text>')
    legend = key(8, "solid", "CVE") + key(8 + size * 5, "light", "Extortion claims and other cases")
    body = lambda move: f'<g transform="translate({width / 2} {y0:.1f})">{scene(days, span, scale, size, c, move)[0]}</g>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-labelledby="t"><title id="t">Write-ups per day, one cube each, '
        f'{first.day} {first:%b} to {last.day} {last:%b %Y}</title>'
        '<style>.still{display:none}@media(prefers-reduced-motion:reduce){.live{display:none}.still{display:inline}}'
        f'text{{font:{size}px {FONT};fill:{c["text"]}}}</style>'
        f'<g class="live">{body(True)}</g><g class="still">{body(False)}</g>{legend}</svg>\n')


def main():
    days = load(sys.argv[1])
    for name, (width, span, size) in SIZES.items():
        for theme in THEMES:
            path = pathlib.Path(f"assets/skyline{name}-{theme}.svg")
            path.write_text(draw(days, theme, width, span, size), encoding="utf-8")


if __name__ == "__main__":
    main()
