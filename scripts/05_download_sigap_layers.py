#!/usr/bin/env python3
"""
05_download_sigap_layers.py   (pure-Python: only `requests` required)
=========================================================================
Download every *queryable* layer of the catalogue (data/layers.js) ONCE,
restricted to the rectangular Area of Interest (aoi.bbox in the catalogue),
and cache it locally so the viewer opens instantly and shows the area (ha)
of each category inside the AOI. Place / administrative name attributes are
dropped before writing (geoservices.clean_properties).

Sources: Kemenhut Geoportal Planologi (Peta_Interaktif_2026) and BIG Satu
Peta. The former KLHK SIGAP host geoportal.menlhk.go.id no longer exists.
Layers whose server refuses /query ("query": false in the catalogue) are
not cached - the viewer draws them live from the server instead.

Writes:
    data/sigap/<id>.js      ->  SIGAP_REGISTER("<id>", <FeatureCollection+areas>)
    data/sigap/manifest.js  ->  SIGAP_MANIFEST([ {id,name,group,source,count,total_ha,field,fetched} ])

Run:
    pip install requests
    python scripts/05_download_sigap_layers.py

Area is computed by dense point-sampling inside the AOI (indicative,
typically within a few % of the exact value). For exact legal areas use
02_sigap_legal_overlay.py.
=========================================================================
"""
import datetime as dt
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geoservices as gs  # noqa: E402

OUTDIR = os.path.join(gs.ROOT, "data", "sigap")
os.makedirs(OUTDIR, exist_ok=True)
GRID_CELLS = 60000
ROUND = 6


def point_in_ring(x, y, ring):
    inside = False
    n = len(ring); j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-15) + xi):
            inside = not inside
        j = i
    return inside


def iter_polys(geom):
    if not geom:
        return
    t = geom.get("type"); c = geom.get("coordinates")
    if t == "Polygon":
        yield c[0], c[1:]
    elif t == "MultiPolygon":
        for poly in c:
            yield poly[0], poly[1:]


def poly_bbox(outer):
    xs = [p[0] for p in outer]; ys = [p[1] for p in outer]
    return min(xs), min(ys), max(xs), max(ys)


def build_grid(rings):
    xs = [p[0] for r in rings for p in r]; ys = [p[1] for r in rings for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    w, h = maxx - minx, maxy - miny
    aspect = w / h
    ny = int(math.sqrt(GRID_CELLS / aspect)); nx = int(GRID_CELLS / ny)
    dx, dy = w / nx, h / ny
    latc = (miny + maxy) / 2.0
    cell_ha = (dx * 111320 * math.cos(math.radians(latc))) * (dy * 110540) / 10000.0
    pts = []
    for j in range(ny):
        y = miny + (j + 0.5) * dy
        for i in range(nx):
            x = minx + (i + 0.5) * dx
            if any(point_in_ring(x, y, r) for r in rings):
                pts.append((x, y))
    return pts, cell_ha, (minx, miny, maxx, maxy)


def round_coords(geom):
    return json.loads(json.dumps(geom), parse_float=lambda x: round(float(x), ROUND))


def compute_areas(feats, field, pts, cell_ha):
    prepared = []
    for ft in feats:
        cat = str(ft["properties"].get(field, "")).strip() if field else "(all)"
        polys = []
        for outer, holes in iter_polys(ft.get("geometry")):
            polys.append((poly_bbox(outer), outer, holes))
        if polys:
            prepared.append((cat, polys))
    areas = {}; total = 0.0
    if prepared:
        for (x, y) in pts:
            for cat, polys in prepared:
                hit = False
                for (bb, outer, holes) in polys:
                    if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]:
                        if point_in_ring(x, y, outer) and not any(point_in_ring(x, y, h) for h in holes):
                            hit = True; break
                if hit:
                    areas[cat] = areas.get(cat, 0.0) + cell_ha
                    total += cell_ha
                    break
    return ({k: round(v, 1) for k, v in sorted(areas.items(), key=lambda kv: -kv[1])},
            round(total, 1))


