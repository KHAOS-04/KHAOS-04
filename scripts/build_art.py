"""Draws every fixed panel of the profile as a self-contained animated SVG.

Usage: pip install fonttools uharfbuzz shapely && python scripts/build_art.py
To change wording, edit the text(...) lines below and run it again.
"""
import json
import math
import random
from pathlib import Path

from shapely.geometry import MultiPoint, Polygon
from shapely.ops import voronoi_diagram

from kit import *


def shatter(rings, rng, pieces):
    shape = None
    for r in sorted((Polygon(r).buffer(0) for r in rings), key=lambda p: -p.area):
        shape = r if shape is None else shape.symmetric_difference(r)
    x0, y0, x1, y1 = shape.bounds
    seeds = MultiPoint([(rng.uniform(x0, x1), rng.uniform(y0, y1)) for _ in range(pieces)])
    out = []
    for cell in voronoi_diagram(seeds, envelope=shape.envelope.buffer(5)).geoms:
        c = shape.intersection(cell)
        for g in getattr(c, "geoms", [c]):
            if g.geom_type == "Polygon" and g.area > 1:
                out.append(g)
    return out


# ---------- header ----------
def header(phone):
    rng = random.Random(4)
    if phone:
        W, H, lines, tag = 400, 400, [("KIA", 212, 24, 152), ("SOGUILON", 352, 24, 192)], (26, 230, 17)
    else:
        W, H, lines, tag = 860, 440, [("KIA", 412, 40, 172), ("SOGUILON", 780, 40, 250)], (44, 326, 20)
    solid, bits = "", ""
    for word, width, x, y in lines:
        size = 100 * width / SYNE.layout(word, 100)[1]
        for name, gx in SYNE.layout(word, size)[0]:
            d, rings = SYNE.glyph(name, size, x + gx, y)
            solid += d
            for p in shatter(rings, rng, 6 if phone else 8):
                c = p.centroid
                tx, ty = rng.uniform(-.05, 1.05) * W - c.x, rng.uniform(-.05, 1.05) * H - c.y
                bits += (f'<path style="--x:{n(tx)}px;--y:{n(ty)}px;--r:{rng.randint(-200, 200)}deg;'
                         f'--s:{rng.uniform(.5, 2.1):.2f};--d:{rng.uniform(0, .04):.2f}s;--o:{rng.uniform(.3, .95):.2f}" d="{pathd(p)}"/>')
    # Timeline: drift in, hang, get yanked inward, slam at 1.1s, then the shock runs through everything.
    ox, oy = W / 2, lines[0][3] + 4
    k = .5 if phone else 1

    def shake(name, amp, punch):
        steps = [(7, -.4, .5, punch), (15, 1, -.7, -.35 * punch), (24, -.9, -.5, .3 * punch), (34, .7, .6, -.1 * punch),
                 (45, -.5, .35, 0), (57, .35, -.25, 0), (70, -.2, .15, 0), (84, .1, -.08, 0)]
        return (f"@keyframes {name}{{0%,100%{{transform:none}}" + "".join(
            f"{p}%{{transform:translate({x * amp:.1f}px,{y * amp:.1f}px) scale({1 + z:.3f})}}" for p, x, y, z in steps) + "}")

    def pull(name, inn, out):
        return (f"@keyframes {name}{{0%,32%{{transform:none;animation-timing-function:cubic-bezier(.7,0,.9,.5)}}"
                f"57%{{transform:scale({inn});animation-timing-function:cubic-bezier(.1,.8,.3,1)}}"
                f"66%{{transform:scale({out});animation-timing-function:cubic-bezier(.4,0,.3,1)}}100%{{transform:none}}}}")
    css = (
        "@keyframes in{0%{opacity:0;transform:translate(var(--x),var(--y)) rotate(var(--r)) scale(var(--s))}"
        "14%{opacity:var(--o)}"
        "46%{opacity:var(--o);transform:translate(calc(var(--x)*.92),calc(var(--y)*.92)) rotate(calc(var(--r)*.85)) scale(var(--s));"
        "animation-timing-function:cubic-bezier(.3,0,.5,1)}"
        "62%{opacity:var(--o);transform:translate(calc(var(--x)*1.04),calc(var(--y)*1.04)) rotate(calc(var(--r)*.75)) scale(var(--s));"
        "animation-timing-function:cubic-bezier(.8,0,.95,.55)}"
        "85%{opacity:1}100%{opacity:1;transform:none}}"
        "@keyframes show{0%{opacity:0}100%{opacity:1}}"
        "@keyframes ring{0%{opacity:0;transform:scale(.25,.2)}6%{opacity:.95}100%{opacity:0;transform:scale(1.5,1.7)}}"
        "@keyframes glow{0%{opacity:0;transform:scale(.6)}14%{opacity:.8}100%{opacity:0;transform:scale(1.25)}}"
        "@keyframes fly{0%{opacity:0;transform:none}5%{opacity:1}60%{opacity:.9}100%{opacity:0;transform:translate(var(--x),var(--y)) rotate(var(--r))}}"
        + shake("jolt", 9 * k, .085) + shake("quake", 5 * k, .012)
        + pull("p1", .97, 1.03) + pull("p2", .9, 1.09) + pull("p3", .8, 1.2) +
        "@keyframes a{to{transform:translate(9px,-5px)}}@keyframes b{to{transform:translate(-20px,8px)}}"
        "@keyframes c{to{transform:translate(34px,-12px)}}@keyframes e{to{transform:translate(-58px,-14px)}}"
        ".n path{transform-box:fill-box;transform-origin:center;animation:in 1.07s var(--d) linear both}"
        ".s{animation:show .05s 1.1s both}.t{animation:show .4s 1.45s both}"
        f".j,.q,.p1,.p2,.p3,.o{{transform-origin:{n(ox)}px {n(oy)}px}}"
        ".j{animation:jolt .6s 1.1s linear}.q{animation:quake .6s 1.11s linear}"
        ".p1{animation:p1 1.93s}.p2{animation:p2 1.93s}.p3{animation:p3 1.93s}"
        ".o{opacity:0;animation:ring .75s 1.1s cubic-bezier(.1,.7,.3,1)}.o2{animation-delay:1.16s;animation-duration:.95s}"
        ".gl{animation-name:glow;animation-duration:.6s}"
        ".d path{opacity:0;transform-box:fill-box;transform-origin:center;animation:fly .9s 1.1s cubic-bezier(.08,.75,.3,1)}"
        ".a{animation:a 10s ease-in-out infinite alternate}.b{animation:b 9s ease-in-out infinite alternate}"
        ".c{animation:c 8s ease-in-out infinite alternate}.e{animation:e 10s ease-in-out infinite alternate}")
    defs = (
        f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{mix(PETAL, ORCHID, .45)}"/>'
        f'<stop offset=".42" stop-color="{mix(PETAL, ORCHID, .8)}"/><stop offset="{'.72' if phone else '.7'}" stop-color="{mix(ORCHID, IRIS, .3 if phone else .75)}"/>'
        f'<stop offset="1" stop-color="{IRIS}"/></linearGradient>'
        f'<radialGradient id="l"><stop stop-color="{PETAL}"/><stop offset="1" stop-color="{PETAL}" stop-opacity="0"/></radialGradient>'
        '<filter id="f" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"/></filter>'
        '<filter id="h" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5"/></filter>')
    U = W / 860 if not phone else .62
    b = f'<rect width="{W}" height="{H}" fill="url(#g)"/>'
    b += f'<ellipse cx="{W * .66:.0f}" cy="{H * .2:.0f}" rx="{W * .5:.0f}" ry="{H * .46:.0f}" fill="url(#l)" opacity=".75"/>'
    # layer 1: dust
    dust = "".join(f'<circle cx="{n(rng.uniform(0, W))}" cy="{n(rng.uniform(0, H * .52))}" r="{n(rng.uniform(.7, 1.9))}"/>'
                   for _ in range(26 if phone else 54))
    b += drift("p1", drift("a", dust, f' fill="{PETAL}" opacity=".85"'))
    # layer 2: far splinters, soft; a loose flock right of KIA
    far = ""
    for _ in range(9 if phone else 17):
        far += shard(rng, W * rng.uniform(.45, 1), H * rng.uniform(.02, .3), rng.uniform(5, 13) * (U if phone else 1),
                     mix(PETAL, ORCHID, .25), mix(PETAL, ORCHID, .85))
    b += drift("p2", drift("b", f'<g filter="url(#f)" opacity=".8">{far}</g>'))
    # layer 3: mid splinters, crisp
    mid = ""
    for px, py, pr in [(.57, .2, 17), (.66, .11, 10), (.735, .25, 25), (.83, .13, 15), (.915, .27, 11), (.94, .1, 21), (.62, .3, 7)]:
        mid += shard(rng, W * px, H * py, pr * (.62 if phone else 1), ORCHID, IRIS)
    b += drift("p3", drift("c", mid))
    # the name
    rx, ry = W * .46, H * .4
    b += f'<ellipse class="o gl" cx="{n(ox)}" cy="{n(oy)}" rx="{n(rx)}" ry="{n(ry)}" fill="url(#l)"/>'
    b += "".join(f'<ellipse class="o{c}" cx="{n(ox)}" cy="{n(oy)}" rx="{n(rx)}" ry="{n(ry)}" fill="none" stroke="{PETAL}" stroke-width="{w}"/>'
                 for c, w in (("", 5 * k), (" o2", 2 * k)))
    chips = ""
    for i in range(16 if phone else 28):
        an = math.tau * i / (16 if phone else 28) + rng.uniform(-.1, .1)
        sx, sy, far_ = ox + math.cos(an) * W * .4, oy + math.sin(an) * H * .2, rng.uniform(70, 190) * k
        c = Polygon([(sx + math.cos(t) * q, sy + math.sin(t) * q) for t, q in
                     ((an, rng.uniform(7, 15) * (k + .2)), (an + 2.2, rng.uniform(3, 7) * (k + .2)), (an + 4, rng.uniform(3, 7) * (k + .2)))])
        chips += (f'<path style="--x:{n(math.cos(an) * far_)}px;--y:{n(math.sin(an) * far_)}px;--r:{rng.randint(-160, 160)}deg" '
                  f'fill="{rng.choice([PETAL, VOID, INK])}" d="{pathd(c)}"/>')
    b += f'<g class="d">{chips}</g>'
    b += f'<g class="j"><g class="n" fill="{VOID}">{bits}</g><path class="s" fill="{VOID}" d="{solid}"/></g>'
    # layer 4: reef rising out of the deep
    reef = ""
    z = .8 if phone else 1
    for cx, big in [(.02, 92), (.14, 46), (.79, 58), (.95, 104)]:
        for off, scale, lean in [(-.55, .62, -26), (.6, .74, 23), (.05, 1, -5)]:
            r = big * z * scale
            reef += shard(rng, W * cx + off * big * z, H + r * .55, r, mix(IRIS, INK, .15 + .3 * (1 - scale)),
                          mix(IRIS, INK, .85), 1.75, lean + rng.uniform(-5, 5))
    b += drift("q", drift("b", reef))
    b += f'<g class="t">{text(FIGB, "KHAOS-04 · Philippines", tag[2], tag[0], tag[1], PETAL if not phone else VOID, .3)}</g>'
    # layer 5: closest, out of focus
    near = shard(rng, W * .87, H * 1.02, 46 * U, INK, VOID, 1.8, 38) + shard(rng, W * .11, H * 1.05, 34 * U, INK, VOID, 1.8, -40)
    b += drift("e", f'<g filter="url(#h)" opacity=".75">{near}</g>')
    return wrap(W, H, "Kia Soguilon, KHAOS-04, Philippines", css, defs, b)


