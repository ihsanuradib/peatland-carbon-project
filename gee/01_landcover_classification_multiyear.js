/**************************************************************************************
 *  TROPICAL PEATLAND CARBON PROJECT - MULTI-YEAR LAND COVER CLASSIFICATION
 *  Reusable Google Earth Engine (JavaScript) classifier
 *
 *  Purpose : Apply ONE base classification model to MULTIPLE years (e.g. 2015 & 2025)
 *            following the Indonesian national land-cover standard (KLHK / BIG, SNI 7645).
 *  Author  : M Ihsanur Adib  (github.com/ihsanuradib)
 *  Source  : Generalised from
 *            https://code.earthengine.google.com/?scriptPath=users/ihsanuradib1/project:Landcover
 *
 *  How it works
 *  ------------
 *  The whole pipeline is wrapped in a single function `classifyYear(year, sensor)`.
 *  Train the Random Forest ONCE on a reference year, then call the function for any
 *  target year - the same model + same feature stack is applied consistently, which is
 *  exactly what a temporal land-cover change analysis requires (comparable maps).
 *
 *  WORKFLOW
 *    1.  The Area of Interest is a rectangle (same bbox as aoi.bbox in data/layers.js),
 *        so no boundary asset upload is needed.
 *    2.  Provide training polygons/points labelled with the KLHK class codes (see CLASSES).
 *    3.  Build a cloud-masked, median annual surface-reflectance composite per year.
 *    4.  Stack spectral bands + indices (NDVI, NDWI, NDMI, SAVI, BSI) + SRTM terrain.
 *    5.  Train Random Forest on the reference year; apply to every requested year.
 *    6.  Export classified rasters (for the change matrix) + per-class area tables.
 *
 *  Fill the training-data block marked  >>> EDIT <<<  before running.
 **************************************************************************************/

/* ============================ 0. USER CONFIGURATION ============================== */

// (1) Area of Interest - rectangle [minLon, minLat, maxLon, maxLat], identical to
//     aoi.bbox in data/layers.js. Change both together if you move the study area.
var AOI = ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle([113.65, -3.30, 114.15, -2.70]),
                                           {name: 'Area of Interest'})]);

// Years to classify. The case study needs 2015 and 2025; add more if useful (e.g. 2020).
var YEARS = [2015, 2025];

// Reference year used to TRAIN the model (use the year with the best training data).
var TRAIN_YEAR = 2025;

// Sensor selection per year. 2015 has no Sentinel-2 (launched mid-2015) -> use Landsat 8.
// 2025 -> Sentinel-2 (10 m) preferred. The composite builder harmonises band names.
var SENSOR_BY_YEAR = {2015: 'L8', 2020: 'S2', 2025: 'S2'};

// Export targets
var EXPORT_SCALE   = 30;          // 30 m keeps L8 & S2 comparable for change detection
var EXPORT_CRS     = 'EPSG:32749'; // UTM zone 49S - metric CRS for the AOI longitude band
var DRIVE_FOLDER   = 'PeatlandCarbon_LC';

/* ============================ 1. KLHK / BIG CLASS SCHEME ========================= */
/* Indonesian national land-cover classes (KLHK Penutupan Lahan, SNI 7645).
 * Peat-relevant classes are flagged. `value` = raster value written to the map.
 * Train your samples with a property named 'lc' equal to these values.            */
var CLASSES = [
  {value: 1,  code: 2005, name: 'Hutan rawa primer (Primary swamp forest)',     peat: true,  color: '00682a'},
  {value: 2,  code: 2006, name: 'Hutan rawa sekunder (Secondary swamp forest)', peat: true,  color: '1a9641'},
  {value: 3,  code: 2002, name: 'Hutan lahan kering sekunder (Secondary dryland forest)', peat: false, color: '4caf50'},
  {value: 4,  code: 2006, name: 'Hutan tanaman (Plantation forest)',            peat: false, color: '8bc34a'},
  {value: 5,  code: 20071,name: 'Belukar rawa (Swamp shrub)',                   peat: true,  color: 'c5e17a'},
  {value: 6,  code: 2007, name: 'Semak belukar (Shrub)',                        peat: false, color: 'd9e021'},
  {value: 7,  code: 2010, name: 'Perkebunan (Estate crop / oil palm)',          peat: false, color: 'f5a623'},
  {value: 8,  code: 20091,name: 'Pertanian lahan kering (Dryland agriculture)', peat: false, color: 'f8e71c'},
  {value: 9,  code: 20093,name: 'Pertanian lahan kering campur semak (Mixed agric.)', peat: false, color: 'ffd24d'},
  {value: 10, code: 20092,name: 'Sawah (Paddy field)',                          peat: false, color: 'b9f6ca'},
  {value: 11, code: 2012, name: 'Permukiman (Settlement)',                      peat: false, color: 'd0021b'},
  {value: 12, code: 2014, name: 'Tanah terbuka (Bare ground / burned)',         peat: true,  color: '9b9b9b'},
  {value: 13, code: 5001, name: 'Tubuh air (Water body)',                       peat: false, color: '4a90d9'},
  {value: 14, code: 2500, name: 'Pertambangan / lahan terbangun lain (Mining/other)', peat: false, color: '6d4c41'}
];
var PALETTE = CLASSES.map(function(c){ return c.color; });
var CLASS_VALUES = CLASSES.map(function(c){ return c.value; });

