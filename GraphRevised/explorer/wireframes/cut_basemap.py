"""Cut the Map tab's basemap: land from Natural Earth (public domain), clipped and simplified (doc 51, M1).

    python GraphRevised/explorer/wireframes/cut_basemap.py [--land ne_10m_land.geojson] [--tolerance 0.005]

Natural Earth's land polygons at 1:10m are downloaded from the project's own repository unless a local copy
is given. Natural Earth is in the public domain ("No permission is needed to use Natural Earth"), so the cut
may be published with the page; it is credited anyway. The cut is a data payload, git-ignored, written to
explorer/basemaps/mediterranean.json; build.py carries it in the page when it exists.

How it is cut, with no GIS library:
- every vertex is clamped to the box. A clamped ring fills exactly the same points inside the box as the
  original (the straight path from a vertex to its clamped place never crosses the box's interior), so the
  land is right wherever the reader can see it;
- each ring is simplified (Douglas-Peucker, in degrees) and rings smaller than the tolerance are dropped;
- coordinates are rounded to 0.001 degree (about 100 m).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # GraphRevised/
OUT = ROOT / "explorer" / "basemaps" / "mediterranean.json"
SOURCE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson"
BOX = (-10.0, 22.0, 50.0, 50.0)  # lon0, lat0, lon1, lat1: the Mediterranean, the Black Sea and the Near East


def clamp_ring(ring: list[list[float]], box=BOX) -> list[tuple[float, float]]:
    lon0, lat0, lon1, lat1 = box
    out: list[tuple[float, float]] = []
    for lon, lat in ring:
        p = (min(max(lon, lon0), lon1), min(max(lat, lat0), lat1))
        if not out or out[-1] != p:
            out.append(p)
    return out


def simplify(points: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    """Douglas-Peucker, iterative, keeping the first and last points."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        best, at = 0.0, -1
        for i in range(a + 1, b):
            x, y = points[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm if norm else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            if d > best:
                best, at = d, i
        if best > tol and at > 0:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(points, keep) if k]


def extent(points) -> float:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def cut(land: dict, tol: float, box=BOX) -> list[list[tuple[float, float]]]:
    lon0, lat0, lon1, lat1 = box
    rings = []
    for feature in land["features"]:
        geom = feature["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            for ring in poly:
                xs, ys = [p[0] for p in ring], [p[1] for p in ring]
                if max(xs) < lon0 or min(xs) > lon1 or max(ys) < lat0 or min(ys) > lat1:
                    continue  # wholly outside the box
                pts = clamp_ring(ring, box)
                if len(pts) < 4 or extent(pts) < tol:
                    continue
                pts = simplify(pts, tol)
                if len(pts) >= 4:
                    rings.append([(round(x, 3), round(y, 3)) for x, y in pts])
    return rings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--land", type=Path, help="a local ne_10m_land.geojson; downloaded when not given")
    parser.add_argument("--tolerance", type=float, default=0.005, help="simplification, in degrees (0.005 is about 500 m)")
    args = parser.parse_args(argv)
    if args.land:
        land = json.loads(args.land.read_text(encoding="utf-8"))
    else:
        with urllib.request.urlopen(SOURCE_URL, timeout=120) as r:  # noqa: S310 (a fixed https URL)
            land = json.loads(r.read().decode("utf-8"))
    rings = cut(land, args.tolerance)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "source": "Natural Earth, 1:10m land", "sourceUrl": SOURCE_URL, "rights": "public domain",
        "credit": "Coastlines: Natural Earth (public domain)", "box": list(BOX), "toleranceDeg": args.tolerance,
        "rings": rings}, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT}: {len(rings)} rings, {sum(map(len, rings))} points, {OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