# ---------- Kritter Code card ----------
CRITTER = """
..PP............
..PPP.......P...
..POPP....PPP...
...POPPPPPPOP...
..PPPPPPPPPPPP..
.PPPPPPPPPPPPPP.
.PPPPPPPPPPPPPP.
.PPPVVPPPPVVPPP.
.PPPVVPPPPVVPPP.
.OOPPPPPPPPPPOO.
.PPPPPPPPPPPPPP.
.PPPPPPPPPPPPPP.
..PPPPPPPPPPPP..
..OPPPPPPPPPPO..
...OO......OO...
""".split()


def critter(x, y, u):
    """Original pixel critter. (x, y) is its bottom centre."""
    x0, y0 = x - 8 * u, y - len(CRITTER) * u
    runs = {"P": "", "O": "", "V": ""}
    for j, row in enumerate(CRITTER):
        i = 0
        while i < 16:
            c, s = row[i], i
            while i < 16 and row[i] == c:
                i += 1
            if c != ".":
                runs[c] += f"M{n(x0 + s * u)} {n(y0 + j * u)}h{n((i - s) * u)}v{n(u)}h{n((s - i) * u)}z"
    px = lambda c, r, w, h, f, k="": f'<rect{k} x="{n(x0 + c * u)}" y="{n(y0 + r * u)}" width="{n(w * u)}" height="{n(h * u)}" fill="{f}"/>'
    s = "".join(f'<path shape-rendering="crispEdges" fill="{f}" d="{runs[c]}"/>' for c, f in (("P", PETAL), ("O", ORCHID), ("V", VOID)))
    calm = px(7, 9, 2, 1, VOID)
    loud = px(6, 9, 4, 3, VOID) + px(7, 11, 2, 1, ORCHID)
    return f'{s}<g class="calm" opacity="0">{calm}</g><g class="say">{loud}</g>'


