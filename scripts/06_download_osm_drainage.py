#!/usr/bin/env python3
"""
06_download_osm_drainage.py

Downloads the mapped drainage network (OpenStreetMap waterway=canal, drain,
ditch) inside the AOI through the Overpass API and stores it as GeoJSON in
data/osm/drainage.geojson. Only the waterway type is kept; names are dropped
like every other attribute that could identify places.

Drainage canals are the main driver of peat oxidation and fire, and the
canal-blocking plan is sized from them, so 07_feasibility_analysis.py uses this
file for canal length, drainage density and the dipwell network.

Data (c) OpenStreetMap contributors, ODbL 1.0.
Only `requests` is required.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geoservices as gs  # noqa: E402

OUT_DIR = os.path.join(gs.ROOT, "data", "osm")
OUT = os.path.join(OUT_DIR, "drainage.geojson")

# Public Overpass instances, tried in order. The main one is often at capacity.
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
TYPES = ("canal", "drain", "ditch")


def query(bbox):
    minx, miny, maxx, maxy = bbox
    return (f'[out:json][timeout:180];'
            f'way["waterway"~"^({"|".join(TYPES)})$"]({miny},{minx},{maxy},{maxx});'
            f'out tags geom;')


def fetch(q, attempts=3):
    for attempt in range(attempts):
        for url in ENDPOINTS:
            try:
                r = gs.SESSION.post(url, data={"data": q}, timeout=240)
                if r.status_code == 200 and r.text.lstrip().startswith("{"):
                    print(f"  {url}: OK")
                    return r.json()
                print(f"  {url}: HTTP {r.status_code}")
            except Exception as e:  # network errors: try the next mirror
                print(f"  {url}: {type(e).__name__}")
        time.sleep(15 * (attempt + 1))
    raise SystemExit("No Overpass endpoint answered. Try again later.")


def main():
    cat = gs.load_catalogue()
    bbox = gs.aoi_bbox(cat)
    print("Querying Overpass for canals, drains and ditches...")
    data = fetch(query(bbox))
    features = []
    for el in data.get("elements", []):
        if el.get("type") != "way" or len(el.get("geometry", [])) < 2:
            continue
        coords = [[round(p["lon"], 6), round(p["lat"], 6)] for p in el["geometry"]]
        features.append({"type": "Feature",
                         "properties": {"waterway": el["tags"].get("waterway")},
                         "geometry": {"type": "LineString", "coordinates": coords}})
    os.makedirs(OUT_DIR, exist_ok=True)
    fc = {"type": "FeatureCollection",
          "attribution": "(c) OpenStreetMap contributors, ODbL 1.0",
          "fetched": time.strftime("%Y-%m-%d"),
          "features": features}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(fc, f, separators=(",", ":"))
    counts = {t: sum(1 for ft in features if ft["properties"]["waterway"] == t) for t in TYPES}
    print(f"{len(features)} ways written to {OUT}: {counts}")


if __name__ == "__main__":
    main()
