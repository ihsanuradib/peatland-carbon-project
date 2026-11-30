window.FEAS = {
 "aoi_ha": 368777.97124986665,
 "aoi_bbox": [
  113.65,
  -3.3,
  114.15,
  -2.7
 ],
 "landcover_ha": {
  "Forest": 94499.8521921792,
  "Shrub and open swamp": 155516.4395437994,
  "Plantation": 78495.51497253336,
  "Agriculture": 34274.818908152236,
  "Water and settlement": 5991.345633202407
 },
 "peat_ha": 245305.02440303474,
 "peat_depth_ha": {
  "1-2 m": 13772.968307758114,
  "2-3 m": 58513.48404950383,
  "3-5 m": 152869.6893783614,
  "5-7 m": 6861.755711201294
 },
 "peat_no_depth_ha": 13288.852213738386,
 "deep_peat_ha": 159730.58972900474,
 "peat_carbon_MtC": {
  "0.08": 327.83698174642007,
  "0.1": 409.79622718302505,
  "0.12": 491.75547261963004
 },
 "zones_ha": {
  "rewet": 113958.98393331017,
  "farmed": 57842.68594495183,
  "protect": 73272.91300668538
 },
 "zone_labels": {
  "rewet": "Rewet and revegetate (shrub / open peat)",
  "farmed": "Farmed peat (plantation / agriculture)",
  "protect": "Protect forest on peat"
 },
 "zone_overlap_ha": {
  "rewet": {
   "estate": 104200.8265566013,
   "pptpkh": 1224.7807348989486,
   "very_high_fire": 50100.28019382948
  },
  "farmed": {
   "estate": 50190.90979246041,
   "pptpkh": 35470.959875504646,
   "very_high_fire": 36995.87258288207
  },
  "protect": {
   "estate": 66925.65021284798,
   "pptpkh": 185.94520249534952,
   "very_high_fire": 18791.782429193863
  }
 },
 "forest_on_mineral_ha": 21226.939185493815,
 "funnel": [
  {
   "step": "Area of Interest",
   "ha": 368777.97124986665,
   "rule": "Rectangular study box"
  },
  {
   "step": "Peat",
   "ha": 245305.02440303474,
   "rule": "Peat map, any depth"
  },
  {
   "step": "Drained shrub and open peat",
   "ha": 113958.98393331017,
   "rule": "Shrub, swamp or grass on peat; forest and farmed peat set aside"
  },
  {
   "step": "Inside the designated forest estate",
   "ha": 104200.8265566013,
   "rule": "Single state landholder; permit route exists"
  },
  {
   "step": "Outside released land",
   "ha": 104007.47619650801,
   "rule": "Released land is non-forest (APL)"
  },
  {
   "step": "Outside tenure settlement (PPTPKH)",
   "ha": 104005.6553643406,
   "rule": "Land being allocated to communities is left out"
  }
 ],
 "eligible_ha": 104005.6553643406,
 "excluded_rewet_ha": 9953.328637248715,
 "eligible_depth_ha": {
  "1-2 m": 1594.187153096808,
  "2-3 m": 27476.7759529137,
  "3-5 m": 74806.20755741688,
  "5-7 m": 0.0,
  "No depth class": 128.94362775436406
 },
 "eligible_fire_ha": {
  "Moderate": 0.30019701919937686,
  "High": 61715.7001332127,
  "Very high": 42288.84599533946
 },
 "eligible_overlap_ha": {
  "folu": 77817.59219404802,
  "social_forestry": 3235.7352066497,
  "national_park": 2509.2965166144354,
  "deep_peat": 74806.20755741688,
  "habitat": 4482.427892958681,
  "very_high_fire": 42288.84599533946
 },
 "eligible_patches": {
  "count": 50,
  "largest_ha": 78303.6342119904,
  "ha_in_patches_over_1000": 100921.34181200943,
  "ha_in_patches_over_10000": 88471.07958598757
 },
 "eligible_within_1km_of_farmland_ha": 21360.514332458584,
 "status_ha": {
  "estate": 275320.17744939914,
  "released": 45042.80761853622,
  "pptpkh": 47206.05709571811,
  "social_forestry": 17001.610016043083,
  "national_park": 13203.249116683523,
  "folu": 209670.38249504747
 },
 "status_labels": {
  "estate": "Designated forest estate",
  "released": "Released from forest estate",
  "pptpkh": "Tenure settlement (PPTPKH)",
  "social_forestry": "Social forestry permits",
  "national_park": "National park zones",
  "folu": "FOLU Net Sink 2030 plan"
 },
 "fire_ha": {
  "Moderate": 12113.065073589265,
  "High": 250623.75626933403,
  "Very high": 106039.4625354941
 },
 "folu_ro_ha": {
  "RO 12": 1589.4013300123927,
  "RO 9": 22398.495498394564,
  "RO 8": 22398.495498394564,
  "RO 10": 151480.09191403657,
  "RO 2": 28904.12362834266,
  "RO 7": 11096.391439316169,
  "RO 1": 330.32595826069644,
  "RO 11": 29180.79406936983
 },
 "folu_ro_eligible_ha": {
  "RO 12": 0.0,
  "RO 9": 6.104520511804146,
  "RO 8": 6.104520511804146,
  "RO 10": 77758.83722978832,
  "RO 2": 52.867325045281355,
  "RO 7": 0.02478903156456589,
  "RO 1": 0.008458690321301858,
  "RO 11": 52.605318070809616
 },
 "species": [
  {
   "local": "Bangau Storm",
   "name": "Storm's stork",
   "latin": "Ciconia stormi",
   "iucn": "Endangered",
   "ha": 46332.57309927228,
   "eligible_ha": 4088.84380123133
  },
  {
   "local": "Bekantan",
   "name": "Proboscis monkey",
   "latin": "Nasalis larvatus",
   "iucn": "Endangered",
   "ha": 4769.86175352848,
   "eligible_ha": 153.17674734654284
  },
  {
   "local": "Cica Daun Besar",
   "name": "Greater green leafbird",
   "latin": "Chloropsis sonnerati",
   "iucn": "Endangered",
   "ha": 44851.2607276882,
   "eligible_ha": 3866.8160545111277
  },
  {
   "local": "Macan Dahan",
   "name": "Sunda clouded leopard",
   "latin": "Neofelis diardi",
   "iucn": "Vulnerable",
   "ha": 1860.0034218062058,
   "eligible_ha": 57.6079793698272
  },
  {
   "local": "Orangutan Kalimantan",
   "name": "Bornean orangutan",
   "latin": "Pongo pygmaeus",
   "iucn": "Critically Endangered",
   "ha": 47014.110734866925,
   "eligible_ha": 4479.514567841782
  },
  {
   "local": "Owa Jenggot Putih",
   "name": "Bornean white-bearded gibbon",
   "latin": "Hylobates albibarbis",
   "iucn": "Endangered",
   "ha": 43981.316040530706,
   "eligible_ha": 3343.7482120989425
  },
  {
   "local": "Rangkong Gading",
   "name": "Helmeted hornbill",
   "latin": "Rhinoplax vigil",
   "iucn": "Critically Endangered",
   "ha": 7468.280012209909,
   "eligible_ha": 2.9290519866998648
  }
 ],
 "critical_land_ha": {
  "Agak Kritis": 12580.060509718001,
  "Kritis": 231.37162065124247,
  "Potensial Kritis": 233312.12165426873,
  "Tidak Kritis": 122654.30294691505
 },
 "nsdh_change_ha": {
  "4000->4000": 256176.9316897512,
  "20041->4000": 25.878495524750008,
  "20041->20041": 241.7509927934837,
  "20051->4000": 17982.694666579322,
  "20051->20051": 34728.726114519326
 },
 "drainage": {
  "km_by_type": {
   "canal": 144.47195835148875,
   "ditch": 6074.645095102651,
   "drain": 21.8221677683526
  },
  "km_by_zone": {
   "rewet": {
    "canal": 21.577185235404922,
    "ditch": 508.9674370847054,
    "drain": 3.6562184083640603
   },
   "farmed": {
    "canal": 22.727482228695173,
    "ditch": 2774.3877404492473,
    "drain": 0.0
   },
   "protect": {
    "canal": 7.855257979318869,
    "ditch": 141.4538884032751,
    "drain": 0.0
   },
   "eligible": {
    "canal": 20.399682298008166,
    "ditch": 339.13265027007424,
    "drain": 3.6562184083640603
   }
  },
  "eligible_km": 363.18855097644644,
  "eligible_density_m_per_ha": 3.4920077153897666,
  "eligible_share_within_m": {
   "500": 0.2190128047484511,
   "1000": 0.37508191231788734
  },
  "blocks_indicative": [
   726,
   1453
  ],
  "block_spacing_m": [
   250,
   500
  ],
  "fetched": "2026-11-30"
 },
 "ef_tco2e_ha_yr": {
  "baseline": {
   "CO2 from peat oxidation": 19.433333333333334,
   "Dissolved organic carbon": 3.0066666666666664,
   "CH4 from drained land": 0.13720000000000002,
   "CH4 from ditches": 1.26504
  },
  "project": {
   "CO2 from peat oxidation": 0.0,
   "Dissolved organic carbon": 1.8699999999999999,
   "CH4 from rewetted land": 1.5306666666666666
  }
 },
 "ef_totals": {
  "baseline": 23.84224,
  "project": 3.4006666666666665,
  "net": 20.441573333333334
 },
 "gwp_ch4": 28,
 "scenarios": {
  "Low": {
   "effectiveness": 0.4,
   "leakage": 0.1,
   "buffer": 0.3,
   "credits_tco2e_yr": 535761.8862653135,
   "credits_30yr": 14733451.872296121
  },
  "Central": {
   "effectiveness": 0.6,
   "leakage": 0.05,
   "buffer": 0.2,
   "credits_tco2e_yr": 969473.8894324722,
   "credits_30yr": 26660531.959392983
  },
  "High": {
   "effectiveness": 0.8,
   "leakage": 0.0,
   "buffer": 0.15,
   "credits_tco2e_yr": 1445706.677223862,
   "credits_30yr": 39756933.623656206
  }
 },
 "ramp": [
  0.1,
  0.3,
  0.5,
  0.7,
  0.9,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0,
  1.0
 ],
 "crediting_years": 30,
 "ramp_up_years": 5,
 "sampling": {
  "allocation": {
   "Forest": 30,
   "Shrub and open swamp": 23,
   "Plantation": 10,
   "Agriculture": 4
  },
  "plots": 67,
  "transects": 24,
  "dipwells": 120,
  "dipwell_offsets_m": [
   25,
   50,
   100,
   200,
   400
  ]
 }
};
