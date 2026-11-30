"""
geoservices.py - shared helpers for the layer catalogue (data/layers.js)
and ArcGIS REST queries. Used by 02_sigap_legal_overlay.py and
05_download_sigap_layers.py. Only `requests` is required.

Sources (see data/layers.js):
  kemenhut  Kementerian Kehutanan - Geoportal Planologi (Peta_Interaktif_2026)
  big       Badan Informasi Geospasial - Satu Peta (PUBLIK)

The old KLHK SIGAP host (geoportal.menlhk.go.id) no longer exists; both new
servers have valid TLS certificates, so certificate checks stay ON.
"""
import json
import os
import re
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CATALOGUE_JS = os.path.join(ROOT, "data", "layers.js")

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "peatland-carbon-project/2.0 (+research; python-requests)"

# Place names, admin codes, group names and decree numbers are dropped from all
# outputs, since the AOI is a generic study box. Same rule as overlay_viewer.html.
HIDDEN_FIELD_RE = re.compile(
    r"^(wadm\w*|wiad\w*|nama_(prov|kab|kec|desa|ld|kelompok|kth|lembaga)\w*|n?prov(insi)?|kab(upaten)?|kec(amatan)?|desa|kelurahan"
    r"|bpdas\w*|nupt|nkws|namobj|lokasi|kode_(prov|kab|kec|desa)\w*|kd\w*pum|kdpkab|kd\w*bps"
    r"|no_?sk\w*|nosk\w*|tgl_?sk\w*|tglsk\w*)$", re.IGNORECASE)

ID_CHUNK = 200          # object ids per feature request
SIMPLIFY_DEG = 0.00003  # ~3 m server-side generalisation; keeps cache files small


def load_catalogue(path=CATALOGUE_JS):
    """Parse data/layers.js (JS wrapper around strict JSON)."""
    txt = open(path, encoding="utf-8").read()
    body = txt[txt.index("{", txt.index("LAYER_CATALOGUE")): txt.rindex("}") + 1]
    cat = json.loads(body)
    for grp in cat["groups"]:
        for lyr in grp["layers"]:
            src = cat["sources"][lyr["src"]]
            lyr["group"] = grp["group"]
            lyr["source_label"] = src["label"]
            lyr["url"] = f"{src['base']}/{lyr['service']}/MapServer"
    return cat


def aoi_bbox(cat):
    """(minx, miny, maxx, maxy) of the rectangular AOI, EPSG:4326."""
    return tuple(float(v) for v in cat["aoi"]["bbox"])


def aoi_ring(cat):
    minx, miny, maxx, maxy = aoi_bbox(cat)
    return [[minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy], [minx, miny]]


def aoi_geojson(cat):
    return {"type": "FeatureCollection", "features": [{"type": "Feature",
            "properties": {"name": cat["aoi"].get("name", "AOI")},
            "geometry": {"type": "Polygon", "coordinates": [aoi_ring(cat)]}}]}


def hidden_field(key, lyr=None):
    base = key.split(".")[-1]
    hide = {h.lower() for h in ((lyr or {}).get("hide") or [])}
    return bool(HIDDEN_FIELD_RE.match(base)) or base.lower() in hide


def clean_properties(props, lyr=None):
    """Drop place / admin name attributes (see HIDDEN_FIELD_RE and the layer's "hide" list)."""
    return {k: v for k, v in (props or {}).items() if not hidden_field(k, lyr)}


def iter_layers(cat, queryable_only=False):
    for grp in cat["groups"]:
        for lyr in grp["layers"]:
            if queryable_only and not (lyr.get("query") and lyr.get("layer") is not None):
                continue
            yield lyr


def by_id(cat):
    return {l["id"]: l for l in iter_layers(cat)}


def _get(url, params, timeout=120, retries=3):
    last = None
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict) and "error" in data:
                raise RuntimeError(f"server error {data['error'].get('code')}: {data['error'].get('message')}")
            return data
        except Exception as exc:  # noqa: BLE001 - report and retry
            last = exc
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{url} -> {last}")


def query_features(lyr, bbox, simplify=SIMPLIFY_DEG):
    """Return GeoJSON features of `lyr` intersecting bbox=(minx,miny,maxx,maxy) in EPSG:4326.

    Two-step (ids first, then features in chunks) so a server-side
    maxRecordCount can never silently truncate the result.
    """
    url = f"{lyr['url']}/{lyr['layer']}/query"
    spatial = {"geometry": ",".join(str(v) for v in bbox), "geometryType": "esriGeometryEnvelope",
               "inSR": "4326", "spatialRel": "esriSpatialRelIntersects", "where": "1=1"}
    ids = _get(url, {**spatial, "returnIdsOnly": "true", "f": "json"}).get("objectIds") or []
    feats = []
    for i in range(0, len(ids), ID_CHUNK):
        chunk = ids[i:i + ID_CHUNK]
        params = {"objectIds": ",".join(map(str, chunk)), "outFields": "*", "returnGeometry": "true",
                  "outSR": "4326", "geometryPrecision": "6", "f": "geojson"}
        if simplify:
            params["maxAllowableOffset"] = str(simplify)
        feats.extend(_get(url, params).get("features", []))
    return feats


# preferred classification attributes, in order (matched case-insensitively)
CAT_FIELDS = ["FUNGSI", "FUNGSIKWS", "KETERANGAN", "KET", "PL2025", "PL2024", "PL2022", "PENUTUPAN",
              "KELAS", "LANDFORM", "NAMOBJ", "NAMA", "WADMKC", "WADMKK", "WADMPR", "STATUS", "TIPE",
              "JENIS", "KATEGORI", "KRITERIA", "ZONA", "BLOK", "KODE_KHG"]


def _distinct(feats, key):
    vals = {str(ft.get("properties", {}).get(key, "")).strip() for ft in feats}
    vals.discard(""); vals.discard("-"); vals.discard("None")
    return vals


def pick_field(feats, preferred=None):
    """Choose the attribute that best classifies GeoJSON `feats`.

    An explicit `preferred` field wins; preferred == "-" means "do not classify".
    """
    if not feats or preferred == "-":
        return None
    keys = list(feats[0].get("properties", {}).keys())
    if preferred and preferred in keys:
        return preferred
    lower = {k.lower(): k for k in keys}
    for f in CAT_FIELDS:
        k = lower.get(f.lower())
        if k and 1 <= len(_distinct(feats, k)) <= 40:
            return k
    for k in keys:
        vals = _distinct(feats, k)
        if 1 <= len(vals) <= 25 and any(not v.replace('.', '').replace('-', '').isdigit() for v in vals):
            return k
    return None


def bbox_of_geojson(path):
    gj = json.load(open(path, encoding="utf-8"))
    xs, ys = [], []

    def walk(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for k in c:
                walk(k)
    for f in gj["features"]:
        walk(f["geometry"]["coordinates"])
    return min(xs), min(ys), max(xs), max(ys)