// >>> EDIT <<<  (2) Training data - a FeatureCollection of polygons/points with a
// numeric property 'lc' matching CLASSES[].value above. Build via the Geometry Imports
// panel or upload an asset. Example placeholder:
var TRAINING = ee.FeatureCollection('users/ihsanuradib1/lc_training_aoi');

/* ============================ 2. COMPOSITE BUILDERS ============================== */

// ----- Sentinel-2 SR, cloud-masked annual median -----
function s2Composite(year) {
  var start = ee.Date.fromYMD(year, 1, 1);
  var end   = ee.Date.fromYMD(year, 12, 31);
  function maskS2(img) {
    var scl = img.select('SCL');
    var good = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10)).and(scl.neq(11));
    return img.updateMask(good).divide(10000)
              .copyProperties(img, ['system:time_start']);
  }
  var col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
              .filterBounds(AOI).filterDate(start, end)
              .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60))
              .map(maskS2);
  // Rename to a common band set: blue,green,red,nir,swir1,swir2
  var med = col.median().select(
      ['B2','B3','B4','B8','B11','B12'],
      ['blue','green','red','nir','swir1','swir2']);
  return med;
}

// ----- Landsat 8 SR (Collection 2 L2), cloud-masked annual median -----
function l8Composite(year) {
  var start = ee.Date.fromYMD(year, 1, 1);
  var end   = ee.Date.fromYMD(year, 12, 31);
  function maskL8(img) {
    var qa = img.select('QA_PIXEL');
    var cloud = qa.bitwiseAnd(1 << 3).neq(0);
    var shadow = qa.bitwiseAnd(1 << 4).neq(0);
    var optical = img.select('SR_B.').multiply(0.0000275).add(-0.2);
    return img.addBands(optical, null, true)
              .updateMask(cloud.not()).updateMask(shadow.not())
              .copyProperties(img, ['system:time_start']);
  }
  var col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
              .filterBounds(AOI).filterDate(start, end).map(maskL8);
  var med = col.median().select(
      ['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7'],
      ['blue','green','red','nir','swir1','swir2']);
  return med;
}

function buildComposite(year, sensor) {
  return sensor === 'S2' ? s2Composite(year) : l8Composite(year);
}

/* ============================ 3. FEATURE STACK =================================== */
/* Same indices for every year so the feature space is identical across time.      */
function addIndices(img) {
  var ndvi = img.normalizedDifference(['nir','red']).rename('NDVI');
  var ndwi = img.normalizedDifference(['green','nir']).rename('NDWI');   // open water / wetness
  var ndmi = img.normalizedDifference(['nir','swir1']).rename('NDMI');   // canopy/soil moisture
  var savi = img.expression('1.5*(nir-red)/(nir+red+0.5)',
              {nir: img.select('nir'), red: img.select('red')}).rename('SAVI');
  var bsi  = img.expression('((swir1+red)-(nir+blue))/((swir1+red)+(nir+blue))',
              {swir1: img.select('swir1'), red: img.select('red'),
               nir: img.select('nir'), blue: img.select('blue')}).rename('BSI');
  return img.addBands([ndvi, ndwi, ndmi, savi, bsi]);
}

// Static terrain features (help separate swamp/peat lowland from dryland)
var srtm  = ee.Image('USGS/SRTMGL1_003');
var TERRAIN = ee.Image.cat([srtm.rename('elev'),
                            ee.Terrain.slope(srtm).rename('slope')]);

var FEATURE_BANDS = ['blue','green','red','nir','swir1','swir2',
                     'NDVI','NDWI','NDMI','SAVI','BSI','elev','slope'];

