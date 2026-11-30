/*
 * Layer catalogue - single source of truth for overlay_viewer.html,
 * scripts/05_download_sigap_layers.py and scripts/02_sigap_legal_overlay.py.
 *
 * The old KLHK SIGAP server (geoportal.menlhk.go.id) was retired with the whole
 * menlhk.go.id domain after the ministry split. Layers now come from:
 *   - kemenhut : Kementerian Kehutanan, Geoportal Planologi (folder Peta_Interaktif_2026).
 *                Newest data, but most services are view-only (query disabled).
 *   - big      : Badan Informasi Geospasial, Satu Peta (PUBLIK). Data 08-2024, queryable.
 *
 * Keep the part between the first "{" and the last "}" strict JSON:
 * the Python scripts parse it with json.loads().
 *
 * aoi.bbox  [minx, miny, maxx, maxy] in EPSG:4326 - the rectangular Area of Interest
 *           used by the viewer, the scripts and the GEE classification.
 *
 * Fields per layer:
 *   id      unique key: cache file name (data/sigap/<id>.js) and DOM id. [a-z0-9_] only.
 *   service path under the source base URL, without "/MapServer".
 *   layer   sub-layer id inside the MapServer (null = draw all sub-layers).
 *   query   true if the server answers /query WITH geometry, so the layer can be cached.
 *           Some Kemenhut services answer /query but withhold geometry (attributes only);
 *           those are marked false and are shown live only.
 *   field   attribute used to classify areas (optional; auto-detected when omitted,
 *           "-" = do not classify).
 *   hide    attributes dropped from the cache and from popups (place / admin names),
 *           on top of the global rule in hiddenField() / HIDDEN_FIELD_RE.
 */