def kritter(phone):
    rng = random.Random(11)
    W, H = (400, 520) if phone else (860, 330)
    T = 12
    typed = "ask Bibo to shout"
    # window
    wx, wy, ww, wh = (20, 214, 360, 284) if phone else (376, 34, 450, 262)
    fs = 17 if phone else 18
    lh = 29
    code = [(0, [("critter ", ORCHID), ("Bibo:", PETAL)]), (1, [("energy = 20", PETAL)]),
            (1, [("teach ", ORCHID), ("shout:", PETAL)]), (2, [("say ", ORCHID), ('"HUNGRY!!!"', PETAL)])]
    cx, cy = wx + 24, wy + 72
    body = ""
    for i, (ind, parts) in enumerate(code):
        x = cx + ind * 22
        for s, col in parts:
            body += text(FIG, s, fs, x, cy + i * lh, col)
            x += FIG.layout(s + ".", fs)[1] - FIG.layout(".", fs)[1]
    ty = cy + 4 * lh + 17
    css = ""
    chars, start, step = "", 6, 1.35      # percent of the loop
    glyphs, tw = FIGB.layout(typed, fs)
    j = 0
    for i, (name, gx) in enumerate(glyphs):
        if typed[i] == " ":
            continue
        d, _ = FIGB.glyph(name, fs, cx + gx, ty)
        p = start + i * step
        css += f"@keyframes k{j}{{0%,{p:.2f}%{{opacity:0}}{p + .02:.2f}%,93%{{opacity:1}}97%,100%{{opacity:0}}}}.k{j}{{animation-name:k{j}}}"
        chars += f'<path class="k k{j}" d="{d}"/>'
        j += 1
    hit = start + len(typed) * step + 4
    css += (
        f".k,.say,.calm,.hop,.bub{{animation-duration:{T}s;animation-delay:-6s;animation-iteration-count:infinite}}"
        ".k{animation-timing-function:linear}"
        f"@keyframes say{{0%,{hit}%{{opacity:0}}{hit + .1}%,90%{{opacity:1}}90.1%,100%{{opacity:0}}}}"
        f"@keyframes calm{{0%,{hit}%{{opacity:1}}{hit + .1}%,90%{{opacity:0}}90.1%,100%{{opacity:1}}}}"
        f"@keyframes hop{{0%,{hit - 2}%{{transform:none}}{hit}%{{transform:translateY(3px)}}{hit + 4}%{{transform:translateY(-9px)}}{hit + 10}%,100%{{transform:none}}}}"
        f"@keyframes bub{{0%,{hit}%{{opacity:0;transform:translateY(8px)}}{hit + 3}%,89%{{opacity:1;transform:none}}92%,100%{{opacity:0;transform:none}}}}"
        ".say{animation-name:say}.calm{animation-name:calm}.hop{animation-name:hop;animation-timing-function:ease-in-out}.bub{animation-name:bub;animation-timing-function:ease-out}"
        "@keyframes a{to{transform:translate(12px,-8px)}}@keyframes b{to{transform:translate(-26px,12px)}}"
        ".a{animation:a 10s -4s ease-in-out infinite alternate}.b{animation:b 8s -3s ease-in-out infinite alternate}")
    defs = (f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{IRIS}"/>'
            f'<stop offset="1" stop-color="{mix(IRIS, INK, .55)}"/></linearGradient>'
            '<filter id="f" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5"/></filter>')
    b = f'<rect width="{W}" height="{H}" fill="url(#g)"/>'
    lo, hi, dk = mix(ORCHID, IRIS, .45), mix(ORCHID, IRIS, .7), mix(IRIS, INK, .4)
    spots = [(.9, .29, 15), (.7, .345, 9), (.55, .33, 6)] if phone else [(.05, .93, 17), (.14, .84, 8), (.36, .1, 12), (.4, .9, 10), (.985, .5, 13)]
    b += drift("a", f'<g filter="url(#f)">{"".join(shard(rng, W * x + 14, H * y - 10, r * 1.5, hi, dk) for x, y, r in spots)}</g>')
    b += drift("b", "".join(shard(rng, W * x, H * y, r, lo, dk) for x, y, r in spots))
    # words
    if phone:
        b += text(SYNE, "Kritter Code", 35, 22, 60, PETAL)
        for i, s in enumerate(["My own programming language", "for beginners, with a retro IDE."]):
            b += text(FIG, s, 19, 23, 98 + i * 26, PETAL)
        b += text(FIGB, "Built in Java", 17, 23, 176, PETAL)
    else:
        b += text(SYNE, "Kritter", 54, 38, 98, PETAL) + text(SYNE, "Code", 54, 38, 148, PETAL)
        for i, s in enumerate(["My own programming language", "for beginners, with a retro IDE."]):
            b += text(FIG, s, 19, 40, 194 + i * 26, PETAL)
        b += text(FIGB, "Built in Java", 17, 40, 262, PETAL)
    # IDE window, hard offset shadow for the retro feel
    b += f'<rect x="{wx + 7}" y="{wy + 7}" width="{ww}" height="{wh}" rx="10" fill="{VOID}" opacity=".45"/>'
    b += f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="10" fill="{INK}"/>'
    b += f'<path d="M{wx} {wy + 36}V{wy + 10}a10 10 0 0 1 10-10H{wx + ww - 10}a10 10 0 0 1 10 10V{wy + 36}Z" fill="{ORCHID}"/>'
    b += text(FIGB, "bibo", 15, wx + 24, wy + 23.5, VOID, .3)
    for i in range(3):
        b += shard(rng, wx + ww - 24 - i * 21, wy + 18, 6.5, INK, IRIS, 1.25, 20 + i * 25)
    b += body
    # the live line
    b += f'<rect x="{wx + 12}" y="{ty - 24}" width="{n(tw + 26)}" height="36" rx="6" fill="{IRIS}"/>'
    b += f'<g fill="{PETAL}">{chars}</g>'
    # critter
    u = 6 if phone else 8
    kx, ky = wx + ww - (68 if phone else 98), wy + wh - (20 if phone else 26)
    b += f'<ellipse cx="{kx}" cy="{ky + 2}" rx="{n(6.6 * u)}" ry="5" fill="{VOID}" opacity=".55"/>'
    b += f'<g class="hop">{critter(kx, ky, u)}</g>'
    top = ky - 15 * u - 16
    bw = 116 if phone else 128
    b += (f'<g class="bub"><rect x="{n(kx - bw / 2)}" y="{n(top - 38)}" width="{bw}" height="36" rx="8" fill="{PETAL}"/>'
          f'<path fill="{PETAL}" d="M{n(kx - 8)} {n(top - 3)}h16l-9 11z"/>'
          f'{text(FIGB, "HUNGRY!!!", 17 if phone else 19, kx, top - 14, VOID, 0, .5)}</g>')
    return wrap(W, H, "Kritter Code: a programming language for beginners, with a retro IDE", css, defs, b)



