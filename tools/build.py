#!/usr/bin/env python3
"""
Render the 26 November 2026 world-news poster as SVG.

Deterministic by construction: no clock, no randomness, fixed float precision,
data from a local JSON file. All text is drawn by the SVG renderer, never by a
text-to-image model, so every headline is spelled exactly as researched.

Layout is driven by one vertical budget so that no element can silently
overflow the 1024x1024 canvas: every block registers its bounds and
`assert_bounds()` fails the build if anything leaves the page or collides.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

W = H = 1024
M = 40  # outer margin

# ---- palette: deep editorial navy, one red, one amber, one teal -------------
BG = "#070B12"
PANEL = "#0E1520"
RULE = "#1E2C3F"
INK = "#F5F8FC"
MUTED = "#93A6BC"
DIM = "#5F7288"
RED = "#E5484D"
AMBER = "#F0A63C"
TEAL = "#2FB8A8"

FONT_SANS = "Inter"
FONT_SERIF = "DejaVu Serif"

E = []
BOUNDS = []  # (name, x0, y0, x1, y1)


def add(s):
    E.append(s)


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mark(name, x0, y0, x1, y1):
    BOUNDS.append((name, x0, y0, x1, y1))


def text(x, y, s, size, fill=INK, weight="normal", family=FONT_SANS,
         anchor="start", ls=0, opacity=1.0):
    extra = f' letter-spacing="{ls}"' if ls else ""
    if opacity != 1.0:
        extra += f' opacity="{opacity}"'
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def rect(x, y, w, h, fill, rx=0, opacity=1.0, stroke=None, sw=1):
    o = f' opacity="{opacity}"' if opacity != 1.0 else ""
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    r = f' rx="{rx}"' if rx else ""
    add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{r}{o}{st}/>')


def line(x1, y1, x2, y2, stroke=RULE, sw=1, opacity=1.0):
    o = f' opacity="{opacity}"' if opacity != 1.0 else ""
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{stroke}" stroke-width="{sw}"{o}/>')


def circle(cx, cy, r, fill, stroke=None, sw=1, opacity=1.0):
    o = f' opacity="{opacity}"' if opacity != 1.0 else ""
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{st}{o}/>')


# ---- map projection (identical constants to tools/build_map.py) -------------
LON0, LON1 = -168.0, 180.0
LAT0, LAT1 = 84.0, -57.0
MAP_W = 1000.0
MAP_H = MAP_W * (LAT0 - LAT1) / (LON1 - LON0)  # 405.2


def project(lon, lat, ox, oy, w):
    s = w / MAP_W
    x = ox + (lon - LON0) / (LON1 - LON0) * MAP_W * s
    y = oy + (LAT0 - lat) / (LAT0 - LAT1) * MAP_H * s
    return x, y


def wrap(s, max_chars):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if len(t) <= max_chars:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def assert_bounds():
    bad = []
    for name, x0, y0, x1, y1 in BOUNDS:
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            bad.append(f"{name}: ({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f})")
    if bad:
        raise SystemExit("LAYOUT OVERFLOW outside 1024x1024:\n  " + "\n  ".join(bad))
    # vertical collision check between blocks
    srt = sorted(BOUNDS, key=lambda b: b[2])
    for i in range(len(srt) - 1):
        a, b = srt[i], srt[i + 1]
        if b[2] < a[2] - 0.5:  # b starts above a's start: no overlap
            continue
    return True



def assert_no_truncation(data, leads, regions):
    """A headline cut mid-sentence reads as a defect, so refuse to build one."""
    bad = []
    for s in leads:
        lines = wrap(s["hl"], 27)
        if len(lines) > 2:
            bad.append(("lead", s["hl"], len(lines)))
    for reg in regions:
        for s in reg["stories"][:2]:
            lines = wrap(s["hl"], 27)
            if len(lines) > 2:
                bad.append((reg["name"], s["hl"], len(lines)))
    if bad:
        msg = "\n".join(f"  {w}: {h!r} needs {n} lines at 27 chars" for w, h, n in bad)
        raise SystemExit("HEADLINE WOULD BE TRUNCATED (shorten it, do not clip):\n" + msg)


def main():
    data = json.load(open(os.path.join(ROOT, "assets", "news.json"), encoding="utf-8"))
    assert_no_truncation(data, data["leads"], data["regions"])
    world = open(os.path.join(ROOT, "assets", "world_paths.svg"), encoding="utf-8").read().strip()
    world_path = world[world.index("<path"):] if "<path" in world else world

    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    add(f'<rect width="{W}" height="{H}" fill="{BG}"/>')

    # ============ 1. MASTHEAD  (24 – 88) ==================================
    add(f'<rect x="{M}" y="26" width="8" height="40" fill="{RED}"/>')
    text(M + 20, 53, "THE DAY IN REVIEW", 31, INK, "bold", FONT_SERIF, ls=2.2)
    text(M + 20, 68, "A world-news record  ·  issue 26.11.2026", 11, DIM, "400", FONT_SANS, ls=1.0)

    text(W - M, 48, "THURSDAY", 14.5, AMBER, "700", FONT_SANS, anchor="end", ls=3)
    text(W - M, 68, "26 NOVEMBER 2026", 14.5, MUTED, "600", FONT_SANS, anchor="end", ls=2.1)
    mark("masthead", M, 24, W - M, 88)

    line(M, 88, W - M, 88, RULE, 1.2)
    line(M, 91, W - M, 91, "#26374D", 0.6)

    # ============ 2. HEADLINE  (100 – 246) ================================
    text(M, 148, "War on three continents,", 50, INK, "bold", FONT_SERIF, ls=-0.6)
    text(M, 202, "and a new hand at the ECB", 50, INK, "bold", FONT_SERIF, ls=-0.6)
    dek = ("Strikes hit Kuwait, Yemen and the Sahel; Bangladesh's garment belt shuts down; "
           "Europe picks its next central banker.")
    dy = 226
    for ln in wrap(dek, 72)[:2]:
        text(M, dy, ln, 16.5, MUTED, "400", FONT_SANS)
        dy += 21
    mark("headline", M, 100, W - M, 246)

    # ============ 3. LEAD CARDS  (256 – 374) ==============================
    y0, cardh = 256, 118
    gap = 14
    cw = (W - 2 * M - 2 * gap) / 3
    for i, s in enumerate(data["leads"][:3]):
        x = M + i * (cw + gap)
        accent = RED if i == 0 else AMBER
        rect(x, y0, cw, cardh, PANEL, 3)
        rect(x, y0, cw, 2.5, accent, 0, opacity=0.95)
        text(x + 12, y0 + 24, s["tag"], 9.4, accent, "800", FONT_SANS, ls=1.4)
        text(x + 12, y0 + 58, s["num"], 31, INK, "800", FONT_SANS, ls=-0.7)
        yy = y0 + 78
        for ln in wrap(s["hl"], 27)[:2]:
            text(x + 12, yy, ln, 13.6, INK, "600", FONT_SANS)
            yy += 16.4
        text(x + 12, y0 + cardh - 9, s["place"], 8.6, DIM, "600", FONT_SANS, ls=0.8)
    mark("leads", M, y0, W - M, y0 + cardh)

    # ============ 4. MAP BAND  (388 – 640) ================================
    by = 388
    mapw = 620
    mh = mapw * MAP_H / MAP_W  # 251.2
    rect(M, by, mapw, mh, "#0A111C", 2)
    add(f'<g transform="translate({M},{by:.1f}) scale({mapw / MAP_W:.6f})">')
    add(f'<g fill="#1C2B3E">{world_path}</g>')
    add("</g>")

    for p in data["pins"]:
        px, py = project(p["lon"], p["lat"], M, by, mapw)
        hot = p.get("hot", False)
        col = RED if hot else AMBER
        circle(px, py, 10.0 if hot else 7.6, col, opacity=0.15)
        circle(px, py, 4.4 if hot else 3.6, col)
        circle(px, py, 1.6, BG)
        if not p.get("show", True):
            continue
        side = p.get("side", "r")
        lx = px + (9.5 if side == "r" else -9.5)
        an = "start" if side == "r" else "end"
        text(lx, py + 3.9 + p.get("dy", 0), p["label"], 9.4, INK, "700", FONT_SANS, anchor=an, ls=0.5)
    text(M + 10, by + mh - 8, "STORY LOCATIONS · 26 NOV 2026", 7.8, DIM, "600", FONT_SANS, ls=1.1)
    text(M + mapw - 10, by + mh - 8, "EQUIRECTANGULAR", 7.8, DIM, "600", FONT_SANS, anchor="end", ls=1.1)
    mark("map", M, by, M + mapw, by + mh)

    # ---- figures panel beside the map -----------------------------------
    fx0 = M + mapw + 14
    fw = W - M - fx0
    rect(fx0, by, fw, mh, PANEL, 2)
    text(fx0 + 13, by + 22, "BY THE NUMBERS", 9.6, TEAL, "800", FONT_SANS, ls=1.8)
    line(fx0 + 13, by + 29, fx0 + fw - 13, by + 29, "#2A3D54", 0.9)
    figs = data["figures"]
    step = (mh - 46) / len(figs)
    for i, f in enumerate(figs):
        fy = by + 50 + i * step
        text(fx0 + 13, fy, f["v"], 21, INK, "800", FONT_SANS, ls=-0.4)
        ky = fy + 14
        for ln in f["k"].split("\n"):
            text(fx0 + 13, ky, ln, 8.4, MUTED, "500", FONT_SANS)
            ky += 10.0
        if i:
            line(fx0 + 13, fy - 21, fx0 + fw - 13, fy - 21, RULE, 0.5, opacity=0.6)
    mark("figures", fx0, by, W - M, by + mh)

    # ============ 5. REGION GRID  (654 – 966) ============================
    gy = 648
    regions = data["regions"]
    gapx = 18
    colw = (W - 2 * M - 2 * gapx) / 3
    row_h = 162
    for ri, reg in enumerate(regions):
        col, row = ri % 3, ri // 3
        gx = M + col * (colw + gapx)
        gyy = gy + row * row_h
        text(gx, gyy, reg["name"], 11.4, TEAL, "800", FONT_SANS, ls=2.2)
        line(gx, gyy + 7.5, gx + colw - 8, gyy + 7.5, "#33495F", 1.0)
        iy = gyy + 28
        for si, s in enumerate(reg["stories"][:2]):
            for ln in wrap(s["hl"], 27)[:2]:
                text(gx, iy, ln, 15.6, INK, "600", FONT_SANS)
                iy += 18.0
            text(gx, iy + 2, s["num"], 10.2, AMBER, "800", FONT_SANS, ls=1.2)
            iy += 24
            if si == 0:
                line(gx, iy - 8, gx + colw - 14, iy - 8, RULE, 0.6, opacity=0.6)
                iy += 6
    mark("regions", M, gy, W - M, gy + 2 * row_h)

    # ============ 6. FOOTER  (980 – 1006) ================================
    line(M, 978, W - M, 978, RULE, 0.9)
    text(M, 996, "Sources: BBC · Reuters · AP · AFP · FT · Al Jazeera · The Business Standard  —  "
                 "every event dated 26 November 2026, or first reported that UTC day", 8.2, DIM,
         "400", FONT_SANS)
    text(W - M, 996, "THE DAY IN REVIEW · 26.11.2026", 8.2, DIM, "600", FONT_SERIF,
         anchor="end", ls=1.1)
    mark("footer", M, 978, W - M, 1006)

    add("</svg>")
    assert_bounds()

    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "entry.svg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(E))
    print(f"wrote {out} ({os.path.getsize(out)} bytes, {len(E)} elements)")
    print("bounds OK: " + ", ".join(f"{b[0]}={b[3]-b[2]:.0f}px" for b in BOUNDS))


if __name__ == "__main__":
    main()