window.LAYER_CATALOGUE = {
 "aoi": {"name": "Area of Interest", "bbox": [113.65, -3.30, 114.15, -2.70]},
 "sources": {
  "kemenhut": {"label": "Kemenhut Geoportal Planologi", "base": "https://geoportal.planologi.kehutanan.go.id/server/rest/services"},
  "big":      {"label": "BIG Satu Peta", "base": "https://kspservices.big.go.id/satupeta/rest/services/PUBLIK"}
 },
 "groups": [
  {"group": "Forest area & legal", "layers": [
   {"id": "kawasan_hutan", "name": "Kawasan Hutan - forest function (Jun 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/KWSHUTAN_AR_250K", "layer": 0, "query": false},
   {"id": "penetapan_kh_big", "name": "Designated forest estate / Penetapan KH (BIG 2024)", "src": "big", "service": "KEHUTANAN", "layer": 0, "query": true, "field": "-", "hide": ["nkws", "fungsitap"]},
   {"id": "pelepasan_kh", "name": "Pelepasan Kawasan Hutan", "src": "kemenhut", "service": "Peta_Interaktif_2026/PLSKWSHUTAN_AR_50K", "layer": 0, "query": false},
   {"id": "pelepasan_kh_big", "name": "Pelepasan Kawasan Hutan (BIG 2024)", "src": "big", "service": "KEHUTANAN", "layer": 7, "query": true, "field": "-"},
   {"id": "pptpkh", "name": "PPTPKH Revisi IV - forest-area tenure settlement", "src": "kemenhut", "service": "PPTPKH_AR_250K_REV_IV", "layer": 0, "query": true, "field": "kriteria"},
   {"id": "ppkh", "name": "Persetujuan Penggunaan Kawasan Hutan (Jan 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PPKH_AR_50K_012026", "layer": null, "query": false},
   {"id": "pbph", "name": "PBPH - forest utilisation permits (May 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PBPH_AR_50K", "layer": 0, "query": false},
   {"id": "paph", "name": "Arahan Pemanfaatan Hutan / PAPH (Aug 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PAPH_AR_250K", "layer": 0, "query": false},
   {"id": "khdtk", "name": "KHDTK - special-purpose forest (Nov 2024)", "src": "kemenhut", "service": "Peta_Interaktif_2026/KHDTK_AR_50K", "layer": 0, "query": false},
   {"id": "khkp", "name": "Kawasan Hutan untuk Ketahanan Pangan", "src": "kemenhut", "service": "Peta_Interaktif_2026/KHKP_AR_50K", "layer": 0, "query": false},
   {"id": "kphp_kphl", "name": "KPHP / KPHL (Jun 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/KPHP_KPHL", "layer": 0, "query": false},
   {"id": "kphk", "name": "KPHK - conservation units (Oct 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/KPHK_AR_250K", "layer": 0, "query": false},
   {"id": "rktn", "name": "RKTN - national forestry plan 2026", "src": "kemenhut", "service": "Peta_Interaktif_2026/RKTN_AR_250K", "layer": 0, "query": false}
  ]},
  {"group": "Social forestry", "layers": [
   {"id": "piaps", "name": "PIAPS Revisi X", "src": "kemenhut", "service": "Peta_Interaktif_2026/PIAPS_AR_250K", "layer": 0, "query": false},
   {"id": "pphd", "name": "Hutan Desa (Aug 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PPHD_AR_50K", "layer": 0, "query": false},
   {"id": "pphd_big", "name": "Hutan Desa (BIG 2024)", "src": "big", "service": "KEHUTANAN", "layer": 13, "query": true, "field": "skema", "hide": ["namobj", "hd_id"]},
   {"id": "pphkm", "name": "Hutan Kemasyarakatan / HKm (Aug 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PPHKm_AR_50K", "layer": 0, "query": false},
   {"id": "pphtr", "name": "Hutan Tanaman Rakyat / HTR (Aug 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PPHTR_AR_50K", "layer": 0, "query": false},
   {"id": "pphtr_big", "name": "Hutan Tanaman Rakyat / HTR (BIG 2024)", "src": "big", "service": "KEHUTANAN", "layer": 2, "query": true, "field": "-", "hide": ["namobj"]},
   {"id": "pkk", "name": "Kemitraan Kehutanan (Aug 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/PKK_AR_50K", "layer": 0, "query": false},
   {"id": "hutan_adat", "name": "Hutan Adat (Jan 2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/HUTAN_ADAT_AR_50K", "layer": 0, "query": false}
  ]},
  {"group": "Peat (gambut)", "layers": [
   {"id": "gambut_big", "name": "Peta Lahan Gambut - peat depth class (BIG)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 6, "query": true, "field": "landform", "hide": ["wadmpu"]},
   {"id": "khg_big", "name": "Kesatuan Hidrologis Gambut / KHG (BIG, partial coverage)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 37, "query": true, "field": "-", "hide": ["kode_khg"]},
   {"id": "feg_big", "name": "Fungsi Ekosistem Gambut 1:50k (BIG, partial coverage)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 48, "query": true}
  ]},
  {"group": "Land cover & forest", "layers": [
   {"id": "pl2025", "name": "Penutupan Lahan 2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/PL_AR_250K", "layer": 0, "query": false},
   {"id": "pl2024", "name": "Penutupan Lahan 2024", "src": "kemenhut", "service": "Peta_Interaktif_2026/PL2024_AR_50K", "layer": 0, "query": false},
   {"id": "nsdh", "name": "NSDH - forest resource change 2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/NSDH_AR_250K", "layer": 0, "query": false},
   {"id": "nsdh_pl_big", "name": "NSDH land-cover change (BIG 2024)", "src": "big", "service": "KEHUTANAN", "layer": 6, "query": true, "field": "id_pl_perubahan"},
   {"id": "penutup_lahan_big", "name": "Penutup Lahan RBI 1:50k (BIG)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 0, "query": true, "field": "REMARK", "hide": ["NAMOBJ", "METADATA"]}
  ]},
  {"group": "Deforestation & reforestation", "layers": [
   {"id": "defor_2425", "name": "Deforestasi 2024-2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/DEFORESTASI_2024_2025_AR_50K", "layer": 0, "query": false},
   {"id": "defor_2324", "name": "Deforestasi 2023-2024", "src": "kemenhut", "service": "Deforestasi/DEFORESTASI_2023_2024_AR_250K", "layer": 0, "query": true},
   {"id": "defor_2223", "name": "Deforestasi 2022-2023", "src": "kemenhut", "service": "Deforestasi/DEFORESTASI_2022_2023_AR_250K", "layer": 0, "query": true},
   {"id": "defor_2122", "name": "Deforestasi 2021-2022", "src": "kemenhut", "service": "DEFORESTASI_2021_2022_AR_250K", "layer": 0, "query": true},
   {"id": "defor_2021", "name": "Deforestasi 2020-2021", "src": "kemenhut", "service": "Deforestasi/DEFORESTASI_2020_2021_AR_250K", "layer": 0, "query": true},
   {"id": "refor_2425", "name": "Reforestasi 2024-2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/REFORESTASI_2024_2025_AR_50K", "layer": 0, "query": false},
   {"id": "refor_2324", "name": "Reforestasi 2023-2024", "src": "kemenhut", "service": "Peta_Interaktif_2026/REFORESTASI_2023_2024_AR_250K", "layer": 0, "query": true}
  ]},
  {"group": "Fire & hotspots", "layers": [
   {"id": "karhutla_now", "name": "Burned area - current period (2026)", "src": "kemenhut", "service": "Peta_Interaktif_2026/Areal_Kebakaran_Hutan_dan_Lahan_Periode_Berjalan", "layer": 0, "query": false},
   {"id": "karhutla_2025", "name": "Burned area 2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/Areal_Kebakaran_Hutan_dan_Lahan_2025", "layer": 0, "query": false},
   {"id": "hotspot_2025", "name": "Hotspots Jan-Dec 2025", "src": "kemenhut", "service": "Peta_Interaktif_2026/SEBARAN_HOTSPOT_JANUARI_DESEMBER_2025_PNT_250K", "layer": 0, "query": false},
   {"id": "hotspot_kh_2026", "name": "Hotspots in forest area Jan-Jun 2026", "src": "kemenhut", "service": "Peta_Interaktif_2026/SEBARAN_HOTSPOT_KAWASAN_HUTAN_BULANAN", "layer": 0, "query": false},
   {"id": "rawan_karhutla", "name": "Fire-prone area (Kemenhut)", "src": "kemenhut", "service": "Peta_Interaktif_2026/RAWAN_KARHUTLA_AR_250K", "layer": 0, "query": false},
   {"id": "rawan_karhutla_big", "name": "Fire-prone area (BIG)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 47, "query": true, "field": "kelas"}
  ]},
  {"group": "Moratorium (PIPPIB)", "layers": [
   {"id": "pippib", "name": "PIPPIB 2026 Periode I", "src": "kemenhut", "service": "Peta_Interaktif_2026/PIPPIB_AR_250K", "layer": 0, "query": false}
  ]},
  {"group": "Climate / FOLU", "layers": [
   {"id": "renja_folu", "name": "Renja FOLU Net Sink 2030", "src": "kemenhut", "service": "Peta_Interaktif_2026/RENJA_FOLU_2030_AR_250K_051224", "layer": 0, "query": true, "field": "RO", "hide": ["REMARK"]}
  ]},
  {"group": "Land, watershed & biodiversity", "layers": [
   {"id": "lahan_kritis", "name": "Lahan Kritis (Kemenhut)", "src": "kemenhut", "service": "Peta_Interaktif_2026/LAHAN_KRITIS_AR_50K", "layer": 0, "query": false},
   {"id": "lahan_kritis_big", "name": "Lahan Kritis 1:50k (BIG)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 49, "query": true, "field": "kritis"},
   {"id": "rawan_erosi", "name": "Rawan Erosi 1:50k (Kemenhut)", "src": "kemenhut", "service": "Peta_Interaktif_2026/Rawan_Erosi_Skala_1_50_000", "layer": 0, "query": false},
   {"id": "rawan_erosi_big", "name": "Rawan Erosi (BIG)", "src": "big", "service": "KEHUTANAN", "layer": 14, "query": true, "field": "klas_erosi"},
   {"id": "rawan_limpasan", "name": "Rawan Limpasan (runoff-prone)", "src": "kemenhut", "service": "Peta_Interaktif_2026/RAWAN_LIMPASAN_AR_50K", "layer": 0, "query": false},
   {"id": "das", "name": "Daerah Aliran Sungai / DAS (Mar 2025)", "src": "kemenhut", "service": "Peta_Interaktif_2026/DAS_AR_50K", "layer": 0, "query": false},
   {"id": "klasifikasi_das", "name": "Klasifikasi DAS", "src": "kemenhut", "service": "Peta_Interaktif_2026/KLASIFIKASI_DAS_AR_50K", "layer": 0, "query": false},
   {"id": "zona_tn", "name": "National park zoning", "src": "kemenhut", "service": "Peta_Interaktif_2026/ZONA_TN_AR_50K", "layer": 0, "query": false},
   {"id": "blok_kk", "name": "Conservation area blocks", "src": "kemenhut", "service": "Peta_Interaktif_2026/BLOK_KK_AR_50K", "layer": 0, "query": false},
   {"id": "zonasi_konservasi_big", "name": "Conservation area zoning (BIG)", "src": "big", "service": "SUMBER_DAYA_ALAM_DAN_LINGKUNGAN", "layer": 33, "query": true, "field": "remark", "hide": ["nkws", "nupt", "catatan"]},
   {"id": "satwa", "name": "Protected wildlife distribution", "src": "kemenhut", "service": "Peta_Interaktif_2026/SATWA_DILINDUNGI_AR_250K", "layer": 0, "query": true, "field": "NAMSAT", "hide": ["LOKASI", "KANTONG", "KORIDOR"]}
  ]}
 ]
};
