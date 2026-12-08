# Tropical Peatland Carbon Project

A desk-based **feasibility assessment** of a drained **tropical peat landscape** in Indonesia as a
carbon project. It assesses whether the site is suitable, which Verra project type fits it (peat
rewetting with revegetation: WRC Restoring Wetland Ecosystems combined with ARR), how many credits it
could generate, which risks decide them and how they would be measured. The assessment is published
as an interactive page in English and Indonesian that walks through the GIS analysis, with the full
feasibility report on a separate technical page.

Created by M Ihsanur Adib.

**Live page:** https://ihsanuradib.github.io/peatland-carbon-project/ (Indonesian: `index-id.html`, full report: `technical.html`)

> Independent study, not a registered Verra project. The Area of Interest is an illustrative rectangular study box, not a project boundary.

## Key findings

| | |
|---|---|
| Peat in the study area | ≈ 245,300 ha (67%), 159,700 ha of it ≥ 3 m deep |
| Eligible rewetting area | ≈ 104,000 ha of drained shrub peat inside the forest estate |
| Net emission reduction | 20.4 t CO₂e/ha/yr (IPCC 2013 Wetlands Supplement, Tier 1) |
| Indicative credits | 0.54 to 1.45 Mt CO₂e/yr (central 0.97) after leakage and buffer |
| Key risks | Additionality (75% of the eligible land in FOLU Net Sink 2030 plan RO 10, peat restoration), fire, drainage evidence |
| Field design | 67 biomass plots, 24 dipwell transects (120 dipwells), located and exported |

## What the technical report contains

1. Executive summary and feasibility conclusion
2. Project type: each zone matched to a Verra activity and methodology
3. Feasibility scorecard: 11 criteria rated Strength / Needs work / Key risk / Not assessed
4. Spatial analysis: the seven overlay analyses behind the assessment
5. Carbon at stake (peat depth and stock)
6. Drivers of emissions (land cover, drainage network, fire)
7. Eligibility screen (funnel from the study area to the creditable land)
8. Land status and permits
9. Carbon accounting, with a scenario calculator
10. Additionality, permanence, leakage and risk register
11. Biodiversity co-benefits
12. MRV design (plot and dipwell network, monitoring plan)
13. Conclusion and next steps (GIS work plan, FPIC, financial model)
14. Methods: scope, methodology screening, assumptions, data and references

Every number on the page is read from `data/dashboard/summary.js`, so the page always matches the
latest analysis run. The page can be printed or saved as PDF from the browser.

## Area of Interest

One rectangle, defined once in `data/layers.js` (`aoi.bbox`) and shared by the report, the viewer,
the Python scripts and the GEE classifier:

| Property | Value |
|---|---|
| Extent | 0.5° × 0.6° rectangle (EPSG:4326) |
| Gross area | ≈ 368,800 ha (equal-area, WGS84) |
| Landscape | drained, fire-prone lowland tropical peat |

Place and administrative names and decree numbers are stripped from all cached data, popups and
outputs (`HIDDEN_FIELD_RE` in `scripts/geoservices.py`, mirrored in `overlay_viewer.html`). The OSM
drainage download keeps only the waterway type.

## Repository layout

