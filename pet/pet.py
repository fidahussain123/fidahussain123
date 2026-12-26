#!/usr/bin/env python3
"""Draws the tiny pixel cat on my GitHub profile.

Reads my public contribution graph from the GitHub API and writes two SVG cards,
pet/pet-dark.svg and pet/pet-light.svg. The cat is awake when I have committed this
week and naps when I have not. Standard library only, nothing to install.

    GITHUB_TOKEN=... python3 pet/pet.py            # real numbers
    python3 pet/pet.py --stats 42,5,8,1635         # preview: week,streak,love,age
"""

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

import utils.transport
import utils.session
LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER") or "fidahussain123"
NAME = "fida"
OUT = Path(__file__).resolve().parent

W, H = 830, 314
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "card": "#12112b", "border": "#2b2a55", "label": "#a5b4fc", "value": "#e8eaff",
        "dim": "#8b8fc7", "love_off": "#2b2a55", "scene": "#4338ca", "dot": "#5046e0",
        "cloud": "#6366f1", "ground": "#312e81", "ground_top": "#3b37a0", "star": "#c7d2fe",
    },
    "light": {
        "card": "#f6f6ff", "border": "#d4d6f5", "label": "#4f46e5", "value": "#1e1b4b",
        "dim": "#6b6fa8", "love_off": "#d9dbf7", "scene": "#5b52e8", "dot": "#6a62f0",
        "cloud": "#8b8df8", "ground": "#3f3ab0", "ground_top": "#4a45c4", "star": "#e0e7ff",
    },
}

# Sprite colours: K outline, R bowl, F food. The lowercase letters are the cat's
# fur, darkest (a) to lightest (t), picked from a photo of the real cat.
INK = "#1e1b4b"
SPRITE = {
    "K": INK, "R": "#f472b6", "F": "#fbbf24",
    "a": "#090705", "b": "#332b1f", "c": "#564b3c", "d": "#7a6145", "e": "#69645a",
    "f": "#a2744e", "g": "#82796b", "h": "#9d886d", "i": "#948e85", "j": "#a99780",
    "k": "#a5a098", "l": "#bfa686", "m": "#b8ac9c", "n": "#bdb7ad", "o": "#d5bea1",
    "p": "#cbc5b9", "q": "#e5d3bb", "r": "#d8d5ce", "s": "#efe5d5", "t": "#fbf9f0",
}