# ---------- half-width project cards ----------
CW, CH = 416, 300
SCREEN = (16, 16, 384, 168)


def card(title, name, hook, small, d0, d1, css, defs, picture):
    """hook is the normal text. small, when given, is the shorter text for the narrow-screen version."""
    x, y, w, h = SCREEN
    H = 386 if small else CH
    b = f'<rect width="{CW}" height="{H}" fill="url(#g)"/>'
    b += rect(x + 5, y + 5, w, h, VOID, 10, ' opacity=".4"') + rect(x, y, w, h, depth(min(2, d0 + .75)), 10)
    b += f'<g clip-path="url(#v)">{picture}</g>'
    if small:
        b += text(SYNE, name, min(42, 3720 / SYNE.layout(name, 10)[1]), 22, 242, PETAL)
        b += "".join(text(FIG, line, 30, 23, 286 + i * 35, PETAL) for i, line in enumerate(small))
    else:
        b += text(SYNE, name, 28, 22, 226, PETAL)
        b += "".join(text(FIG, line, 17, 23, 254 + i * 23, PETAL) for i, line in enumerate(hook))
    defs = sky(d0, d1) + f'<clipPath id="v"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/></clipPath>' + defs
    # a little clear space under the card, because GitHub stacks images with no gap
    return wrap(CW, H, title, css, defs, b).replace(f'viewBox="0 0 {CW} {H}" width="{CW}" height="{H}"', f'viewBox="0 0 {CW} {H + 8}" width="{CW}" height="{H + 8}"', 1)


