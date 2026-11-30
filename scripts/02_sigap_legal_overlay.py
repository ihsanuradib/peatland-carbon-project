#!/usr/bin/env python3
"""
02_sigap_legal_overlay.py
=========================================================================
Overlay the rectangular Area of Interest (aoi.bbox in data/layers.js) with
the official forestry / land / peat map services to build the LEGAL context
of the study area.

Why it is needed
----------------
Before any methodology can be applied you must establish:
  * Forest-area status (Kawasan Hutan) -> HL / HP / HPK / APL  (land-tenure eligibility)
  * Peat presence and depth class                                (peat carbon pool, rewetting)
  * Peat hydrological unit (KHG) / peat ecosystem function        (where data exist)
  * Existing permits / social forestry (overlap = legal risk / additionality)
  * Land cover, fire risk and land degradation context

Place / administrative names are dropped from all outputs
(geoservices.clean_properties) - the AOI is a generic study box.

Data sources (see data/layers.js): Kemenhut Geoportal Planologi
(Peta_Interaktif_2026) and BIG Satu Peta. The former KLHK SIGAP host
geoportal.menlhk.go.id no longer exists. Several of the newest Kemenhut
layers (Kawasan Hutan 2026, PIPPIB 2026, PBPH 2026, land cover 2024/2025)
are VIEW-ONLY - the server refuses vector queries - so they are listed in
the report as "check visually in overlay_viewer.html" instead of being
measured here.

The script queries each layer for features that intersect the AOI,
clips them, computes the overlapping area (ha) per category, and writes:
    outputs/legal_overlay/<id>.geojson          (clipped features)
    outputs/legal_overlay/legal_summary.csv     (area per category)
    outputs/legal_overlay/legal_summary.md      (human-readable report block)

Run locally:
    pip install -r requirements.txt
    python 02_sigap_legal_overlay.py
=========================================================================
"""

import csv
import datetime as dt
import os
import sys
import warnings

import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geoservices as gs  # noqa: E402

warnings.filterwarnings("ignore")

# --------------------------------------------------------------------- config
ROOT = gs.ROOT
OUTDIR = os.path.join(ROOT, "outputs", "legal_overlay")
os.makedirs(OUTDIR, exist_ok=True)

# (catalogue id, classification field or None = auto-detect, friendly label)
SERVICES = [
    ("penetapan_kh_big",  None,       "Forest area status (Penetapan Kawasan Hutan, BIG 2024)"),
    ("gambut_big",        "landform", "Peat land & depth class (Peta Lahan Gambut, BIG)"),
    ("khg_big",           None,       "Peat hydrological unit (KHG, BIG - partial national coverage)"),
    ("feg_big",           None,       "Peat ecosystem function (FEG 1:50k, BIG - partial coverage)"),
    ("nsdh_pl_big",       None,       "Land cover (NSDH, BIG 2024)"),
    ("pelepasan_kh_big",  None,       "Forest release (Pelepasan Kawasan Hutan, BIG 2024)"),
    ("pptpkh",            None,       "Forest-area land-tenure settlement (PPTPKH Rev. IV)"),
    ("pphd_big",          None,       "Social forestry - Hutan Desa (BIG 2024)"),
    ("pphtr_big",         None,       "Social forestry - HTR (BIG 2024)"),
    ("rktn",              None,       "National forestry plan (RKTN 2026)"),
    ("renja_folu",        None,       "FOLU Net Sink 2030 work plan"),
    ("rawan_karhutla_big", None,      "Fire-prone area (BIG)"),
    ("lahan_kritis_big",  None,       "Land criticality (Lahan Kritis 1:50k, BIG)"),
    ("satwa",             None,       "Protected wildlife distribution (Kemenhut)"),
]

# newest themes that are view-only on the Kemenhut server (no vector query)
VIEW_ONLY = ["kawasan_hutan", "pippib", "pbph", "pl2025", "pl2024", "piaps", "pphkm", "defor_2425", "karhutla_2025"]

EQUAL_AREA_EPSG = 32749   # UTM zone 49S - equal-distance metric CRS for the AOI longitude band


# --------------------------------------------------------------------- helpers
def load_aoi(cat):
    """Rectangular AOI as a one-row GeoDataFrame (EPSG:4326)."""
    return gpd.GeoDataFrame.from_features(gs.aoi_geojson(cat)["features"], crs=4326)