# The cat, traced from a photo and shrunk to a 56 by 58 grid.
CAT = [
    "...............................................KK.......",
    ".............................................KKghKK.....",
    "........KK..................................KgghgeeK....",
    ".......KmmK................................KhdghgeeK....",
    "......KmnmmK..............................KgdgjheceK....",
    "......KnkmhmK............................KhdhhjigceK....",
    "......KnnmjhmK..........................KhdhhjkkgceK....",
    "......KmkmmhlK.........................KhghhjkkieccK....",
    "......KnpnmmjoK.......................KggghhknmkiecK....",
    "......KmnnmnkjmK......................KhdgjmkkkigeeK....",
    "......KnnmmjjjllK....................KmdejjknmiiigeK....",
    "......KkmnmnjhhjK...................KhgejjkkkiiggeeK....",
    "......KimnmhjgeeeKKKKKKKKKKKKKKKKKKKbeceeiiiikiiieK.....",
    "......KippmjjhcceceeeeeceegeeccceeccceceggikkkkkkiK.....",
    "......KgnpmmhigegeeggggergggegkkeeececggggiiikkmihK.....",
    "......KgmnmjigeegkiennreenegggkcipkiggeeggigkkmiggK.....",
    ".......KjmnngekrricerrnecgecceeeprpgcipmggimkmijhK......",
    ".......KgpmiggrssibgppnigmkekkcinppibcpspggkmkkjdK......",
    ".......KiggiprrsrmcgnmpnmmkggikkinngbgrsrmgcgkigK.......",
    ".......KghnjgeinqolmomkkkniikkkgiknkgnrppkkkigigeK......",
    ".......KhojbaaaabjoqqojmpmnknknignrrppgbaabemieecK......",
    "......KgijcattaaaagosqmmpnkkkkkkkrssiattaaaaemgbK.......",
    "......KgegcbtabbeaagstonmkkikknkptsgaatbaaaackkcbK......",
    ".....KemstdgcaaaaaaaospmnjggiinkstnbbbbcaabcemigbK......",
    "....KchqstidgaaaatdajtopojiegipmttcgeaaaaabtetrpcaK.....",
    "...KccghostgecbabecagsmomojjjkpnpsbbjbaaaagcptrkebK.....",
    "...KcddhhjnssmmmmjgbcjlllooooomnkkbbchccbceptrkgecK.....",
    "...KcddghljimstttsjcehjlooooqomiiccelqqqsttpkiieecbK....",
    "...KdhhhhhhjijmpsmegkghloooooollggccgqssnjiiiicegbbK....",
    "..KcjllddhgggjekmgejgdfllllooollgekcejmjiiniieegkebK....",
    "..KeojfhfcdhjhhjhhjjlhfdfhjjjhfhgjnkgikkiigeigekkgbK....",
    "..KgllcbcccglmjjmooojdcdffffffdccmpnpmikiieeegkiiniK....",
    ".KghdcccccdjhhjjloqqlbccdfffffddbeqppnpmkkkceeccgkicK...",
    ".KgijljhfddljgggjlqqsocaadfffaabiqsqpnkigmiecggeeecbK...",
    ".KcjjoqolfffddjjllqqsttkbddddbesttsqhicggkgegnnniecK....",
    "..KjlhllllfflqqoooqsttttebbbbctttttsppppiegiknnnieeK....",
    "..KholhhhljllllloossttttrbaabntttttsnnhkknkmkikggkeK....",
    "..KgpqqoojlllloloqqssttsrgbbirrsttsssrprnkimkigikkcK....",
    "..KgpqsqqolllooqoqqsrsrsrieenprrrsrrnnkikpnkikprnicKK...",
    "...KjoqsssqoolllllprrrrpniceinpsrrprrpppprpnprrrneabbK..",
    "...KigmqqssqolfffjjmmnigggeeegiknnnijikmprsssrrpneeecK..",
    "..KknmmllooqolhfhfhhjjiknpnmmkiggigggimrssrrrrpngceigK..",
    "..KppkjlhhhjljhhhfhhlmnpppppnppnmiigkprrrrrrpnnniecegK..",
    ".KkpnmjloolljhffffffhjjmmnkmnnniikknnpnnnnmknkkiggecbK..",
    ".KmrpmkmopqoolljhhhhhfggggggjgiiiknnnpppnpnnnnmieeggiK..",
    ".KnpppmmnnoqooooollljhhhggeciegnpnprrrrpppppnnmgcceeeK..",
    ".KnppnjhjmoqqqqqpoooommjjkiepknrrrrrrrppppppnkigcceecK..",
    ".KkprpjedhpqqqqpqqqqsqqnrrrnmpprssrrrprpppnpmigeceecbK..",
    ".KikmnmjgmjmqqqsssqssqssmttsgrrrsrprrrpprppnigcceggcbK..",
    ".KggmppnmjhmmqqqqqqssssmittsiprsrspprrrpnpnieccegggcbK..",
    ".KkikppqqojhmmmqqpqqsqpgnqssjoqsqqqooqqppihhdeeggggcbK..",
    ".KmigknpsqmhhjhmmopqqqhgqqqqllqqqqoqojmmjeedcehiigecbK..",
    ".KnhegjpppqolhdggjjnmhdjoqqohjoooolmjhggedccdgjjigebbK..",
    ".KnmgdcglmmolhfdddghhhhlloomhhhlhjhgddcccdggjmmkiecbbK..",
    "..KjdccccchjjhhddgdgjhljhmmmhhjhhddccdccdhmmmmmggcccK...",
    "...KgdcbbbcddfdfjhhhghjjjljlghlhhggdddhhhhjmkkggcccK....",
    "....KdcbbbbbcccddggdghhhjghhdgjhjhjhjhjjmjmmkigcbbK.....",
    ".....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK......",
]

