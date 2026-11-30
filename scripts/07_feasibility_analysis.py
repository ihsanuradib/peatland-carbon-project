#!/usr/bin/env python3
"""
07_feasibility_analysis.py

Spatial feasibility analysis behind the dashboard (index.html).

Inputs
  data/sigap/*.js              layer cache from 05_download_sigap_layers.py
  data/osm/drainage.geojson    drainage network from 06_download_osm_drainage.py
  outputs/sampling/sampling_design.csv   plot allocation from 04_sampling_design.py

Steps
  1. Land cover, peat depth, land status, fire and wildlife layers clipped to the AOI.
  2. Activity zones: land cover x peat.
  3. Eligibility screen: rewetting zone inside the forest estate, minus released land
     and the PPTPKH tenure-settlement areas. Each step is kept for the funnel chart.
  4. What the eligible land looks like: peat depth, fire class, overlaps with the
     FOLU Net Sink plan, social forestry and the national park, patch sizes.
  5. Drainage: canal length and density per zone, share of the eligible area within
     reach of a canal, indicative number of canal blocks.
  6. Emission reductions with IPCC 2013 Wetlands Supplement Tier 1 factors.
  7. Field network: stratified random biomass plots and dipwell transects.

Outputs
  data/dashboard/summary.js    every number shown on the dashboard
  data/dashboard/geo.js        generalised map layers for the dashboard
  outputs/sampling/plots.csv, dipwells.csv, mrv_network.geojson   field-ready lists

Areas are computed in an equal-area projection (EPSG:6933), lengths and
distances in UTM 49S (EPSG:32749).
"""
import csv
import json
import os
import re
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString, Point, box, mapping
from shapely.prepared import prep

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geoservices as gs  # noqa: E402

CACHE = os.path.join(gs.ROOT, "data", "sigap")
DRAINAGE = os.path.join(gs.ROOT, "data", "osm", "drainage.geojson")
ALLOCATION = os.path.join(gs.ROOT, "outputs", "sampling", "sampling_design.csv")
OUT_WEB = os.path.join(gs.ROOT, "data", "dashboard")
OUT_FIELD = os.path.join(gs.ROOT, "outputs", "sampling")
os.makedirs(OUT_WEB, exist_ok=True)
os.makedirs(OUT_FIELD, exist_ok=True)

EQUAL_AREA = "EPSG:6933"
UTM = "EPSG:32749"
SIMPLIFY = 0.00005      # analysis geometry, ~5 m
WEB_TOLERANCE = 0.0004  # dashboard geometry, ~45 m; fine at the 1:250k display scale
WEB_MIN_PART = 2e-6     # drop map slivers under ~2.5 ha (areas still use full geometry)
SEED = 2027

LANDCOVER_GROUPS = {
    "Forest": {"Hutan Rimba"},
    "Shrub and open swamp": {"Semak Belukar", "Rawa", "Herba dan Rumput"},
    "Plantation": {"Perkebunan/Kebun", "Perkebunan"},
    "Agriculture": {"Pertanian", "Tegalan/Ladang", "Sawah"},
}
DEPTHS = ["1-2 m", "2-3 m", "3-5 m", "5-7 m"]
FIRE_CLASSES = {"Sedang": "Moderate", "Tinggi": "High", "Sangat Tinggi": "Very high"}

cat = gs.load_catalogue()
AOI = box(*gs.aoi_bbox(cat))


# ---------------------------------------------------------------- helpers
def xy_only(coords):
    """Drop Z/M values; some services return [x, y, null]."""
    if coords and isinstance(coords[0], (int, float)):
        return coords[:2]
    return [xy_only(c) for c in coords]


def load(layer_id):
    txt = open(os.path.join(CACHE, f"{layer_id}.js"), encoding="utf-8").read()
    data = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    for ft in data["features"]:
        ft["geometry"]["coordinates"] = xy_only(ft["geometry"]["coordinates"])
    gdf = gpd.GeoDataFrame.from_features(data["features"], crs=4326)
    gdf["geometry"] = gdf.geometry.make_valid().simplify(SIMPLIFY)
    gdf = gpd.clip(gdf, AOI)
    return gdf[~gdf.is_empty & gdf.geom_type.isin(["Polygon", "MultiPolygon", "GeometryCollection"])]


