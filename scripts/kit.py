"""Shared shapes, colors and outlined type for the profile artwork."""
import math
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

PETAL, ORCHID, IRIS, INK, VOID = "#EFD4E7", "#A77CC1", "#58368A", "#280D52", "#030015"
FONTS = Path(__file__).resolve().parent / "fonts"
OUT = Path(__file__).resolve().parent.parent / "assets"


def mix(a, b, t):
    p = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    q = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(p, q))


def n(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------- type, always as outlines ----------
class Face:
    def __init__(self, file):
        self.tt = TTFont(FONTS / file)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upm = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(FONTS / file))))

    def layout(self, text, size, track=0):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"liga": False, "lnum": True})
        k, x, out = size / self.upm, 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((self.order[info.codepoint], x + pos.x_offset * k))
            x += pos.x_advance * k + track
        return out, x - track

    def glyph(self, name, size, ox, oy):
        """SVG path data plus flattened contours for one glyph."""
        pen = DecomposingRecordingPen(self.gs)
        self.gs[name].draw(pen)
        k = size / self.upm
        P = lambda p: (ox + p[0] * k, oy - p[1] * k)
        d, rings, cur, last = [], [], [], [0, 0]

        def rel(*pts):
            """Coordinates relative to the last drawn point, tracked after rounding so errors never add up."""
            s, end = "", last[:]
            for p in pts:
                dx, dy = round(p[0] - last[0], 1), round(p[1] - last[1], 1)
                s += "".join(v if v[0] == "-" or not s and i == 0 else " " + v for i, v in enumerate((n(dx), n(dy))))
                end = [last[0] + dx, last[1] + dy]
            last[:] = end
            return s
        for op, a in pen.value:
            if op == "moveTo":
                cur = [P(a[0])]
                last[:] = [0, 0]
                d.append("M" + rel(cur[0]))
            elif op == "lineTo":
                cur.append(P(a[0]))
                d.append("l" + rel(cur[-1]))
            elif op == "qCurveTo":
                pts = [P(p) for p in a]
                for i in range(len(pts) - 1):
                    c = pts[i]
                    e = pts[i + 1] if i == len(pts) - 2 else tuple((u + v) / 2 for u, v in zip(c, pts[i + 1]))
                    s = cur[-1]
                    cur += [tuple((1 - t) ** 2 * s[j] + 2 * t * (1 - t) * c[j] + t * t * e[j] for j in (0, 1))
                            for t in (.2, .4, .6, .8, 1)]
                    d.append("q" + rel(c, e))
            elif op == "curveTo":
                s, (b, c, e) = cur[-1], [P(p) for p in a]
                cur += [tuple((1 - t) ** 3 * s[j] + 3 * t * (1 - t) ** 2 * b[j] + 3 * t * t * (1 - t) * c[j] + t ** 3 * e[j]
                              for j in (0, 1)) for t in (.2, .4, .6, .8, 1)]
                d.append("c" + rel(b, c, e))
            elif op == "closePath":
                rings.append(cur)
                d.append("z")
        return "".join(d), rings

    def path(self, text, size, x, y, track=0, anchor=0):
        g, w = self.layout(text, size, track)
        x -= w * anchor
        return "".join(self.glyph(name, size, x + gx, y)[0] for name, gx in g), w


SYNE, FIG, FIGB = Face("Syne-ExtraBold.ttf"), Face("Figtree-500.ttf"), Face("Figtree-700.ttf")


GLYPHS = {}


def text(face, s, size, x, y, fill, track=0, anchor=0):
    """Outlined text. Each letter shape is stored once per file and reused, which keeps files small."""
    glyphs, w = face.layout(s, size, track)
    x -= w * anchor
    out = ""
    for name, gx in glyphs:
        d = face.glyph(name, size, 0, 0)[0]
        if d:
            key = GLYPHS.setdefault(d, f"g{len(GLYPHS)}")
            out += f'<use href="#{key}" x="{n(x + gx)}" y="{n(y)}"/>'
    return f'<g fill="{fill}">{out}</g>'


# ---------- shards: the one shape family used everywhere ----------
def pathd(poly):
    polys = getattr(poly, "geoms", [poly])
    out = ""
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)[:-1]
            out += "M" + "L".join(f"{n(x)} {n(y)}" for x, y in c) + "Z"
    return out


def shard(rng, x, y, r, light, dark, stretch=1.9, angle=None):
    """A splinter with one lit facet and one shaded facet."""
    a = rng.uniform(0, 180) if angle is None else angle
    top, bot = (0, -r * stretch * rng.uniform(.8, 1.1)), (rng.uniform(-.25, .25) * r, r * stretch * rng.uniform(.6, 1))
    left, right = (-r * rng.uniform(.5, .8), rng.uniform(-.4, .3) * r), (r * rng.uniform(.4, .75), rng.uniform(-.2, .5) * r)
    ridge = (rng.uniform(-.15, .2) * r, rng.uniform(-.1, .3) * r)

    def tr(p):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return f"{n(x + p[0] * c - p[1] * s)} {n(y + p[0] * s + p[1] * c)}"
    return (f'<path fill="{light}" d="M{tr(top)}L{tr(left)}L{tr(bot)}L{tr(ridge)}Z"/>'
            f'<path fill="{dark}" d="M{tr(top)}L{tr(right)}L{tr(bot)}L{tr(ridge)}Z"/>')


def drift(cls, inner, extra=""):
    return f'<g class="{cls}"{extra}>{inner}</g>'


def wrap(w, h, title, css, defs, body):
    """One finished SVG. Loading it as file.svg#still shows the finished picture without motion."""
    used = dict.fromkeys(re.findall(r'href="#(g\d+)"', body + defs))
    short = {key: f"g{i}" for i, key in enumerate(used)}
    shapes = {key: d for d, key in GLYPHS.items()}
    body, defs = (re.sub(r'href="#(g\d+)"', lambda m: f'href="#{short[m[1]]}"', part) for part in (body, defs))
    defs += "".join(f'<path id="{short[key]}" d="{shapes[key]}"/>' for key in used)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" id="still">'
            f'<title>{title}</title><style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}#still:target *{{animation:none!important}}</style>'
            f'<defs><clipPath id="r"><rect width="{w}" height="{h}" rx="22"/></clipPath>{defs}</defs>'
            f'<g clip-path="url(#r)">{body}</g></svg>')


def depth(t):
    """Background color at depth t: 0 is Iris, 1 is Ink, 2 is Void. Panels hand over at the same depth."""
    return mix(IRIS, INK, t) if t <= 1 else mix(INK, VOID, t - 1)


def sky(a, b):
    return (f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{depth(a)}"/>'
            f'<stop offset="1" stop-color="{depth(b)}"/></linearGradient>')


def rect(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"' + (f' rx="{rx}"' if rx else "") + f"{extra}/>"


def sprite(rows, x, y, u, colors):
    """Pixel art from rows of letters. (x, y) is the bottom left corner."""
    runs = {}
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            c, s = row[i], i
            while i < len(row) and row[i] == c:
                i += 1
            if c != ".":
                runs[c] = runs.get(c, "") + f"M{n(x + s * u)} {n(y - (len(rows) - j) * u)}h{n((i - s) * u)}v{n(u)}h{n((s - i) * u)}z"
    return "".join(f'<path shape-rendering="crispEdges" fill="{colors[c]}" d="{d}"/>' for c, d in runs.items())