```
Carbon Project/
├── index.html                         # GIS analysis page, English (GitHub Pages landing page)
├── index-id.html                      # GIS analysis page, Indonesian
├── technical.html                     # the full feasibility report
├── overlay_viewer.html                # interactive Leaflet map: 55 Kemenhut + BIG layers, clipped to the AOI
├── data/
│   ├── layers.js                      # layer catalogue + AOI, shared by the viewer and the scripts
│   ├── sigap/                         # layer cache written by 05_download_sigap_layers.py
│   ├── osm/drainage.geojson           # canals, drains, ditches written by 06_download_osm_drainage.py
│   └── dashboard/                     # summary.js + geo.js written by 07_feasibility_analysis.py
├── gee/
│   └── 01_landcover_classification_multiyear.js  # reusable KLHK classifier (2015 & 2025)
├── scripts/
│   ├── geoservices.py                 # shared catalogue + ArcGIS REST helpers
│   ├── 02_sigap_legal_overlay.py      # AOI × Kemenhut / BIG services → legal context
│   ├── 03_change_matrix.py            # 2015→2025 transition matrix + heatmap
│   ├── 04_sampling_design.py          # IPCC Cochran/Neyman sample size  (runs standalone)
│   ├── 05_download_sigap_layers.py    # caches the queryable layers for the viewer and the analysis
│   ├── 06_download_osm_drainage.py    # OpenStreetMap drainage network via Overpass
│   ├── 07_feasibility_analysis.py     # overlays, eligibility, drainage, emissions, plot + dipwell network
│   └── requirements.txt
├── outputs/sampling/                  # sampling design, plots.csv, dipwells.csv, mrv_network.geojson
├── cache_sigap_layers.bat             # double-click wrapper for 05 (Windows)
├── publish_to_github.bat              # commit + push helper
└── Rest API Sigap KLHK.txt            # legacy service list of the retired SIGAP host (reference only)
```

The `sigap` in folder and script names is historical: the project started on the KLHK SIGAP
geoportal, which was retired with the whole `menlhk.go.id` domain after the ministry split.

## Interactive overlay viewer

Open **`overlay_viewer.html`** in a browser. It lets you toggle **55 layers in 9 themes** (forest
area & legal, social forestry, peat, land cover, deforestation/reforestation, fire & hotspots,
moratorium, climate/FOLU, land/watershed/biodiversity) from the **Kemenhut Geoportal Planologi**
(`Peta_Interaktif_2026`) and **BIG Satu Peta**, **clip every layer to the AOI**, **click a feature
to identify** its attributes, and adjust opacity/basemap.

Layers come in two kinds:

- **Cached** (number badge). Layers whose server answers vector queries. Double-click
  **`cache_sigap_layers.bat`**, or run `python scripts/05_download_sigap_layers.py`. They then load
  instantly as clipped vectors, coloured by category with the area (ha) inside the AOI in the legend.
- **Live** (amber tag). Most of the newest Kemenhut 2026 layers are view-only: the server refuses
  vector queries, so the viewer draws them straight from the server as map images.

## Run order

```bash
pip install -r scripts/requirements.txt
python scripts/04_sampling_design.py          # plot allocation (pure Python)
python scripts/05_download_sigap_layers.py    # national map layers, clipped to the AOI (internet)
python scripts/06_download_osm_drainage.py    # OSM drainage network (internet)
python scripts/07_feasibility_analysis.py     # every number and map layer in the report (~25 min)
```

Then open `index.html`. The GEE classifier (`gee/01_landcover_classification_multiyear.js`) and
`scripts/03_change_matrix.py` are the 2015→2025 satellite change analysis planned for the next
phase. `scripts/02_sigap_legal_overlay.py` is an earlier live-query version of the legal overlay.

## Methodology summary

The core activity is **peat rewetting (WRC)** on about 104,000 ha of drained shrub peat, accounted
with the peat modules of **VM0007 REDD-MF**, plus revegetation under **VM0047**. A REDD component
under **VM0048** adds little, because the official deforestation maps show no deforestation in the
area for 2020-2024. **VM0036 does not apply** (temperate peatlands only). With IPCC Tier 1 factors
the indicative volume is 0.5 to 1.4 Mt CO₂e of credits per year. Full reasoning in the report.

## Data

BIG Satu Peta (PUBLIK); Kementerian Kehutanan, Geoportal Planologi; drainage network
© OpenStreetMap contributors, ODbL 1.0. Report basemaps © Esri.

## Publishing to GitHub Pages

First time:

```bash
cd "Carbon Project"
git init -b main
git add . && git commit -m "Tropical peatland carbon project"
git remote add origin https://github.com/ihsanuradib/peatland-carbon-project.git
git push -u origin main
# then: GitHub repo → Settings → Pages → Source: main / root
```

After that, `publish_to_github.bat` commits and pushes updates.

---
*M Ihsanur Adib · Personal carbon project · [github.com/ihsanuradib](https://github.com/ihsanuradib)*