def overlay_area(layer_gdf, boundary, field):
    """Clip to the AOI and return area (ha) per category value of `field`."""
    bound_union = unary_union(boundary.geometry.values)
    layer_gdf = layer_gdf[layer_gdf.geometry.notna()].copy()
    layer_gdf["geometry"] = layer_gdf.geometry.buffer(0)
    clipped = gpd.overlay(layer_gdf, gpd.GeoDataFrame(geometry=[bound_union], crs=4326), how="intersection")
    if clipped.empty:
        return clipped, {}
    clipped["area_ha"] = clipped.to_crs(EQUAL_AREA_EPSG).area / 10_000.0
    if field and field in clipped.columns:
        grp = clipped[field].fillna("(blank)").astype(str).str.strip()
    else:
        grp = pd.Series("(all features)", index=clipped.index)
    summary = clipped.groupby(grp)["area_ha"].sum().sort_values(ascending=False).round(1).to_dict()
    return clipped, summary


# --------------------------------------------------------------------- main
def main():
    cat = gs.load_catalogue()
    layers = gs.by_id(cat)
    boundary = load_aoi(cat)
    bbox = gs.aoi_bbox(cat)
    total_ha = boundary.to_crs(EQUAL_AREA_EPSG).area.sum() / 10_000.0
    print(f"AOI area: {total_ha:,.1f} ha\n")

    summary_rows = []
    md = ["# Legal & Land Context Overlay - Area of Interest\n",
          f"**AOI:** rectangle {', '.join(f'{v:g}' for v in bbox)} (EPSG:4326)  ",
          f"**AOI area:** {total_ha:,.1f} ha  ",
          f"**Generated:** {dt.date.today().isoformat()} from Kemenhut Geoportal Planologi and BIG Satu Peta\n"]
    no_overlap = []

    for lid, field, label in SERVICES:
        lyr = layers[lid]
        print(f"-> {label}  [{lid} @ {lyr['source_label']}]")
        try:
            feats = [{"type": "Feature", "properties": gs.clean_properties(f.get("properties"), lyr),
                      "geometry": f["geometry"]} for f in gs.query_features(lyr, bbox) if f.get("geometry")]
        except Exception as exc:  # noqa: BLE001
            print(f"   error: {exc}")
            no_overlap.append(f"{label} - *server error, not measured*")
            continue
        if not feats:
            print("   no intersecting features"); no_overlap.append(label); continue
        fld = gs.pick_field(feats, field or lyr.get("field"))
        gdf = gpd.GeoDataFrame.from_features(feats, crs=4326)
        clipped, summary = overlay_area(gdf, boundary, fld)
        if clipped.empty:
            print("   no overlap after clip"); no_overlap.append(label); continue
        clipped.to_file(os.path.join(OUTDIR, f"{lid}.geojson"), driver="GeoJSON")

        md.append(f"\n## {label}\n")
        md.append(f"*Source: {lyr['source_label']} - `{lyr['service']}`"
                  + (f" layer {lyr['layer']}" if lyr.get('layer') else "") + (f", classified by `{fld}`" if fld else "") + "*\n")
        md.append("| Category | Area (ha) | % of AOI |")
        md.append("|---|---:|---:|")
        for catv, ha in summary.items():
            pct = 100 * ha / total_ha
            md.append(f"| {catv} | {ha:,.1f} | {pct:.1f}% |")
            summary_rows.append({"theme": label, "source": lyr["source_label"], "field": fld or "",
                                 "category": catv, "area_ha": round(ha, 1), "pct": round(pct, 1)})
        print(f"   {len(summary)} categories, saved {lid}.geojson")

    if no_overlap:
        md.append("\n## Layers with no features inside the AOI\n")
        md.extend(f"- {x}" for x in no_overlap)
    md.append("\n## View-only layers (not measurable by query)\n")
    md.append("The Kemenhut server publishes these newest layers as map images only. "
              "Check them visually in `overlay_viewer.html`:\n")
    md.extend(f"- {layers[v]['name']} (`{layers[v]['service']}`)" for v in VIEW_ONLY if v in layers)

    with open(os.path.join(OUTDIR, "legal_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["theme", "source", "field", "category", "area_ha", "pct"])
        w.writeheader(); w.writerows(summary_rows)
    with open(os.path.join(OUTDIR, "legal_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    print(f"\nDone. Outputs in {OUTDIR}")


if __name__ == "__main__":
    main()