def infolens(phone=False):
    lines = [("Totoo ba ito?", 44, 66), ("Check the source first.", 118, 108), ("Sino ang nagsabi?", 58, 150)]
    words = "".join(text(FIGB, s, 23, x, y, PETAL) for s, x, y in lines)
    stops = [(0, -112, -20), (22, 4, -22), (44, 92, 2), (62, 30, 10), (80, -62, 28), (100, -112, -20)]
    path = lambda name, k: f"@keyframes {name}{{" + "".join(f"{p}%{{transform:translate({x * k}px,{y * k}px)}}" for p, x, y in stops) + "}"
    css = path("l", 1) + path("m", -1) + ".l{animation:l 16s ease-in-out infinite}.m{animation:m 16s ease-in-out infinite}"
    defs = (f'<g id="w">{words}</g><clipPath id="c"><circle cx="208" cy="100" r="57"/></clipPath>'
            '<filter id="f" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>')
    pic = '<use href="#w" filter="url(#f)" opacity=".6"/>'
    pic += (f'<g class="l"><path d="M250 142l26 26" stroke="{ORCHID}" stroke-width="11" stroke-linecap="round"/>'
            f'<g clip-path="url(#c)"><circle cx="208" cy="100" r="57" fill="{INK}"/><g class="m"><use href="#w"/></g></g>'
            f'<circle cx="208" cy="100" r="58" fill="none" stroke="{ORCHID}" stroke-width="5"/>'
            f'<path d="M170 78a44 44 0 0 1 22-19" fill="none" stroke="{PETAL}" stroke-width="3" stroke-linecap="round" opacity=".7"/></g>')
    return card("Infolens: a Chrome extension for judging online content", "Infolens",
                ["A Chrome extension for judging online", "content in English, Filipino and Taglish."], phone and ["A Chrome extension", "for judging online", "content."], .55, .85, css, defs, pic)


def nibbli(phone=False):
    cols = [30, 151, 272]
    cw = 114
    pic = ""
    note = lambda x, y, f, bar: rect(x, y, cw - 16, 32, f, 6) + rect(x + 9, y + 9, 48, 5, bar, 2) + rect(x + 9, y + 18, 32, 5, bar, 2)
    for i, x in enumerate(cols):
        pic += rect(x, 30, cw, 140, mix(IRIS, INK, .45), 8) + rect(x + 8, 40, [40, 52, 34][i], 7, ORCHID, 3)
    for x, y in ((cols[0] + 8, 56), (cols[0] + 8, 132), (cols[1] + 8, 94), (cols[2] + 8, 56)):
        pic += note(x, y, IRIS, ORCHID)
    hx, hy = cols[2] + 8, 94
    A, B, Z = (-242, 0), (-121, -38), (0, 0)      # card slots, relative to its finished place
    t = lambda p, q, extra="": f"{p}{{transform:translate({q[0]}px,{q[1]}px){extra}}}"
    css = ("@keyframes m{" + t("0%,10%", A) + t("28%,44%", B) + t("62%,100%", Z) + "}"
           "@keyframes o{0%{opacity:0}5%,89%{opacity:1}94%,100%{opacity:0}}"
           "@keyframes x{" + t("0%", (-190, 70)) + t("9%,10%", A) + t("28%,30%", B) + t("40%,86%", (-150, 34)) + t("100%", (-190, 70)) + "}"
           "@keyframes y{" + t("0%,26%", (26, 52)) + t("42%,44%", B) + t("62%,64%", Z) + t("76%,100%", (26, 52)) + "}"
           ".m,.o,.x,.y{animation:m 14s -9s ease-in-out infinite}.o{animation-name:o}.x{animation-name:x}.y{animation-name:y}")
    pic += f'<g class="o"><g class="m">{note(hx, hy, PETAL, IRIS)}</g></g>'
    cur = lambda c, col: (f'<g class="{c}"><path d="M{hx + 62} {hy + 18}l5 25 6.5-8.5 10.5-1.5z" fill="{col}" stroke="{VOID}" '
                          f'stroke-width="2" stroke-linejoin="round"/></g>')
    pic += cur("x", ORCHID) + cur("y", PETAL)
    return card("Nibbli: a cozy real-time workspace for small teams", "Nibbli",
                ["A cozy workspace for small teams, with", "live cursors, a shared board and chat."], phone and ["A cozy workspace", "with live cursors and", "a shared board."], .55, .85, css, "", pic)