# Drawn over the open eyes: fur, then one closed-eye line. Each entry is the
# column and row of the patch's top-left pixel, then the patch.
EYES_SHUT = [
    ((9, 19), [
        "............",
        "..kmkmnm....",
        ".kmkmnmkm...",
        "bmkmnmk.knb.",
        "mbbnmkmkbbm.",
        "k..bbbbbk.k.",
        ".n..mknk.km.",
        "............",
    ]),
    ((34, 19), [
        "............",
        ".....knkm...",
        "...mknkmkm..",
        ".bmknkmkmnmb",
        ".mbbkmkmnbb.",
        "m..kbbbbbk.k",
        "kn.mkmnm.m.n",
        "............",
    ]),
]

TAIL_SPOT = (44, 32)  # column, row of the tail grid's top-left pixel
TAIL_UP = [
    "................KK.........",
    "...............KbbK........",
    "..............KbbbbK.......",
    ".............KbbbbbK.......",
    "............KibbbbK........",
    "...........KikkbbK.........",
    "...........KikkibK.........",
    "...........KiccceK.........",
    "...........KeccccK.........",
    "............KccciiK........",
    "............KikkkiK........",
    "............KiikkiK........",
    ".............KccccK........",
    "............KeccceK........",
    "............KiccceK........",
    "............KikkkiK........",
    "............KikkiiK........",
    "............KccciiK........",
    "..........KKiccccK.........",
    ".KKKKKKKKKeikkcceK.........",
    "KiiiieeiiecckkkcK..........",
    "iikkkcckkkcckiiK...........",
    "ikkkkcckkkccciK............",
    "iikkkcckkkceeK.............",
    "KiiiieeiiieKK..............",
    ".KKKKKKKKKK................",
]
TAIL_SIDE = [
    "...........................",
    "...........................",
    "...........................",
    ".......................KK..",
    ".....................KKbbK.",
    "...................KKbbbbbK",
    "..................KiibbbbbK",
    ".................KikkbbbbK.",
    ".................KikkibKK..",
    "................KeccciK....",
    "................KeccceK....",
    "................KiccceK....",
    "................KikkiiK....",
    "................KikkiK.....",
    "...............KeccciK.....",
    "...............KcccceK.....",
    "..............KiikccK......",
    "..............KikkiiK......",
    "...........KKKeckkiK.......",
    ".KKKKKKKKKKiiicccciK.......",
    "KiiiieeiiicckkkcccK........",
    "iikkkcckkkcckkkccK.........",
    "ikkkkcckkkccciieK..........",
    "iikkkcckkkcceiKK...........",
    "KiiiieeiiieKKK.............",
    ".KKKKKKKKKK................",
]

BOWL_FULL = [
    "...FFFFFF...",
    "..FFFFFFFF..",
    "KKKKKKKKKKKK",
    "KRRRRRRRRRRK",
    ".KRRRRRRRRK.",
    "..KKKKKKKK..",
]
BOWL_EMPTY = ["............"] * 2 + BOWL_FULL[2:]

CLOUD = [
    "...XXXX....",
    ".XXXXXXXX..",
    "XXXXXXXXXXX",
]

ZED = [
    "XXXX",
    "..X.",
    ".X..",
    "XXXX",
]


