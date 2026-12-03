/**
 * Script for calculating and exporting Pasture Carbon Stock (Mg C/ha)
 * based on MapBiomas Collection 11 and Global Pasture Watch data.
 * 
 * ==============================================================================================
 * SCIENTIFIC REFERENCES & PARAMETERS (BRAZILIAN C4 TROPICAL PASTURES - Urochloa & Megathyrsus):
 * 
 * 1. Carbon Use Efficiency (CUE = NPP / GPP):
 *    - Waring, Landsberg & Linder (1998) Tree Physiology 18, 129-134 (Fig. 1):
 *      https://doi.org/10.1093/treephys/18.2.129
 *    - Gifford (2003) Functional Plant Biology 30, 171-186 (Section: Conclusions):
 *      https://doi.org/10.1071/FP02083
 *    - Zhang et al. (2009) Global Biogeochemical Cycles 23, GB4025 (Table 2 - Grasslands):
 *      https://doi.org/10.1029/2009GB003521
 *    -> Parameter adopted: CUE = 0.47 (NPP = 0.47 * GPP)
 * 
 * 2. Root Allocation Fraction (f_root = R:S / [1 + R:S]):
 *    - IPCC (2006) Guidelines for National GHG Inventories, Vol. 4, Ch. 6, Table 6.1
 *      (Tropical moist/wet grassland default R:S = 1.6 -> f_root = 0.615; unchanged in IPCC 2019):
 *      https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_06_Ch6_Grassland.pdf
 *    - Mokany, Raison & Prokushkin (2006) Global Change Biology 12, 84-96 (Table 2, p. 91;
 *      Tropical/subtropical grassland median R:S = 1.887 -> f_root = 0.654):
 *      https://doi.org/10.1111/j.1365-2486.2005.001043.x
 *    - Boddey et al. (2004) Nutrient Cycling in Agroecosystems 68, 225-241 (Brachiaria R:S ~ 1.4-1.9):
 *      https://doi.org/10.1023/B:FRES.0000019465.28099.4d
 *    -> Parameter adopted: f_root = 0.62 (mean R:S ~ 1.63; 62% belowground, 38% aboveground)
 * 
 * 3. Aboveground Standing Residence Time (tau_ab):
 *    - Lemaire, Da Silva, Agnusdei, Wade & Hodgson (2009) Grass and Forage Science 64(4), 341-353
 *      (Table 4 & p. 345 - Leaf lifespan of tropical C4 grasses under grazing):
 *      https://doi.org/10.1111/j.1365-2494.2009.00707.x
 *    - Martuscello et al. (2006) / Rodrigues et al. (2012) Revista Brasileira de Zootecnia
 *      (Mean annual leaf lifespan of Urochloa brizantha & Megathyrsus maximus ~ 50-80 days):
 *      https://doi.org/10.1590/S1516-35982012000600008
 *    -> Parameter adopted: tau_ab = 0.18 years (~65 days mean standing residence time)
 *    -> Aboveground Multiplier = (1 - f_root) * tau_ab = 0.38 * 0.18 = 0.0684
 * 
 * 4. Belowground Root Residence Time (tau_root = 1 / turnover_rate):
 *    - Gill & Jackson (2000) New Phytologist 147, 13-31 (Fig. 2b, p. 19 - Exponential temperature
 *      relationship for grassland root turnover; k ~ 1.54 yr^-1 at MAT 22-26 °C):
 *      https://doi.org/10.1046/j.1469-8137.2000.00681.x
 *    -> Parameter adopted: tau_root = 0.65 years (~237 days; turnover ~ 1.54 yr^-1)
 *    -> Belowground Multiplier = f_root * tau_root = 0.62 * 0.65 = 0.4030
 * ==============================================================================================
 */

// Define the output asset path
var assetOutput = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock';

// Define the versioning for the output
var outputVersion = '1';

// MapBiomas collection release ID
var collectionId = 11.0;

// Set theme metadata (type and name) for the classification
var theme = { 'type': 'theme', 'name': 'PECUARIA-CARBON-STOCK' };

// Define the data source/provider
var source = 'lapig';

// Biophysical parameters (C4 tropical pastures - Brazil)
var LUE = 0.5
var CUE = 0.47;          // Waring et al. (1998); Zhang et al. (2009)
var F_ROOT = 0.62;       // Mean R:S = 1.63 (IPCC 2006/2019 Table 6.1; Mokany et al. 2006 Table 2; Boddey et al. 2004)
var TAU_AB = 0.18;       // ~65 days standing residence time (Lemaire et al. 2009 Table 4; Rodrigues et al. 2012)
var TAU_ROOT = 0.65;     // k ~ 1.54 yr^-1 at tropical MAT (Gill & Jackson 2000 Fig. 2b)