def polys(g):
    """Polygonal part of a geometry (overlays can return collections)."""
    if g is None or g.is_empty:
        return None
    parts = [p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.union_all(parts) if parts else None


def merge(gdf):
    return polys(gdf.union_all()) if len(gdf) else None


def inter(a, b):
    if a is None or b is None:
        return None
    return polys(a.intersection(b))


def minus(a, b):
    if a is None:
        return None
    return a if b is None else polys(a.difference(b))


def ha(g):
    if g is None or g.is_empty:
        return 0.0
    return float(gpd.GeoSeries([g], crs=4326).to_crs(EQUAL_AREA).area.iloc[0] / 1e4)


def to_utm(g):
    return gpd.GeoSeries([g], crs=4326).to_crs(UTM).iloc[0]


def rnd(c):
    if isinstance(c[0], (int, float)):
        return [round(c[0], 5), round(c[1], 5)]
    return [rnd(x) for x in c]


def web_polygon(g):
    g = polys(g)
    if g is None:
        return None
    parts = [p for p in shapely.get_parts(g) if p.area >= WEB_MIN_PART]
    if not parts:
        return None
    g = shapely.MultiPolygon(parts).simplify(WEB_TOLERANCE, preserve_topology=True)
    return {"type": g.geom_type, "coordinates": rnd(mapping(g)["coordinates"])}


def feature(key, label, g, **props):
    geom = web_polygon(g)
    if geom is None:
        return None
    return {"type": "Feature", "properties": {"key": key, "label": label, "ha": round(ha(g)), **props},
            "geometry": geom}


def collection(features):
    return {"type": "FeatureCollection", "features": [f for f in features if f]}


def share(part, whole):
    return part / whole if whole else 0.0


# ---------------------------------------------------------------- 1. layers
print("Loading layers...")
lc = load("penutup_lahan_big")
peat = load("gambut_big")
fire = load("rawan_karhutla_big")

aoi_ha = ha(AOI)
groups = {k: merge(lc[lc["REMARK"].isin(v)]) for k, v in LANDCOVER_GROUPS.items()}
lc_ha = {k: ha(g) for k, g in groups.items()}
lc_ha["Water and settlement"] = aoi_ha - sum(lc_ha.values())


def depth_class(landform):
    m = re.search(r"\((\d+) cm - < (\d+) cm\)", landform or "")
    if not m:
        return None
    return {1: "1-2 m", 2: "2-3 m", 3: "3-5 m", 5: "5-7 m"}[int(m.group(1)) // 100]


peat["depth"] = peat["landform"].map(depth_class)
peat_all = merge(peat)
depth_geom = {d: merge(peat[peat["depth"] == d]) for d in DEPTHS}
depth_ha = {d: ha(g) for d, g in depth_geom.items()}
no_depth_geom = merge(peat[peat["depth"].isna()])
deep_peat = polys(shapely.union_all([depth_geom["3-5 m"], depth_geom["5-7 m"]]))

MID_DEPTH = {"1-2 m": 1.5, "2-3 m": 2.5, "3-5 m": 4.0, "5-7 m": 6.0}
C_FRACTION = 0.50
stock = {str(bd): sum(depth_ha[d] * MID_DEPTH[d] * 10000 * bd * C_FRACTION for d in DEPTHS) / 1e6
         for bd in (0.08, 0.10, 0.12)}  # Mt C

fire_geom = {c: merge(fire[fire["kelas"] == c]) for c in FIRE_CLASSES}

status = {
    "estate": merge(load("penetapan_kh_big")),
    "released": merge(load("pelepasan_kh_big")),
    "pptpkh": merge(load("pptpkh")),
    "social_forestry": merge(gpd.GeoDataFrame(pd.concat([load("pphd_big"), load("pphtr_big")]), crs=4326)),
    "national_park": merge(load("zonasi_konservasi_big")),
}
folu = load("renja_folu")
folu = folu[folu["RO"].astype(str).str.strip() != "0"]
status["folu"] = merge(folu)
STATUS_LABELS = {
    "estate": "Designated forest estate",
    "released": "Released from forest estate",
    "pptpkh": "Tenure settlement (PPTPKH)",
    "social_forestry": "Social forestry permits",
    "national_park": "National park zones",
    "folu": "FOLU Net Sink 2030 plan",
}
status_ha = {k: ha(g) for k, g in status.items()}

wildlife = load("satwa")
SPECIES = {  # local name -> (English, scientific)
    "Orangutan Kalimantan": ("Bornean orangutan", "Pongo pygmaeus"),
    "Rangkong Gading": ("Helmeted hornbill", "Rhinoplax vigil"),
    "Bangau Storm": ("Storm's stork", "Ciconia stormi"),
    "Cica Daun Besar": ("Greater green leafbird", "Chloropsis sonnerati"),
    "Owa Jenggot Putih": ("Bornean white-bearded gibbon", "Hylobates albibarbis"),
    "Bekantan": ("Proboscis monkey", "Nasalis larvatus"),
    "Macan Dahan": ("Sunda clouded leopard", "Neofelis diardi"),
}
species_geom = {n: merge(g) for n, g in wildlife.groupby("NAMSAT")}
species_iucn = {n: sorted(set(g["IUCN"]))[0] for n, g in wildlife.groupby("NAMSAT")}
habitat_any = polys(shapely.union_all(list(species_geom.values())))

critical = load("lahan_kritis_big")
critical_ha = {c: ha(merge(g)) for c, g in critical.groupby("kritis")}
nsdh = load("nsdh_pl_big")
nsdh_ha = {f"{a}->{b}": ha(merge(g)) for (a, b), g in nsdh.groupby(["pl_awal", "pl_akhir"])}

# ---------------------------------------------------------------- 2. zones
print("Zones and eligibility...")
farmed = polys(groups["Plantation"].union(groups["Agriculture"]))
zones = {
    "rewet": inter(groups["Shrub and open swamp"], peat_all),
    "farmed": inter(farmed, peat_all),
    "protect": inter(groups["Forest"], peat_all),
}
ZONE_LABELS = {
    "rewet": "Rewet and revegetate (shrub / open peat)",
    "farmed": "Farmed peat (plantation / agriculture)",
    "protect": "Protect forest on peat",
}
zone_ha = {k: ha(g) for k, g in zones.items()}

# ---------------------------------------------------------------- 3. eligibility funnel
rewet_estate = inter(zones["rewet"], status["estate"])
after_released = minus(rewet_estate, status["released"])
eligible = minus(after_released, status["pptpkh"])
eligible_ha = ha(eligible)
funnel = [
    {"step": "Area of Interest", "ha": aoi_ha, "rule": "Rectangular study box"},
    {"step": "Peat", "ha": ha(peat_all), "rule": "Peat map, any depth"},
    {"step": "Drained shrub and open peat", "ha": zone_ha["rewet"],
     "rule": "Shrub, swamp or grass on peat; forest and farmed peat set aside"},
    {"step": "Inside the designated forest estate", "ha": ha(rewet_estate),
     "rule": "Single state landholder; permit route exists"},
    {"step": "Outside released land", "ha": ha(after_released), "rule": "Released land is non-forest (APL)"},
    {"step": "Outside tenure settlement (PPTPKH)", "ha": eligible_ha,
     "rule": "Land being allocated to communities is left out"},
]
excluded_rewet = minus(zones["rewet"], eligible)

# ---------------------------------------------------------------- 4. eligible land profile
print("Eligible land profile...")
eligible_depth = {d: ha(inter(eligible, g)) for d, g in depth_geom.items()}
eligible_depth["No depth class"] = ha(inter(eligible, no_depth_geom))
eligible_fire = {FIRE_CLASSES[c]: ha(inter(eligible, g)) for c, g in fire_geom.items()}
eligible_overlap = {
    "folu": ha(inter(eligible, status["folu"])),
    "social_forestry": ha(inter(eligible, status["social_forestry"])),
    "national_park": ha(inter(eligible, status["national_park"])),
    "deep_peat": ha(inter(eligible, deep_peat)),
    "habitat": ha(inter(eligible, habitat_any)),
    "very_high_fire": eligible_fire["Very high"],
}
zone_overlap = {k: {"estate": ha(inter(g, status["estate"])),
                    "pptpkh": ha(inter(g, status["pptpkh"])),
                    "very_high_fire": ha(inter(g, fire_geom["Sangat Tinggi"]))}
                for k, g in zones.items()}

ro_eligible = {}
for _, row in folu.iterrows():
    a = ha(inter(eligible, row.geometry))
    for c in set(re.findall(r"RO\s*(\d+)", str(row["RO"]))):
        ro_eligible[f"RO {c}"] = ro_eligible.get(f"RO {c}", 0) + a
ro_aoi = {}
for _, row in folu.iterrows():
    a = ha(row.geometry)
    for c in set(re.findall(r"RO\s*(\d+)", str(row["RO"]))):
        ro_aoi[f"RO {c}"] = ro_aoi.get(f"RO {c}", 0) + a

patch_ha = sorted((ha(p) for p in shapely.get_parts(eligible)), reverse=True)
patches = {
    "count": int(sum(1 for a in patch_ha if a >= 1)),
    "largest_ha": patch_ha[0],
    "ha_in_patches_over_1000": sum(a for a in patch_ha if a >= 1000),
    "ha_in_patches_over_10000": sum(a for a in patch_ha if a >= 10000),
}

eligible_utm = to_utm(eligible)
farmed_utm = to_utm(farmed)
edge_ha = ha(gpd.GeoSeries([eligible_utm.intersection(farmed_utm.buffer(1000))], crs=UTM)
             .to_crs(4326).iloc[0])

# ---------------------------------------------------------------- 5. drainage
print("Drainage network...")
dr = gpd.read_file(DRAINAGE)
dr = gpd.clip(dr, AOI)
dr = dr[dr.geom_type.isin(["LineString", "MultiLineString"])].to_crs(UTM)
dr["km"] = dr.length / 1000
zone_utm = {k: to_utm(g) for k, g in zones.items()}
zone_utm["eligible"] = eligible_utm


def km_inside(lines, poly):
    return float(gpd.clip(lines, poly).length.sum() / 1000)


canal_km = {t: float(g["km"].sum()) for t, g in dr.groupby("waterway")}
canal_km_zone = {k: {t: km_inside(g, poly) for t, g in dr.groupby("waterway")}
                 for k, poly in zone_utm.items()}
drain_union = dr.geometry.union_all()
reach = {}
for dist in (500, 1000):
    near = eligible_utm.intersection(drain_union.buffer(dist))
    reach[str(dist)] = share(near.area, eligible_utm.area)
elig_km = sum(canal_km_zone["eligible"].values())
BLOCK_SPACING_M = (250, 500)  # planning range; final spacing comes from a DEM-based design
drainage = {
    "km_by_type": canal_km,
    "km_by_zone": canal_km_zone,
    "eligible_km": elig_km,
    "eligible_density_m_per_ha": elig_km * 1000 / eligible_ha,
    "eligible_share_within_m": reach,
    "blocks_indicative": [round(elig_km * 1000 / s) for s in BLOCK_SPACING_M[::-1]],
    "block_spacing_m": list(BLOCK_SPACING_M),
    "fetched": json.load(open(DRAINAGE, encoding="utf-8")).get("fetched"),
}

# ---------------------------------------------------------------- 6. emission reductions
GWP_CH4 = 28                      # IPCC AR5, 100-yr
C_TO_CO2, CH4C_TO_CH4 = 44 / 12, 16 / 12
ef = {
    "baseline": {
        "CO2 from peat oxidation": 5.3 * C_TO_CO2,               # Table 2.1, cleared forest land (shrubland)
        "Dissolved organic carbon": 0.82 * C_TO_CO2,             # Table 2.2
        "CH4 from drained land": 4.9 / 1000 * GWP_CH4,           # Table 2.3
        "CH4 from ditches": 2259 * 0.02 / 1000 * GWP_CH4,        # Table 2.4, Frac_ditch 0.02
    },
    "project": {
        "CO2 from peat oxidation": 0.0,                          # Table 3.1
        "Dissolved organic carbon": 0.51 * C_TO_CO2,             # Table 3.2
        "CH4 from rewetted land": 41 * CH4C_TO_CH4 / 1000 * GWP_CH4,  # Table 3.3
    },
}
baseline = sum(ef["baseline"].values())
project = sum(ef["project"].values())
net_per_ha = baseline - project

SCENARIOS = {  # share of area reaching a near-surface water table, leakage, buffer
    "Low": (0.40, 0.10, 0.30),
    "Central": (0.60, 0.05, 0.20),
    "High": (0.80, 0.00, 0.15),
}
CREDITING_YEARS, RAMP_UP_YEARS = 30, 5
ramp = [min((t - 0.5) / RAMP_UP_YEARS, 1.0) for t in range(1, CREDITING_YEARS + 1)]
er = {}
for name, (eff, leak, buf) in SCENARIOS.items():
    credits = eligible_ha * net_per_ha * eff * (1 - leak) * (1 - buf)
    er[name] = {"effectiveness": eff, "leakage": leak, "buffer": buf,
                "credits_tco2e_yr": credits, "credits_30yr": credits * sum(ramp)}

# ---------------------------------------------------------------- 7. field network
print("Field network...")
rng = np.random.default_rng(SEED)


def random_points(poly, n, min_dist, inset=100):
    """Stratified random points inside poly (UTM), away from edges and from each other."""
    area = poly.buffer(-inset)
    if area.is_empty:
        area = poly
    pa = prep(area)
    minx, miny, maxx, maxy = area.bounds
    pts, tries = [], 0
    while len(pts) < n and tries < 500000:
        tries += 1
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if pa.contains(p) and all(p.distance(q) >= min_dist for q in pts):
            pts.append(p)
    return pts


def to_lonlat(points):
    s = gpd.GeoSeries(points, crs=UTM).to_crs(4326)
    return [(round(p.x, 6), round(p.y, 6)) for p in s]


plots = []
with open(ALLOCATION, encoding="utf-8") as f:
    allocation = {r["stratum"]: int(r["plots_final"]) for r in csv.DictReader(f)}
for stratum, n in allocation.items():
    pts = random_points(to_utm(groups[stratum]), n, min_dist=2000)
    for i, (lon, lat) in enumerate(to_lonlat(pts), 1):
        plots.append({"id": f"P-{stratum[:2].upper()}-{i:02d}", "stratum": stratum, "lon": lon, "lat": lat})

DIPWELL_OFFSETS = (25, 50, 100, 200, 400)  # m from the canal, perpendicular
TRANSECTS = {"eligible": 20, "protect": 4}  # forest transects are the wet reference


def transects(zone_key, n, min_dist=4000):
    poly = zone_utm[zone_key]
    lines = gpd.clip(dr, poly)
    lines = lines[lines.length > 300]
    pp = prep(poly)
    out, tries = [], 0
    weights = (lines.length / lines.length.sum()).to_numpy()
    while len(out) < n and tries < 5000 and len(lines):
        tries += 1
        row = lines.iloc[rng.choice(len(lines), p=weights)]
        geom = row.geometry if row.geometry.geom_type == "LineString" else max(row.geometry.geoms, key=lambda g: g.length)
        d = rng.uniform(50, geom.length - 50)
        a, b = geom.interpolate(d - 20), geom.interpolate(d + 20)
        origin = geom.interpolate(d)
        if any(origin.distance(o) < min_dist for o, _ in out):
            continue
        dx, dy = b.x - a.x, b.y - a.y
        norm = (dx * dx + dy * dy) ** 0.5 or 1
        for side in (1, -1):
            nx, ny = -dy / norm * side, dx / norm * side
            wells = [Point(origin.x + nx * o, origin.y + ny * o) for o in DIPWELL_OFFSETS]
            if all(pp.contains(w) for w in wells):
                out.append((origin, wells))
                break
    return out


dipwells = []
for zone_key, n in TRANSECTS.items():
    for i, (origin, wells) in enumerate(transects(zone_key, n), 1):
        tid = f"T-{'R' if zone_key == 'eligible' else 'F'}{i:02d}"
        for off, (lon, lat) in zip(DIPWELL_OFFSETS, to_lonlat(wells)):
            dipwells.append({"id": f"{tid}-{off}", "transect": tid,
                             "zone": "Rewetting" if zone_key == "eligible" else "Forest reference",
                             "distance_m": off, "lon": lon, "lat": lat})

for name, rows in (("plots.csv", plots), ("dipwells.csv", dipwells)):
    with open(os.path.join(OUT_FIELD, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
network = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {k: v for k, v in r.items() if k not in ("lon", "lat")} | {"kind": kind},
     "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]}}
    for kind, rows in (("biomass_plot", plots), ("dipwell", dipwells)) for r in rows]}
with open(os.path.join(OUT_FIELD, "mrv_network.geojson"), "w", encoding="utf-8") as f:
    json.dump(network, f)

# ---------------------------------------------------------------- outputs
summary = {
    "aoi_ha": aoi_ha, "aoi_bbox": list(gs.aoi_bbox(cat)),
    "landcover_ha": lc_ha,
    "peat_ha": ha(peat_all), "peat_depth_ha": depth_ha, "peat_no_depth_ha": ha(no_depth_geom),
    "deep_peat_ha": ha(deep_peat), "peat_carbon_MtC": stock,
    "zones_ha": zone_ha, "zone_labels": ZONE_LABELS, "zone_overlap_ha": zone_overlap,
    "forest_on_mineral_ha": lc_ha["Forest"] - zone_ha["protect"],
    "funnel": funnel, "eligible_ha": eligible_ha, "excluded_rewet_ha": ha(excluded_rewet),
    "eligible_depth_ha": eligible_depth, "eligible_fire_ha": eligible_fire,
    "eligible_overlap_ha": eligible_overlap, "eligible_patches": patches,
    "eligible_within_1km_of_farmland_ha": edge_ha,
    "status_ha": status_ha, "status_labels": STATUS_LABELS,
    "fire_ha": {FIRE_CLASSES[c]: ha(g) for c, g in fire_geom.items()},
    "folu_ro_ha": ro_aoi, "folu_ro_eligible_ha": ro_eligible,
    "species": [{"local": n, "name": SPECIES[n][0], "latin": SPECIES[n][1], "iucn": species_iucn[n],
                 "ha": ha(g), "eligible_ha": ha(inter(eligible, g))}
                for n, g in species_geom.items()],
    "critical_land_ha": critical_ha, "nsdh_change_ha": nsdh_ha,
    "drainage": drainage,
    "ef_tco2e_ha_yr": ef, "ef_totals": {"baseline": baseline, "project": project, "net": net_per_ha},
    "gwp_ch4": GWP_CH4, "scenarios": er, "ramp": ramp,
    "crediting_years": CREDITING_YEARS, "ramp_up_years": RAMP_UP_YEARS,
    "sampling": {"allocation": allocation, "plots": len(plots),
                 "transects": len({d["transect"] for d in dipwells}), "dipwells": len(dipwells),
                 "dipwell_offsets_m": list(DIPWELL_OFFSETS)},
}
with open(os.path.join(OUT_WEB, "summary.js"), "w", encoding="utf-8") as f:
    f.write("window.FEAS = " + json.dumps(summary, ensure_ascii=False, indent=1) + ";\n")

print("Map layers...")
dr_web = dr.to_crs(4326)
geo = {
    "aoi": mapping(AOI)["coordinates"],
    "peat": collection([feature(d, d, depth_geom[d]) for d in DEPTHS]
                       + [feature("none", "Tidal backswamp, no depth class", no_depth_geom)]),
    "landcover": collection([feature(k, k, g) for k, g in groups.items()]),
    "eligibility": collection([
        feature("eligible", "Eligible for rewetting credits", eligible),
        feature("excluded", "Shrub peat outside the estate or in PPTPKH", excluded_rewet),
        feature("protect", ZONE_LABELS["protect"], zones["protect"]),
        feature("farmed", ZONE_LABELS["farmed"], zones["farmed"]),
    ]),
    "status": collection([feature(k, STATUS_LABELS[k], g) for k, g in status.items()]),
    "fire": collection([feature(v, v, fire_geom[c]) for c, v in FIRE_CLASSES.items()]),
    "habitat": collection([feature(n, SPECIES[n][0], g, iucn=species_iucn[n])
                           for n, g in species_geom.items()]),
    "drainage": {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"key": t, "km": round(canal_km.get(t, 0))},
         "geometry": (lambda g: {"type": g.geom_type, "coordinates": rnd(mapping(g)["coordinates"])})(
             shapely.line_merge(shapely.union_all(g.geometry.to_numpy())).simplify(0.0001))}
        for t, g in dr_web.groupby("waterway")]},
    "plots": [[p["lon"], p["lat"], p["id"], p["stratum"]] for p in plots],
    "dipwells": [[d["lon"], d["lat"], d["id"], d["zone"], d["distance_m"]] for d in dipwells],
}
with open(os.path.join(OUT_WEB, "geo.js"), "w", encoding="utf-8") as f:
    f.write("window.FEAS_GEO = " + json.dumps(geo, separators=(",", ":")) + ";\n")

print(json.dumps({k: summary[k] for k in ("eligible_ha", "eligible_overlap_ha", "eligible_patches",
                                          "drainage", "ef_totals", "sampling")}, indent=1))
print("Sizes:", {n: os.path.getsize(os.path.join(OUT_WEB, n)) for n in os.listdir(OUT_WEB)})