def ventriq(phone=False):
    rng = random.Random(8)
    base = 104
    beat = [(0, 0), (22, 0), (30, -9), (39, 0), (48, 0), (53, 12), (62, -58), (71, 34), (78, 0), (92, 0), (103, -15), (115, 0), (123, 0)]
    pts = [(24 + k * 123 + x, base + y) for k in range(3) for x, y in beat]
    seg, tot = [], 0
    for p, q in zip(pts, pts[1:]):
        L = math.dist(p, q)
        seg.append((tot, L, p, q))
        tot += L
    dots = ""
    N = 54
    for i in range(N):
        s = tot * (i + .5) / N
        o, L, p, q = next(z for z in seg if z[0] + z[1] >= s)
        f = (s - o) / L if L else 0
        lx, ly = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        hot = lx > 208
        sx = min(384, max(34, rng.gauss(278 if hot else 134, 42)))
        sy = min(170, max(32, rng.gauss(72 if hot else 130, 21)))
        dots += (f'<circle cx="{n(sx)}" cy="{n(sy)}" r="4.6" fill="{PETAL if hot else ORCHID}" '
                 f'style="--x:{n(lx - sx)}px;--y:{n(ly - sy)}px;--d:{-7 - rng.uniform(0, .7):.2f}s"/>')
    css = ("@keyframes p{0%,14%,100%{transform:translate(var(--x),var(--y))}40%,78%{transform:none}}"
           "@keyframes q{0%,12%,100%{opacity:1}24%,90%{opacity:0}}@keyframes z{0%,34%,86%,100%{opacity:0}44%,76%{opacity:.8}}"
           ".p circle{animation:p 14s var(--d) cubic-bezier(.6,0,.3,1) infinite}.q{animation:q 14s -7s infinite}.z{animation:z 14s -7s infinite}")
    pic = f'<path class="z" d="M150 24L262 178" stroke="{PETAL}" stroke-width="2" stroke-dasharray="6 6" opacity=".8"/>'
    pic += (f'<path class="q" opacity="0" d="M{"L".join(f"{n(x)} {n(y)}" for x, y in pts)}" fill="none" stroke="{ORCHID}" '
            f'stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/><g class="p" stroke="{INK}" stroke-width="1.5">{dots}</g>')
    return card("VentrIQ: exploring heart disease data with machine learning", "VentrIQ",
                ["Explores heart disease data with", "machine learning, from notebook to web app."], phone and ["Explores heart disease", "data with machine", "learning."], .85, 1.15, css, "", pic)


HERO = """
...HHHH....
..HHHHHH...
.HHHPPPP...
HHHPPVPV...
HH.PPPPP...
H...PPP....
...IIIIII..
..PIIIIIP..
..P.III.P..
...IIIII...
...IIIIII..
...PP..PP..
..PP....P..
..VV....VV.
""".split()
FLOWER = """
..P..
.PPP.
PPVPP
.PPP.
..O..
.OO..
..OO.
..O..
""".split()


def bloom(phone=False):
    rng = random.Random(3)
    g, T = 164, 12
    css = (f".h,.k,.f{{animation:h {T}s -5.5s infinite}}"
           "@keyframes h{0%{transform:translate(-372px,0);animation-timing-function:ease-in}"
           "14%{transform:translate(-262px,0);animation-timing-function:cubic-bezier(.2,.6,.6,1)}"
           "24%{transform:translate(-164px,-44px);animation-timing-function:cubic-bezier(.4,0,.8,.5)}"
           "33%{transform:translate(-78px,0);animation-timing-function:cubic-bezier(.2,.6,.3,1)}"
           "44%,82%{transform:none;animation-timing-function:ease-in}94%,100%{transform:translate(110px,0)}}"
           "@keyframes k{0%,8%{opacity:0}16%,32%{opacity:.8}42%,82%{opacity:0}88%{opacity:.8}94%,100%{opacity:0}}.k{animation-name:k}"
           ".f{transform-box:fill-box;transform-origin:50% 100%}")
    stars = "".join(rect(rng.randrange(20, 396, 4), rng.randrange(20, 90, 4), 4, 4, ORCHID, 0, f' opacity="{rng.choice([.35, .6, .9])}"') for _ in range(20))
    hills = "".join(rect(16 + i * 24, g - h * 8, 24, h * 8, mix(IRIS, INK, .35)) for i, h in enumerate([2, 3, 5, 6, 6, 4, 3, 2, 2, 4, 5, 7, 8, 7, 5, 3]))
    pic = f'<g shape-rendering="crispEdges">{stars}{hills}</g>'
    for i, x in enumerate([44, 86, 124, 166, 206, 246, 284]):
        u = [4, 3, 4, 3, 4, 3, 4][i]
        p = 7 + 34 * (x - 10) / 330
        css += f"@keyframes f{i}{{0%,{p:.1f}%{{transform:scale(0)}}{p + 6:.1f}%,{89 + i * .6:.1f}%{{transform:none}}{95 + i * .6:.1f}%,100%{{transform:scale(0)}}}}.f{i}{{animation-name:f{i};animation-timing-function:cubic-bezier(.2,.8,.3,1)}}"
        pic += f'<g class="f f{i}">{sprite(FLOWER, x, g, u, {"P": PETAL if i % 2 == 0 else mix(PETAL, ORCHID, .6), "V": IRIS, "O": ORCHID})}</g>'
    pic += f'<g shape-rendering="crispEdges">{rect(16, g, 384, 20, IRIS)}{rect(16, g, 384, 4, ORCHID)}</g>'
    trail = "".join(rect(336 - w, g - y, w, 4, PETAL) for w, y in ((44, 44), (62, 30), (36, 14)))
    pic += f'<g class="h"><g class="k" opacity="0">{trail}</g>{sprite(HERO, 340, g, 4, {"H": ORCHID, "P": PETAL, "V": VOID, "I": mix(ORCHID, IRIS, .55)})}</g>'
    return card("Bloom-n-Dash: a retro 2D platformer", "Bloom-n-Dash",
                ["A retro 2D platformer I built", "from scratch in Java."], phone and ["A retro 2D platformer", "I built from scratch", "in Java."], .85, 1.15, css, "", pic)


