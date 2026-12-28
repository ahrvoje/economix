"""Builds js/shapes.js: map outlines as compact SVG paths. Run it only if the maps change.

  py tools/shapes.py <folder with the downloaded files>
Files: ne50.geojson   Natural Earth 1:50m countries (public domain), ne_50m_admin_0_countries.geojson
       nuts2.geojson, nuts3.geojson   Eurostat GISCO, NUTS_RG_20M_2024_4326_LEVL_2 and NUTS_RG_03M_2024_4326_LEVL_3 (copyright EuroGeographics for the administrative boundaries)
"""
import json
import math
import sys
from pathlib import Path

SRC, OUT = Path(sys.argv[1]), Path(__file__).parent.parent / "js" / "shapes.js"


def equal_earth(lon, lat):
    a = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    b = a ** 2
    d = 1.340264 - 0.081106 * 3 * b + b ** 3 * (0.000893 * 7 + 0.003796 * 9 * b)
    return 2 * math.sqrt(3) * math.radians(lon) * math.cos(a) / (3 * d), -a * (1.340264 - 0.081106 * b + b ** 3 * (0.000893 + 0.003796 * b))


def laea(lon, lat, lon0=12, lat0=50):
    l, p, p0 = math.radians(lon - lon0), math.radians(lat), math.radians(lat0)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    return k * math.cos(p) * math.sin(l), -k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))


def simplify(pts, tol):
    """Douglas-Peucker without recursion."""
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (x1, y1), (x2, y2) = pts[i], pts[j]
        n = math.hypot(x2 - x1, y2 - y1)
        far, at = 0, None
        for k in range(i + 1, j):
            x, y = pts[k]
            d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / n if n else math.hypot(x - x1, y - y1)
            if d > far:
                far, at = d, k
        if far > tol:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [pts[k] for k in sorted(keep)]


def rings(geometry):
    for poly in [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]:
        yield from poly


def build(features, code, project, box, width, tol, dot):
    """features -> (height, {code: path}). box is (lon1, lat1, lon2, lat2); parts outside are left out."""
    lon1, lat1, lon2, lat2 = box
    edge = [project(lon1 + (lon2 - lon1) * i / 40, lat) for i in range(41) for lat in (lat1, lat2)] + [project(lon, lat1 + (lat2 - lat1) * i / 40) for i in range(41) for lon in (lon1, lon2)]
    x0, x1, y0, y1 = min(x for x, _ in edge), max(x for x, _ in edge), min(y for _, y in edge), max(y for _, y in edge)
    k, out, mid = width / (x1 - x0), {}, {}
    for f in features:
        c = code(f["properties"])
        if not c:
            continue
        parts, best, land = [], None, []
        for ring in rings(f["geometry"]):
            if not any(lon1 <= p[0] <= lon2 and lat1 <= p[1] <= lat2 for p in ring):
                continue
            q = [((x - x0) * k, (y - y0) * k) for x, y in (project(p[0], p[1]) for p in ring)]
            w, h = max(x for x, _ in q) - min(x for x, _ in q), max(y for _, y in q) - min(y for _, y in q)
            if best is None or w * h > best[0]:
                best = w * h, q
            if max(w, h) < 2.5 * tol:
                continue
            land.append(simplify(q, tol))
            q = [(round(x), round(y)) for x, y in land[-1]]
            q = [p for i, p in enumerate(q) if i == 0 or p != q[i - 1]]
            if len(q) > 3:
                d, last = f"M{q[0][0]},{q[0][1]}l", q[0]
                for x, y in q[1:-1]:
                    d += f"{x - last[0]},{y - last[1]} "
                    last = x, y
                parts.append(d.strip() + "z")
        if best:
            x, y = map(round, middle(land, best[1]))
        if best and (not parts or best[0] < dot * dot) and dot:      # a very small state gets a square, so that it is visible
            r = round(dot / 2)
            parts = [f"M{x - r},{y - r}h{2 * r}v{2 * r}h{-2 * r}z"]
        if parts:
            out[c] = out.get(c, "") + "".join(parts)
            mid[c] = [x, y, round(math.sqrt(best[0]))]
    return round((y1 - y0) * k), dict(sorted(out.items())), mid, lambda b: crop(b, project, x0, y0, k)


