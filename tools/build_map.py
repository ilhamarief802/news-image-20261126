#!/usr/bin/env python3
"""Render a clean world map from Natural Earth 110m land (public domain).

Output: equirectangular SVG paths as a flat list of polygons, cropped so that
Antarctica is removed and the empty ocean at high latitudes is trimmed.
Deterministic: no timestamps, fixed decimal precision, sorted output.
"""
import json
import sys

SRC = "/tmp/mf/ne110.geojson"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mf/world_paths.txt"

# Crop window: lon -168..180, lat 84..-57  (drops Antarctica + empty poles)
LON0, LON1 = -168.0, 180.0
LAT0, LAT1 = 84.0, -57.0

W = 1000.0  # output width in SVG units


def project(lon, lat):
    x = (lon - LON0) / (LON1 - LON0) * W
    # equirectangular: y is linear in latitude
    y = (LAT0 - lat) / (LAT0 - LAT1) * (W * (LAT0 - LAT1) / (LON1 - LON0))
    return x, y


H = W * (LAT0 - LAT1) / (LON1 - LON0)


def clip_ring(ring):
    """Keep only points inside the window; split into runs on exit."""
    runs, cur = [], []
    for lon, lat in ring:
        if LON0 <= lon <= LON1 and LAT1 <= lat <= LAT0:
            cur.append((lon, lat))
        else:
            if len(cur) > 2:
                runs.append(cur)
            cur = []
    if len(cur) > 2:
        runs.append(cur)
    return runs


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    polys = []
    for f in d["features"]:
        g = f["geometry"]
        if not g:
            continue
        if g["type"] == "Polygon":
            coord_sets = [g["coordinates"]]
        elif g["type"] == "MultiPolygon":
            coord_sets = g["coordinates"]
        else:
            continue
        for poly in coord_sets:
            for ring in poly:
                for run in clip_ring([(p[0], p[1]) for p in ring]):
                    pts = [project(lon, lat) for lon, lat in run]
                    # drop degenerate rings
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    if max(xs) - min(xs) < 0.6 and max(ys) - min(ys) < 0.6:
                        continue
                    polys.append(pts)

    parts = []
    for pts in polys:
        dd = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"
        parts.append(dd)

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(f"<!-- window lon {LON0}..{LON1} lat {LAT0}..{LAT1} size {W:.0f}x{H:.1f} -->\n")
        fh.write(f'<path fill-rule="evenodd" d="{" ".join(parts)}"/>\n')
    print(f"polygons={len(polys)} chars={sum(len(p) for p in parts)} H={H:.1f}")


if __name__ == "__main__":
    main()
