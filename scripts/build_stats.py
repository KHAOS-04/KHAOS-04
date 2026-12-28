"""Draws the stats panel from live GitHub numbers and updates its alt text in README.md.

Runs every day from .github/workflows/stats.yml. To run it yourself:
    pip install fonttools uharfbuzz
    GITHUB_TOKEN=... python scripts/build_stats.py
If GitHub can't be reached it stops before writing, so the last good panel stays up.
"""
import datetime as dt
import json
import os
import random
import re
import urllib.request

from kit import *

USER = "KHAOS-04"
# Seedling has a C++ library checked in, so GitHub mislabels it. The app itself is JavaScript.
LANGUAGE_FIX = {"Seedling": "JavaScript"}
RENAME = {"Jupyter Notebook": "Python"}

QUERY = """query($login:String!,$after:String){user(login:$login){
  repositories(first:100,after:$after,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){
    pageInfo{hasNextPage endCursor}
    nodes{name isEmpty stargazerCount pushedAt primaryLanguage{name}}}
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    repos, after = [], None
    while True:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            json.dumps({"query": QUERY, "variables": {"login": USER, "after": after}}).encode(),
            {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats-script"})
        with urllib.request.urlopen(req, timeout=30) as res:
            data = json.load(res)
        if data.get("errors"):
            raise SystemExit(f"GitHub returned an error: {data['errors']}")
        user = data["data"]["user"]
        repos += user["repositories"]["nodes"]
        page = user["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            return repos, user["contributionsCollection"]["contributionCalendar"]
        after = page["endCursor"]


def summarize(repos, calendar):
    """Apply the curation rules. Weak numbers are left out, never inflated."""
    projects = [r for r in repos if r["name"] != USER and not r["isEmpty"] and r["primaryLanguage"]]
    langs = {}
    for r in projects:
        name = LANGUAGE_FIX.get(r["name"], r["primaryLanguage"]["name"])
        name = RENAME.get(name, name)
        count, pushed = langs.get(name, (0, ""))
        langs[name] = (count + 1, max(pushed, r["pushedAt"]))
    order = sorted(langs, key=lambda k: langs[k], reverse=True)        # most projects, then most recently used
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in calendar["weeks"]]
    best = run = 0
    for _, c in sorted(d for w in weeks for d in w):
        run = run + 1 if c else 0
        best = max(best, run)
    totals = [(w[0][0], sum(c for _, c in w), w[-1][0]) for w in weeks]      # first day, count, last day
    while totals and not totals[0][1]:
        totals.pop(0)
    total, stars = calendar["totalContributions"], sum(r["stargazerCount"] for r in projects)
    stats = []
    if total >= 100:
        stats.append((total, ["contributions", "in the last year"]))
    stats.append((len(projects), ["public", "projects"]))
    if len(langs) >= 5:
        stats.append((len(langs), ["main", "languages"]))
    if best >= 7:
        stats.append((best, ["days in a row,", "my best streak"]))
    if stars >= 10:
        stats.append((stars, ["stars", "earned"]))
    bar = [(k, langs[k][0]) for k in order[:5]]
    if len(order) > 5:
        bar.append(("Other", sum(langs[k][0] for k in order[5:])))
    return stats[:4], totals, bar


def day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def panel(stats, weeks, bar, phone):
    rng = random.Random(7)
    W, H = (400, 664) if phone else (860, 512)
    pad = 24 if phone else 40
    b = f'<rect width="{W}" height="{H}" fill="url(#g)"/>'

    # headline numbers: one dominant, the rest beside it (desktop) or under it (phone)
    (lead, lead_label), rest = stats[0], stats[1:]
    size = 100 * min(1.12, (W - 2 * pad if phone else 352) / SYNE.layout(f"{lead:,}", 100)[1])       # always fits
    b += text(SYNE, f"{lead:,}", size, pad - 4, 110 if phone else 132, PETAL)
    b += text(FIG, " ".join(lead_label), 20, pad, 144 if phone else 170, PETAL)
    if rest:
        x0, room = (pad, W - 2 * pad) if phone else (452, W - pad - 452)
        step = room / max(3, len(rest)) if phone else room / len(rest)
        y = 212 if phone else 118
        for i, (v, label) in enumerate(rest):
            b += text(SYNE, f"{v:,}", 42 if phone else 56, x0 + i * step - 1, y, PETAL)
            for j, line in enumerate(label):
                b += text(FIG, line, 15.5 if phone else 17, x0 + i * step, y + 26 + j * 20, ORCHID)

    # weekly contributions as shards growing out of the void
    base, top = (494, 344) if phone else (392, 244)
    b += text(FIGB, f"Weekly contributions since {dt.date.fromisoformat(weeks[0][0]):%B %Y}", 17, pad, 308 if phone else 218, PETAL)
    peak = max(range(len(weeks)), key=lambda i: weeks[i][1])
    most = weeks[peak][1]
    band = (W - 2 * pad) / len(weeks)
    half = min(12, band * .46)
    glow, month, last_x = "", None, -99
    for i, (_, c, last) in enumerate(weeks):
        x = pad + band * (i + .5)
        if c:
            h, t = (base - top) * c / most, c / most
            light, dark = mix(ORCHID, PETAL, t), mix(IRIS, ORCHID, t * .75)
            tip, ridge = x + rng.uniform(-.3, .3) * half, x + rng.uniform(-.15, .25) * half
            sh = min(h * .3, half * 1.8)
            left = f"M{n(tip)} {n(base - h)}L{n(x - half)} {n(base - h + sh)}V{base}H{n(ridge)}Z"
            right = f"M{n(tip)} {n(base - h)}L{n(x + half)} {n(base - h + sh * 1.25)}V{base}H{n(ridge)}Z"
            b += f'<path fill="{light}" d="{left}"/><path fill="{dark}" d="{right}"/>'
            glow += f'<path style="animation-delay:{-9 + 5 * i / len(weeks):.2f}s" d="{left}{right}"/>'
        else:
            b += f'<circle cx="{n(x)}" cy="{base - 2}" r="1.6" fill="{IRIS}"/>'
        name = f"{dt.date.fromisoformat(last):%b}"
        if name != month:
            month = name
            if x - half - last_x > 38 and x - half + 26 < W - pad + 4:
                b += text(FIG, name, 15, x - half, base + 22, ORCHID)
                last_x = x - half
    b += f'<g class="w" fill="{PETAL}">{glow}</g>'
    label = f"Busiest week: {most}"
    lw = FIGB.layout(label, 15)[1]
    px = min(max(pad + band * (peak + .5) - lw / 2, pad), W - pad - lw)
    b += text(FIGB, label, 15, px, top - 10, PETAL)

    # main language per project
    y = 564 if phone else 446
    shades = [PETAL, mix(PETAL, ORCHID, .55), ORCHID, mix(ORCHID, IRIS, .42), mix(ORCHID, IRIS, .75), IRIS]
    room, count, x = W - 2 * pad - 3 * (len(bar) - 1), sum(c for _, c in bar), pad
    for (name, c), shade in zip(bar, shades):
        w = room * c / count
        b += rect(x, y, w, 12, shade, 3)
        x += w + 3
    if phone:
        b += text(FIGB, "Projects by main language", 17, pad, y - 14, PETAL)
        for i, ((name, c), shade) in enumerate(zip(bar, shades)):
            x, yy = pad + (i % 3) * 122, y + 40 + (i // 3) * 28
            b += rect(x, yy - 11, 11, 11, shade, 3) + text(FIG, f"{name} {c}", 15.5, x + 18, yy, PETAL)
    else:
        lead = "Projects by main language"
        b += text(FIGB, lead, 15.5, pad, y + 36, PETAL)
        x = pad + FIGB.layout(lead, 15.5)[1] + 34
        gap = (W - pad - x - sum(FIG.layout(f"{k} {c}", 15.5)[1] + 18 for k, c in bar)) / max(1, len(bar) - 1)
        for (name, c), shade in zip(bar, shades):
            s = f"{name} {c}"
            b += rect(x, y + 25, 11, 11, shade, 3) + text(FIG, s, 15.5, x + 18, y + 36, PETAL)
            x += FIG.layout(s, 15.5)[1] + 18 + gap
    css = "@keyframes w{0%,14%,100%{opacity:0}7%{opacity:.5}}.w path{opacity:0;animation:w 12s ease-in-out infinite}"
    return wrap(W, H, "GitHub numbers", css, sky(1.45, 1.8), b)


def update_alt(stats, weeks, bar):
    peak = max(weeks, key=lambda w: w[1])
    alt = ("My GitHub in numbers: " + ", ".join(f"{v:,} {' '.join(label)}" for v, label in stats)
           + f". Busiest week: {peak[1]} contributions, starting {day(peak[0])}. Projects by main language: "
           + ", ".join(f"{k} {c}" for k, c in bar) + ".")
    f = OUT.parent / "README.md"
    s = f.read_text(encoding="utf-8")
    f.write_text(re.sub(r'(<!-- stats:start -->.*?alt=")[^"]*(".*?<!-- stats:end -->)', lambda m: m[1] + alt + m[2], s, flags=re.S), encoding="utf-8")


if __name__ == "__main__":
    result = summarize(*fetch())
    art = {"stats": panel(*result, False), "stats-phone": panel(*result, True)}
    for name, svg in art.items():
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    update_alt(*result)
    print("Updated:", ", ".join(f"{v} {' '.join(label)}" for v, label in result[0]))