# ---------- skills ----------
# Every tool here shows up in the code or README of a public repo. Add one: name, then its key in icons.json.
SKILLS = [
    ("Languages", ["What I write", "my ideas in"],
     [("Java", "openjdk"), ("JavaScript", "javascript"), ("TypeScript", "typescript"), ("Python", "python"), ("PHP", "php"), ("Dart", "dart")]),
    ("Frontend", ["Web and mobile", "interfaces"],
     [("React", "react"), ("Next.js", "nextdotjs"), ("Tailwind CSS", "tailwindcss"), ("Flutter", "flutter"), ("HTML", "html5"), ("CSS", "css")]),
    ("Backend", ["APIs, databases,", "real-time servers"],
     [("Node.js", "nodedotjs"), ("Express", "express"), ("Socket.IO", "socketdotio"), ("FastAPI", "fastapi"), ("MySQL", ""), ("SQLite", "sqlite")]),
    ("Data & AI", ["Models, language", "and image text"],
     [("scikit-learn", "scikitlearn"), ("pandas", "pandas"), ("NumPy", "numpy"), ("spaCy", ""), ("Tesseract", ""), ("Jupyter", "jupyter")]),
    ("Tools", ["From design", "to deployment"],
     [("Figma", "figma"), ("GitHub", "github"), ("Vite", "vite"), ("NetBeans", "apachenetbeanside"), ("Vercel", "vercel"), ("Render", "render")]),
]