var MULT_AB = (1 - F_ROOT) * TAU_AB;   // 0.38 * 0.18 = 0.0684
var MULT_ROOT = F_ROOT * TAU_ROOT;     // 0.62 * 0.65 = 0.4030

// List of years to be processed (2000 to 2025)
var years = [
    // '2000',
    // '2001', '2002', '2003', '2004',
    // '2005', '2006', '2007', '2008',
    // '2009', '2010', '2011', '2012',
    // '2013', '2014', '2015', '2016',
    // '2017', '2018', '2019', '2020',
    // '2021', '2022', '2023', '2024',
    '2025'
];

// Define a bounding box geometry covering the entire territory of Brazil
var geometry = ee.Geometry.Polygon(
    [
        [
            [-75.46319738935682, 6.627809464162168],
            [-75.46319738935682, -34.62753178950752],
            [-32.92413488935683, -34.62753178950752],
            [-32.92413488935683, 6.627809464162168]
        ]
    ], null, false
);

// Iterate through each year to process and export the data
years.forEach(
    function (year) {

        // Load MapBiomas Collection 11 LULC integrated map
        var mapbiomas = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3');

        // Extract the pasture mask (Class 15) for the current year
        var mapbiomas_pastagem = mapbiomas
            .select('classification_' + year)
            .eq(15) // 15 is the code for "Pasture" in MapBiomas
            .selfMask(); // Mask out non-pasture pixels

        // Load Global Pasture Watch GPP
        var gpp_raw = ee.ImageCollection("projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m")
            .filter(ee.Filter.eq('system:index', year)).first().multiply(LUE);

        // 1. Convert from g C/m²/year to Mg C/ha/year (t C/ha/year)
        var gpp_annual = gpp_raw.multiply(0.01);

        // 2. Net Primary Productivity (NPP): CUE = 0.47
        var npp_annual = gpp_annual.multiply(CUE);

        // 3. Aboveground Carbon Stock (Mg C/ha): factor = (1 - 0.62) * 0.18 = 0.0684
        var c_stock_aboveground = npp_annual.multiply(MULT_AB).rename('c_stock_aboveground');

        // 4. Belowground Carbon Stock (Mg C/ha): factor = 0.62 * 0.65 = 0.4030
        var c_stock_belowground = npp_annual.multiply(MULT_ROOT).rename('c_stock_belowground');

        // 5. Total Plant Carbon Stock (Above + Below) in Mg C/ha
        var c_stock_total = c_stock_aboveground.add(c_stock_belowground).rename('c_stock_total');

        // Composite image masked for pasture pixels
        var imageProcessed = c_stock_total
            .addBands([c_stock_aboveground, c_stock_belowground, gpp_annual.rename('gpp_annual')])
            .updateMask(mapbiomas_pastagem);

        // Apply metadata to the processed image (including verified DOIs for traceability)
        var imageYear = imageProcessed
            .set(theme.type, theme.name)
            .set('collection', collectionId)
            .set('source', source)
            .set('version', outputVersion)
            .set('year', parseInt(year, 10))
            .set('param_cue', CUE)
            .set('param_f_root', F_ROOT)
            .set('param_tau_ab', TAU_AB)
            .set('param_tau_root', TAU_ROOT)
            .set('ref_cue', 'https://doi.org/10.1029/2009GB003521')
            .set('ref_root_shoot', 'https://doi.org/10.1111/j.1365-2486.2005.001043.x')
            .set('ref_root_turnover', 'https://doi.org/10.1046/j.1469-8137.2000.00681.x')
            .set('ref_aboveground_turnover', 'https://doi.org/10.1111/j.1365-2494.2009.00707.x');

        // Visualization parameters for the Map Canvas
        var vis = {
            'bands': ['c_stock_total'],
            'min': 0.5,
            'max': 6.0,
            'palette': ['f06b6e', 'fffb8b', '62ae56', '005a32'],
            'format': 'png'
        };

        // Add the layer to the map (hidden by default)
        Map.addLayer(imageYear, vis, theme.name + ' ' + year, false);

        // Construct the output asset name
        var name = year + '-' + outputVersion;
        if (theme.type === 'biome') {
            name = theme.name + '-' + name;
        }

        // Export the resulting image to the GEE Asset
        Export.image.toAsset({
            'image': imageYear,
            'description': name,
            'assetId': assetOutput + '/' + name,
            'pyramidingPolicy': {
                '.default': 'mean' // Preserves quantitative biophysical averages across scales
            },
            'region': geometry,
            'scale': 30, // 30-meter resolution
            'maxPixels': 1e13
        });
    }
);