def sprite(rows, x, y, s, palette=None, fill=None):
    """Turn a text grid into one <path> per colour, merging runs of the same colour."""
    width = len(rows[0])
    assert all(len(r) == width for r in rows), [len(r) for r in rows]
    runs = {}
    for j, row in enumerate(rows):
        i = 0
        while i < width:
            ch = row[i]
            if ch == ".":
                i += 1
                continue
            run = 1
            while i + run < width and row[i + run] == ch:
                run += 1
            colour = fill or (palette or SPRITE)[ch]
            runs.setdefault(colour, []).append(f"M{x + i * s} {y + j * s}h{run * s}v{s}h-{run * s}z")
            i += run
    return "".join(f'<path fill="{colour}" d="{"".join(d)}"/>' for colour, d in runs.items())


def blink(opacity_values, key_times, dur):
    return (
        f'<animate attributeName="opacity" values="{opacity_values}" keyTimes="{key_times}" '
        f'dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'
    )


def typed(lines, x, y, advance, size, cycle=12.0):
    """Lines of text that type themselves one after another, on a loop.

    Each line is clipped by a rect that grows one character at a time. Viewers that
    do not animate show the first line in full.
    """
    out = []
    slot = cycle / len(lines)
    for n, line in enumerate(lines):
        start = n * slot + 0.5
        full = round(len(line) * advance, 1)
        times, widths = [0.0], [0]
        for c in range(1, len(line) + 1):
            times.append(start + c * 0.08)
            widths.append(round(c * advance, 1))
        times.append((n + 1) * slot - 0.4)
        widths.append(0)
        key_times = ";".join(f"{t / cycle:.4f}" for t in times)
        values = ";".join(str(w) for w in widths)
        base = full if n == 0 else 0
        shown = (
            f'<animate attributeName="opacity" values="0;1;0" '
            f'keyTimes="0;{n * slot / cycle:.4f};{(n + 1) * slot / cycle:.4f}" dur="{cycle}s" '
            f'calcMode="discrete" repeatCount="indefinite"/>'
        ) if n else ""
        out.append(
            f'<clipPath id="type{n}"><rect x="{x}" y="{y - size}" width="{base}" height="{size + 8}">'
            f'<animate attributeName="width" values="{values}" keyTimes="{key_times}" dur="{cycle}s" '
            f'calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>'
            f'<text x="{x}" y="{y}" clip-path="url(#type{n})" textLength="{full}" lengthAdjust="spacing" '
            f'font-family="{MONO}" font-size="{size}" font-weight="600" fill="{INK}"'
            f'{"" if n == 0 else ' opacity="0"'}>{escape(line)}{shown}</text>'
        )
    return "".join(out)


def bubble(x, y, w, h, u=4):
    """A speech bubble with stepped pixel corners and a tail towards the cat."""
    def stepped(px, py, pw, ph, colour):
        return (
            f'<rect x="{px + 2 * u}" y="{py}" width="{pw - 4 * u}" height="{ph}" fill="{colour}"/>'
            f'<rect x="{px + u}" y="{py + u}" width="{pw - 2 * u}" height="{ph - 2 * u}" fill="{colour}"/>'
            f'<rect x="{px}" y="{py + 2 * u}" width="{pw}" height="{ph - 4 * u}" fill="{colour}"/>'
        )

    tail_ink = "".join(
        f'<rect x="{x + 8 - k * u}" y="{y + h - u + k * u}" width="{4 * u - k * u}" height="{u}" fill="{INK}"/>'
        for k in range(4)
    )
    tail_fill = "".join(
        f'<rect x="{x + 8 + u - k * u}" y="{y + h - 2 * u + k * u}" width="{max(2 * u - k * u, u)}" height="{u}" fill="#ffffff"/>'
        for k in range(3)
    )
    return (
        stepped(x - u, y - u, w + 2 * u, h + 2 * u, INK)
        + tail_ink
        + stepped(x, y, w, h, "#ffffff")
        + tail_fill
    )


def mood_for(week):
    if week == 0:
        return "napping"
    if week < 10:
        return "peckish"
    if week < 40:
        return "happy"
    return "zoomies"