def skills(phone):
    rng = random.Random(6)
    icons = json.loads((Path(__file__).parent / "icons.json").read_text())
    T = 15
    css = f"@keyframes s{{0%,16%,100%{{opacity:0}}8%{{opacity:.9}}}}.s{{opacity:0;animation:s {T}s ease-in-out infinite}}"
    W = 400 if phone else 860

    def tile(x, y, w, name, icon, delay):
        s = rect(x, y, w, 40, mix(IRIS, INK, .3), 8)
        s += rect(x, y, w, 40, mix(ORCHID, IRIS, .6), 8, f' class="s" style="animation-delay:{delay:.2f}s"')
        if icon:
            s += f'<path fill="{PETAL}" transform="translate({n(x + 11)} {n(y + 10)}) scale(.833)" d="{icons[icon]}"/>'
        else:
            s += shard(rng, x + 21, y + 20, 6.5, PETAL, ORCHID, 1.4, 25)
        return s + text(FIGB, name, 15.5, x + 40, y + 25.5, PETAL)

    b = ""
    if phone:
        y, cw = 24, 170
        for g, (title, _, tools) in enumerate(SKILLS):
            b += text(SYNE, title, 21, 24, y + 18, PETAL)
            for i, (name, icon) in enumerate(tools):
                b += tile(24 + (i % 2) * (cw + 12), y + 34 + (i // 2) * 47, cw, name, icon, g * 1.6 + (i // 2) * .25 - T)
            y += 34 + 3 * 47 + 22
        H = y + 2
    else:
        H, pad, gap = 426, 24, 10
        cw = (W - 2 * pad - 4 * gap) / 5
        for g, (title, note, tools) in enumerate(SKILLS):
            x = pad + g * (cw + gap)
            b += rect(x, 24, cw, H - 48, depth(1.62), 12)
            b += text(SYNE, title, 15, x + 12, 53, PETAL)
            b += "".join(text(FIG, line, 14.5, x + 12, 77 + i * 18, ORCHID) for i, line in enumerate(note))
            for i, (name, icon) in enumerate(tools):
                b += tile(x + 8, 112 + i * 47, cw - 16, name, icon, g * 1.6 + i * .25 - T)
    return wrap(W, H, "Skills", css, sky(1.15, 1.45), f'<rect width="{W}" height="{H}" fill="url(#g)"/>' + b)


# ---------- dividers, closing panel, links ----------
def divider(seed, back):
    rng = random.Random(seed)
    W, H = 860, 48

    def lane(count, r0, r1, light, dark):
        s = "".join(shard(rng, W * (i + rng.uniform(.2, .8)) / count, rng.uniform(15, 33), rng.uniform(r0, r1), light, dark,
                          1.7, rng.uniform(60, 120)) for i in range(count))
        return f'<g id="{{0}}">{s}</g><use href="#{{0}}" x="{W}"/>'
    way = "from" if back else "to"
    css = (f"@keyframes a{{{way}{{transform:translate(-{W}px)}}}}.a{{animation:a 40s linear infinite}}.b{{animation:a 20s linear infinite}}")
    b = drift("a", lane(17, 2.5, 4.5, mix(ORCHID, IRIS, .35), mix(ORCHID, IRIS, .75)).format("s"))
    b += drift("b", lane(7, 6, 9.5, ORCHID, IRIS).format("t"))
    return wrap(W, H, "", css, "", b).replace(' role="img"', "").replace("<title></title>", "")


def hello(phone):
    rng = random.Random(21)
    W, H = (400, 270) if phone else (860, 270)
    css = "@keyframes u{0%{opacity:0;transform:translateY(0)}18%{opacity:1}75%{opacity:.8}100%{opacity:0;transform:translateY(-170px)}}.u>*{animation:u var(--t) var(--d) linear infinite}"
    css += "@keyframes b{to{transform:translate(-20px,8px)}}.b{animation:b 9s ease-in-out infinite alternate}"
    lights = ""
    for i in range(24 if phone else 44):
        t = rng.uniform(9, 18)
        x, y = rng.uniform(6, W - 6), rng.uniform(H * .62, H + 30)
        st = f'style="--t:{t:.1f}s;--d:-{rng.uniform(0, t):.1f}s"'
        if i % 5 == 0:
            lights += f'<g {st}>{shard(rng, x, y, rng.uniform(3, 6), PETAL, ORCHID)}</g>'
        else:
            lights += f'<circle {st} cx="{n(x)}" cy="{n(y)}" r="{n(rng.uniform(1, 2.8))}" fill="{rng.choice([PETAL, ORCHID, ORCHID])}"/>'
    b = f'<rect width="{W}" height="{H}" fill="url(#g)"/><g class="u">{lights}</g>'
    reef = ""
    z = .75 if phone else 1
    for cx, big in [(.03, 50), (.13, 26), (.86, 34), (.97, 58)]:
        for off, sc, lean in [(-.55, .62, -26), (.6, .74, 23), (.05, 1, -5)]:
            r = big * z * sc
            reef += shard(rng, W * cx + off * big * z, H + r * .55, r, mix(IRIS, INK, .5), mix(INK, VOID, .3), 1.75, lean)
    b += drift("b", reef)
    lines = ["Have an idea?", "Let’s make", "it real."] if phone else ["Have an idea?", "Let’s make it real."]
    size, lh = (31, 42) if phone else (54, 66)
    y0 = 84 if phone else 104
    for i, s in enumerate(lines):
        b += text(SYNE, s, size, W / 2, y0 + i * lh, PETAL, 0, .5)
    return wrap(W, H, "Have an idea? Let’s make it real.", css, sky(1.8, 2), b)


def pill(label):
    w = round(FIGB.layout(label, 18)[1]) + 52
    return wrap(w, 46, label, "", "", f'<rect width="{w}" height="46" rx="22" fill="{IRIS}"/>' + text(FIGB, label, 18, w / 2, 29, PETAL, 0, .5))


def stray():
    css = "@keyframes a{to{transform:translate(9px,-8px) rotate(24deg)}}.a{transform-origin:24px 28px;animation:a 9s ease-in-out infinite alternate}"
    return wrap(48, 48, "A stray shard", css, "", drift("a", shard(random.Random(2), 22, 28, 9, ORCHID, IRIS, 1.7, 28)))


ART = {
    "header": lambda: header(False), "header-phone": lambda: header(True),
    "project-kritter-code": lambda: kritter(False), "project-kritter-code-phone": lambda: kritter(True),
    "project-infolens": infolens, "project-infolens-phone": lambda: infolens(True),
    "project-nibbli": nibbli, "project-nibbli-phone": lambda: nibbli(True),
    "project-ventriq": ventriq, "project-ventriq-phone": lambda: ventriq(True),
    "project-bloom-n-dash": bloom, "project-bloom-n-dash-phone": lambda: bloom(True),
    "skills": lambda: skills(False), "skills-phone": lambda: skills(True),
    "divider-a": lambda: divider(5, False), "divider-b": lambda: divider(9, True),
    "say-hi": lambda: hello(False), "say-hi-phone": lambda: hello(True),
    "link-linkedin": lambda: pill("LinkedIn"), "link-email": lambda: pill("Email"), "link-instagram": lambda: pill("Instagram"),
    "stray-shard": stray,
}
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, draw in ART.items():
        f = OUT / f"{name}.svg"
        f.write_text(draw(), encoding="utf-8")
        print(f"{f.stat().st_size / 1024:6.1f} KB  {f.name}")