def previous_manifest():
    path = os.path.join(OUTDIR, "manifest.js")
    if not os.path.exists(path):
        return {}
    txt = open(path, encoding="utf-8").read()
    try:
        arr = json.loads(txt[txt.index("["): txt.rindex("]") + 1])
    except ValueError:
        return {}
    return {m.get("id", m.get("service")): m for m in arr}


def main():
    cat = gs.load_catalogue()
    rings = [gs.aoi_ring(cat)]
    pts, cell_ha, bbox = build_grid(rings)
    print(f"AOI bbox {bbox}\nSample points inside AOI: {len(pts):,} (cell {cell_ha:.2f} ha, "
          f"AOI ~{len(pts) * cell_ha:,.0f} ha)\n")
    old = previous_manifest()
    today = dt.date.today().isoformat()
    manifest, kept, empty = [], [], []
    for lyr in gs.iter_layers(cat, queryable_only=True):
        lid = lyr["id"]
        print(f"-> {lyr['name']} [{lid} @ {lyr['source_label']}]")
        try:
            feats = gs.query_features(lyr, bbox)
        except Exception as exc:  # noqa: BLE001
            print(f"   error: {exc}")
            if lid in old and os.path.exists(os.path.join(OUTDIR, f"{lid}.js")):
                manifest.append(old[lid]); kept.append(lid)
                print("   keeping previous cache")
            continue
        n_raw = len(feats)
        feats = [{"type": "Feature", "properties": gs.clean_properties(ft.get("properties"), lyr),
                  "geometry": ft["geometry"]} for ft in feats if ft.get("geometry")]
        if not feats:
            print("   server returned attributes only (geometry withheld) - mark query:false"
                  if n_raw else "   no features inside the AOI")
            empty.append(lid); continue
        field = gs.pick_field(feats, lyr.get("field"))
        areas, total = compute_areas(feats, field, pts, cell_ha)
        out = {"type": "FeatureCollection", "field": field, "total_ha": total,
               "source": lyr["source_label"], "fetched": today,
               "areas": [{"cat": k, "ha": v} for k, v in areas.items()],
               "features": [{"type": "Feature", "properties": ft["properties"],
                             "geometry": round_coords(ft["geometry"])} for ft in feats]}
        with open(os.path.join(OUTDIR, f"{lid}.js"), "w", encoding="utf-8") as f:
            f.write(f"SIGAP_REGISTER({json.dumps(lid)},{json.dumps(out, ensure_ascii=False)});")
        manifest.append({"id": lid, "name": lyr["name"], "group": lyr["group"], "source": lyr["source_label"],
                         "count": len(out["features"]), "total_ha": total, "field": field, "fetched": today})
        print(f"   OK - {len(feats)} features, ~{total:,.0f} ha inside AOI" + (f", by '{field}'" if field else ""))

    # remove cache files that no longer belong to any catalogue layer (e.g. old SIGAP names)
    valid = {m["id"] for m in manifest}
    for fn in os.listdir(OUTDIR):
        if fn.endswith(".js") and fn != "manifest.js" and fn[:-3] not in valid:
            os.remove(os.path.join(OUTDIR, fn)); print(f"   removed stale cache {fn}")

    with open(os.path.join(OUTDIR, "manifest.js"), "w", encoding="utf-8") as f:
        f.write(f"SIGAP_MANIFEST({json.dumps(manifest, ensure_ascii=False)});")
    print(f"\nDone. {len(manifest)} layers cached to {OUTDIR}"
          + (f" ({len(kept)} kept from previous run)" if kept else ""))
    if empty:
        print(f"No features inside the AOI: {', '.join(empty)}")
    print("Reopen overlay_viewer.html - cached layers load instantly; the rest stream live.")


if __name__ == "__main__":
    main()