def card(theme, stats):
    t = THEMES[theme]
    week, streak, love, age = stats["week"], stats["streak"], stats["love"], stats["age"]
    asleep = week == 0
    mood = mood_for(week)

    sx, sy, sw, sh = 28, 54, 420, 232          # the scene
    ground_h = 30
    ground_y = sy + sh - ground_h
    s = 3                                      # cat pixel size
    cat_x, cat_y = sx + 14, ground_y - len(CAT) * s + s
    cat_w = len(CAT[0]) * s

    parts = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t d">'
        f'<title id="t">tiny cat</title>'
        f'<desc id="d">A pixel cat that lives on {NAME}\'s commits. Mood {mood}, fed {week} '
        f'contributions this week, streak {streak} days.</desc>'
    )
    parts.append(
        f'<defs><pattern id="dots" width="6" height="6" patternUnits="userSpaceOnUse">'
        f'<rect width="6" height="6" fill="{t["scene"]}"/><rect width="2" height="2" fill="{t["dot"]}"/>'
        f'</pattern><clipPath id="scene"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="6"/></clipPath></defs>'
    )
    parts.append(
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{t["card"]}" stroke="{t["border"]}"/>'
    )
    parts.append(
        f'<text x="{sx}" y="36" font-family="{MONO}" font-size="11" font-weight="700" '
        f'letter-spacing="2.5" fill="{t["label"]}">TINY CAT</text>'
    )

    # --- scene ---------------------------------------------------------------
    parts.append(f'<g clip-path="url(#scene)" shape-rendering="crispEdges">')
    parts.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#dots)"/>')
    parts.append(sprite(CLOUD, sx + 18, sy + 16, 6, fill=t["cloud"]))
    parts.append(sprite(CLOUD, sx + 330, sy + 124, 6, fill=t["cloud"]))
    for n, (dx, dy) in enumerate([(120, 22), (206, 60), (300, 18), (392, 40), (238, 150), (16, 96)]):
        parts.append(
            f'<rect x="{sx + dx}" y="{sy + dy}" width="3" height="3" fill="{t["star"]}">'
            + blink("1;0.25;1", "0;0.5;0.75", 2.4 + n * 0.7)
            + "</rect>"
        )
    parts.append(f'<rect x="{sx}" y="{ground_y}" width="{sw}" height="{ground_h}" fill="{t["ground"]}"/>')
    parts.append(f'<rect x="{sx}" y="{ground_y}" width="{sw}" height="3" fill="{t["ground_top"]}"/>')

    # food bowl: full when I have fed it this week
    bowl = BOWL_EMPTY if asleep else BOWL_FULL
    parts.append(sprite(bowl, sx + 270, ground_y - 5 * 6 + 6, 6))

    # the cat: breathes by one pixel, wags its tail, blinks
    parts.append("<g>")
    if not asleep:
        parts.append(
            f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" '
            f'keyTimes="0;0.5;1" dur="1.6s" calcMode="discrete" repeatCount="indefinite"/>'
        )
    tail_x, tail_y = cat_x + TAIL_SPOT[0] * s, cat_y + TAIL_SPOT[1] * s
    if asleep:
        parts.append(sprite(TAIL_SIDE, tail_x, tail_y, s))
    else:
        parts.append("<g>" + sprite(TAIL_UP, tail_x, tail_y, s) + blink("1;0;1", "0;0.5;1", 1.2) + "</g>")
        parts.append(
            '<g opacity="0">' + sprite(TAIL_SIDE, tail_x, tail_y, s) + blink("0;1;0", "0;0.5;1", 1.2) + "</g>"
        )
    parts.append(sprite(CAT, cat_x, cat_y, s))
    shut = "".join(sprite(patch, cat_x + c * s, cat_y + r * s, s) for (c, r), patch in EYES_SHUT)
    if asleep:
        parts.append(shut)
    else:
        parts.append('<g opacity="0">' + shut + blink("0;1;0", "0;0.94;0.98", 4.2) + "</g>")
    parts.append("</g>")

    if asleep:
        for n, (dx, dy, zs) in enumerate([(cat_w - 8, -6, 3), (cat_w + 10, -30, 4)]):
            parts.append(
                '<g opacity="0">' + sprite(ZED, cat_x + dx, cat_y + dy, zs, fill="#ffffff")
                + blink("0;1;0", f"0;{0.25 + n * 0.25};0.9", 3) + "</g>"
            )

    # speech bubble
    bx, by, bw, bh = sx + 216, sy + 30, 190, 56
    lines = ["zzz...", "feed me commits"] if asleep else [f"hi, i'm {NAME}", "i build automations"]
    parts.append(bubble(bx, by, bw, bh))
    parts.append("</g>")
    parts.append(typed(lines, bx + 14, by + bh // 2 + 5, 8.6, 14))

    # --- stats ---------------------------------------------------------------
    lx, vx, y0, step = 484, 612, 96, 30
    rows = [
        ("MOOD", mood),
        ("FED THIS WEEK", f"{week} contribution{'' if week == 1 else 's'}"),
        ("STREAK", f"{streak} day{'' if streak == 1 else 's'}"),
        ("AGE", f"{age:,} days"),
        ("LOVE", None),
    ]
    for n, (label, value) in enumerate(rows):
        y = y0 + n * step
        parts.append(
            f'<text x="{lx}" y="{y}" font-family="{MONO}" font-size="10.5" font-weight="700" '
            f'letter-spacing="1.4" fill="{t["label"]}">{label}</text>'
        )
        if value is not None:
            parts.append(
                f'<text x="{vx}" y="{y}" font-family="{MONO}" font-size="13" fill="{t["value"]}">{escape(value)}</text>'
            )
        else:
            for k in range(10):
                colour = t["label"] if k < love else t["love_off"]
                parts.append(
                    f'<rect x="{vx + k * 13}" y="{y - 9}" width="10" height="10" fill="{colour}" '
                    f'shape-rendering="crispEdges"/>'
                )
    for n, line in enumerate(["it hoards my commits", "no commits, it naps"]):
        parts.append(
            f'<text x="{lx}" y="{262 + n * 18}" font-family="{MONO}" font-size="11.5" fill="{t["dim"]}">{line}</text>'
        )

    parts.append("</svg>")
    return "".join(parts) + "\n"


def fetch_stats():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set (or pass --stats week,streak,love,age)")
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        contributionsCollection {
          contributionCalendar { weeks { contributionDays { date contributionCount } } }
        }
      }
    }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-pet"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors") or not body.get("data", {}).get("user"):
        sys.exit(f"GitHub API did not return the contribution graph: {body.get('errors')}")
    user = body["data"]["user"]
    days = [
        (d["date"], d["contributionCount"])
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for d in week["contributionDays"]
    ]
    days.sort()
    counts = [c for _, c in days]

    # A day that has not seen a commit yet does not break the streak.
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    streak = 0
    for c in reversed(tail):
        if c == 0:
            break
        streak += 1

    born = dt.date.fromisoformat(user["createdAt"][:10])
    today = dt.date.fromisoformat(days[-1][0]) if days else dt.date.today()
    return {
        "week": sum(counts[-7:]),
        "streak": streak,
        "love": sum(1 for c in counts[-10:] if c > 0),
        "age": (today - born).days,
    }


def main():
    if "--stats" in sys.argv:
        week, streak, love, age = (int(v) for v in sys.argv[sys.argv.index("--stats") + 1].split(","))
        stats = {"week": week, "streak": streak, "love": love, "age": age}
    else:
        stats = fetch_stats()
    for theme in THEMES:
        path = OUT / f"pet-{theme}.svg"
        svg = card(theme, stats)
        if not path.exists() or path.read_text() != svg:
            path.write_text(svg)
    print(f"{LOGIN}: {stats}")


if __name__ == "__main__":
    main()