def middle(land, largest):
    """The place for a label: the point in the largest part that is farthest from all borders. A hole (a city in its county) is not land."""
    xs, ys = [x for x, _ in largest], [y for _, y in largest]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    edges, best = [e for q in land for e in zip(q, q[1:] + q[:1])], (0, x0 + w / 2, y0 + h / 2)
    for i in range(1, 30):
        for j in range(1, 30):
            x, y, inside, near = x0 + w * i / 30, y0 + h * j / 30, False, math.inf
            for (x1, y1), (x2, y2) in edges:
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    inside = not inside
                n = (x2 - x1) ** 2 + (y2 - y1) ** 2
                s = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / n)) if n else 0
                near = min(near, math.hypot(x - x1 - s * (x2 - x1), y - y1 - s * (y2 - y1)))
            if inside and near > best[0]:
                best = near, x, y
    return best[1:]


def crop(b, project, x0, y0, k):
    lon1, lat1, lon2, lat2 = b
    e = [project(lon1 + (lon2 - lon1) * i / 20, lat) for i in range(21) for lat in (lat1, lat2)] + [project(lon, lat1 + (lat2 - lat1) * i / 20) for i in range(21) for lon in (lon1, lon2)]
    xs, ys = [(x - x0) * k for x, _ in e], [(y - y0) * k for _, y in e]
    return [round(min(xs)), round(min(ys)), round(max(xs) - min(xs)), round(max(ys) - min(ys))]


def country(p):
    c = {"Kosovo": "XK", "Somaliland": "SO", "Northern Cyprus": "CY"}.get(p["ADMIN"], p["ISO_A2_EH"])
    return c if len(c) == 2 and c != "AQ" else None


def load(name):
    return json.loads((SRC / name).read_text("utf-8"))["features"]


ne = load("ne50.geojson")
maps = {}
h, paths, mid, at = build(ne, country, equal_earth, (-180, -56, 180, 78), 2400, 1.1, 9)
maps["world"] = {"w": 2400, "h": h, "views": {
    "world": at((-150, -55, 178, 76)), "north_america": at((-128, 8, -58, 62)), "south_america": at((-84, -55, -34, 13)), "africa": at((-19, -35, 52, 38)),
    "asia": at((28, -11, 148, 54)), "middle_east": at((25, 11, 64, 43)), "east_asia": at((92, -11, 146, 47)), "oceania": at((110, -48, 179, 0))}, "mid": mid, "paths": paths}
h, paths, mid, at = build(ne, country, laea, (-24, 34, 45, 71), 1600, 0.9, 7)
maps["europe"] = {"w": 1600, "h": h, "views": {"europe": at((-10, 35.5, 31, 70)), "region": at((8.5, 38.5, 28.5, 49))}, "mid": mid, "paths": paths}
eu = [f for f in load("nuts2.geojson") if not f["properties"]["NUTS_ID"].startswith(("TR", "IS"))]
h, paths, mid, at = build(eu, lambda p: p["NUTS_ID"], laea, (-24, 34, 45, 71), 1600, 0.9, 6)
maps["nuts2"] = {"w": 1600, "h": h, "views": {"europe": at((-10, 35.5, 31, 70)), "region": at((8.5, 38.5, 28.5, 49))}, "mid": mid, "paths": paths}
hr = [f for f in load("nuts3.geojson") if f["properties"]["NUTS_ID"].startswith("HR")]
h, paths, mid, at = build(hr, lambda p: p["NUTS_ID"], lambda lon, lat: laea(lon, lat, 16.4, 44.5), (13.3, 42.3, 19.6, 46.7), 1000, 0.8, 0)
maps["croatia"] = {"w": 1000, "h": h, "views": {"croatia": [0, 0, 1000, h]}, "mid": mid, "paths": paths}
OUT.write_text("/* Built by tools/shapes.py. Outlines: Natural Earth (public domain); EU regions: Eurostat GISCO, (c) EuroGeographics. */\n"
               "economix.shapes=" + json.dumps(maps, separators=(",", ":")) + ";\n", "utf-8", newline="\n")
print({k: (len(v["paths"]), v["w"], v["h"], v["views"]) for k, v in maps.items()}, f"{OUT.stat().st_size / 1000:.0f} KB")