function featureStack(year, sensor) {
  return addIndices(buildComposite(year, sensor))
           .addBands(TERRAIN)
           .select(FEATURE_BANDS)
           .clip(AOI);
}

/* ============================ 4. TRAIN MODEL (ONCE) ============================= */
var trainStack = featureStack(TRAIN_YEAR, SENSOR_BY_YEAR[TRAIN_YEAR]);

// Sample training pixels
var samples = trainStack.sampleRegions({
  collection: TRAINING, properties: ['lc'], scale: EXPORT_SCALE, tileScale: 4
});

// 70/30 train-validation split for accuracy assessment
var withRand = samples.randomColumn('rnd', 42);
var trainSet = withRand.filter(ee.Filter.lt('rnd', 0.7));
var valSet   = withRand.filter(ee.Filter.gte('rnd', 0.7));

var classifier = ee.Classifier.smileRandomForest({numberOfTrees: 200, seed: 42})
                   .train({features: trainSet, classProperty: 'lc', inputProperties: FEATURE_BANDS});

// Accuracy on the held-out validation set
var valClassified = valSet.classify(classifier);
var errMatrix = valClassified.errorMatrix('lc', 'classification');
print('Validation error matrix', errMatrix);
print('Overall accuracy', errMatrix.accuracy());
print('Kappa', errMatrix.kappa());
print("Producer's accuracy", errMatrix.producersAccuracy());
print("Consumer's accuracy", errMatrix.consumersAccuracy());

/* ============================ 5. CLASSIFY ANY YEAR ============================== */
function classifyYear(year, sensor) {
  var stack = featureStack(year, sensor);
  var classified = stack.classify(classifier).rename('lc')
                        .clip(AOI).toByte();
  return classified.set('year', year);
}

// Per-class area (ha) as a server-side table
function areaByClass(classifiedImg) {
  var areaImg = ee.Image.pixelArea().divide(10000).addBands(classifiedImg);
  return areaImg.reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'lc'}),
    geometry: AOI.geometry(), scale: EXPORT_SCALE, maxPixels: 1e13, tileScale: 4
  });
}

/* ============================ 6. RUN + DISPLAY + EXPORT ========================= */
Map.centerObject(AOI, 10);
Map.addLayer(AOI, {color: 'black'}, 'Area of Interest', true, 0.6);

YEARS.forEach(function(year) {
  var sensor = SENSOR_BY_YEAR[year] || 'S2';
  var lc = classifyYear(year, sensor);

  Map.addLayer(lc, {min: 1, max: CLASS_VALUES.length, palette: PALETTE},
               'Land cover ' + year, year === YEARS[YEARS.length - 1]);

  print('Area by class (ha) - ' + year, areaByClass(lc));

  // Export classified raster (feeds scripts/03_change_matrix.py)
  Export.image.toDrive({
    image: lc, description: 'LC_' + year, folder: DRIVE_FOLDER,
    fileNamePrefix: 'landcover_' + year, region: AOI.geometry(),
    scale: EXPORT_SCALE, crs: EXPORT_CRS, maxPixels: 1e13
  });

  // Export per-class area table (CSV)
  var areaFc = ee.FeatureCollection(
    ee.List(areaByClass(lc).get('groups')).map(function(o){
      o = ee.Dictionary(o);
      return ee.Feature(null, {year: year, lc: o.get('lc'), area_ha: o.get('sum')});
    }));
  Export.table.toDrive({
    collection: areaFc, description: 'area_' + year,
    folder: DRIVE_FOLDER, fileNamePrefix: 'area_' + year, fileFormat: 'CSV'
  });
});

/* ----- Legend ----- */
var legend = ui.Panel({style: {position: 'bottom-left', padding: '8px'}});
legend.add(ui.Label('KLHK Land Cover', {fontWeight: 'bold'}));
CLASSES.forEach(function(c){
  legend.add(ui.Panel(
    [ui.Label('', {backgroundColor: '#' + c.color, padding: '8px', margin: '0 6px 0 0'}),
     ui.Label(c.name, {fontSize: '11px', margin: '2px 0'})],
    ui.Panel.Layout.Flow('horizontal')));
});
Map.add(legend);

/**************************************************************************************
 *  NEXT STEPS
 *    - Download the exported `landcover_2015.tif` and `landcover_2025.tif` from Drive.
 *    - Run  scripts/03_change_matrix.py  to build the 2015->2025 transition matrix.
 *    - Run  scripts/02_sigap_legal_overlay.py  for the legal/administrative overlay.
 *    - Run  scripts/04_sampling_design.py  for the IPCC stratified sample size.
 **************************************************************************************/
