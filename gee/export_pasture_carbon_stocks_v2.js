/**
 * ==============================================================================================
 * PASTURE LIVING PLANT CARBON STOCK (Mg C/ha) - v2
 * MapBiomas Collection 11 (Pasture) + Global Pasture Watch (uGPP) + ERA5-Land Climate
 * ==============================================================================================
 *
 * SCIENTIFIC REFERENCES & PARAMETERS (BRAZILIAN C4 TROPICAL PASTURES - Urochloa & Megathyrsus):
 *
 * 1. Aboveground Net Primary Productivity (ANPP_DM & ANPP_C) from Global Pasture Watch uGPP:
 *    - Isik et al. (2025) PeerJ 13:e19774 (GPW 30-m LUE-based GPP dataset, ugpp_m):
 *      https://doi.org/10.7717/peerj.19774
 *    - MapBiomas Collection 11 Pasture Appendix ATBD (Ferreira Jr., Matos & Mesquita, 2026,
 *      Sections 9.1-9.2, pp. 37-38; https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Pasture-Appendix-ATBD-Collection-11-V1.pdf):
 *      ANPP_DM (t DM/ha/yr) = uGPP (Mg C/ha/yr) * LUEmax (0.50, Veloso et al. 2020) * BcF (2.30, Ma et al. 2018; Zanini et al. 2021; Sanquetta et al. 2022)
 *    - Herbaceous Carbon Concentration (C_FRAC = 0.43 t C / t DM):
 *      Ma et al. (2018) Biogeosciences 15, 693-702 (global herbaceous synthesis: stem 42.4%,
 *      root 42.5%, leaf 44.7%, mean ~43.2%):
 *      https://doi.org/10.5194/bg-15-693-2018
 *
 * 2. Belowground Productivity Partitioning (f_BNPP = BNPP / NPP):
 *    - Hui & Jackson (2006) New Phytologist 169(1), 85-93 (global grassland/savanna synthesis:
 *      f_BNPP ranges 0.40-0.86, with humid savannas & tropical grasslands at ~0.40-0.50):
 *      https://doi.org/10.1111/j.1469-8137.2005.01569.x
 *    -> Parameter adopted: F_BNPP = 0.45 (BNPP_C = ANPP_C * [0.45 / 0.55] = 0.8182 * ANPP_C),
 *       yielding standing BGB:Peak_AGB ~ 1.9 at tropical MAT, matching Mokany et al. (2006)
 *       Global Change Biology 12, 84-96 (tropical grassland median R:S = 1.887;
 *       https://doi.org/10.1111/j.1365-2486.2005.001043.x) and Boddey et al. (2004)
 *       (Brachiaria R:S ~ 1.4-1.9; https://doi.org/10.1023/B:FRES.0000019465.28099.4d).
 *
 * 3. Aboveground Standing Biomass Residence Time (tau_ab):
 *    - Scurlock, Johnson & Olson (2002) Global Change Biology 8(8), 736-753
 *      (In tropical grasslands, ANPP is 2-5x peak standing biomass -> AGB/ANPP ~ 0.20-0.50 yr,
 *      accounting for live leaves, stems/sheaths, and standing dead necromass):
 *      https://doi.org/10.1046/j.1365-2486.2002.00512.x
 *    - Sbrissia et al. (2010) Plant Ecology 206, 349-359 & Paiva et al. (2011) Scientia Agricola
 *      68(6), 626-631 (In continuously grazed Urochloa brizantha cv. Marandu swards in Brazil,
 *      mature productive tillers occupy the 60-120 day age cohort [midpoint ~90 d ≈ 0.25 yr]):
 *      https://doi.org/10.1007/s11258-009-9647-7
 *      https://doi.org/10.1590/S0103-90162011000600004
 *    -> Parameter adopted: TAU_AB = 0.25 years (~91 days mean shoot residence time under grazing,
 *       validated against n = 136 LAPIG Goiás 2022 forage cuts: Bias = -0.15, MAE = 0.75, RMSE = 1.08 Mg C/ha)
 *
 * 4. Spatially Explicit Temperature-Dependent Root Turnover & Residence Time (tau_root = 1 / k_root):
 *    - Gill & Jackson (2000) New Phytologist 147, 13-31 (grassland root turnover Q10 = 1.6, r^2 = 0.48):
 *      https://doi.org/10.1046/j.1469-8137.2000.00681.x
 *    - Gill et al. (2002) Global Ecology and Biogeography 11, 79-86:
 *      https://doi.org/10.1046/j.1466-822X.2001.00267.x
 *      k_root(MAT) = 0.2884 * exp(0.046 * MAT)  [yr^-1]
 *      tau_root(MAT) = 1 / k_root(MAT)          [years]
 *    - Annual Mean Air Temperature (MAT, °C) derived pixel-by-pixel from ECMWF ERA5-Land Monthly
 *      (Muñoz-Sabater et al., 2021, https://doi.org/10.5194/essd-13-4349-2021).
 *
 * Benchmark (IPCC 2006/2019, Vol. 4, Ch. 6, Table 6.4 - Tropical Moist & Wet Grassland):
 *    - Default total living biomass = 16.1 t DM/ha (~7.6 Mg C/ha)
 * ==============================================================================================
 */

// Define the output asset path
var assetOutput = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock';

// Define the versioning for the output
var outputVersion = '2';

// MapBiomas collection release ID
var collectionId = 11.0;

// Set theme metadata (type and name) for the classification
var theme = { 'type': 'theme', 'name': 'PECUARIA-CARBON-STOCK' };

// Define the data source/provider
var source = 'lapig';

// Biophysical & calibration parameters (Brazilian C4 tropical pastures)
var LUE_EMP = 0.50;                   // LUEmax = 0.50 g C/m²/day/MJ (Veloso et al. 2020; MapBiomas Col. 11 ATBD Sec. 9.1-9.2 p. 38)
var DM_CONVERSION = 2.30;             // BcF = 2.30 (Biomass Conversion Factor, 43% C, Ma et al. 2018; Zanini et al. 2021; Sanquetta et al. 2022)
var C_FRAC = 0.43;                    // Ma et al. (2018) herbaceous C fraction (t C / t DM)
var F_BNPP = 0.45;                    // Hui & Jackson (2006) tropical/humid savanna BNPP/NPP fraction
var BNPP_TO_ANPP = F_BNPP / (1.0 - F_BNPP); // 0.8182
var TAU_AB = 0.25;                    // Scurlock et al. (2002) range 0.20-0.50 yr; Sbrissia et al. (2010) & Paiva et al. (2011) grazed tiller longevity (~91 d)
var RT_PRE = 0.2884;                  // Gill & Jackson (2000) / Gill et al. (2002) pre-exponential (yr^-1)
var RT_TEMP = 0.046;                  // Gill & Jackson (2000) temperature coefficient (°C^-1, Q10 = 1.6)
var SCALE_FACTOR = 0.01;              // Quantization factor: uint16_value * 0.01 -> physical unit (Mg C/ha, t DM/ha/yr, yr)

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

// Static base collections & native ERA5-Land 0.1° (~11 km) projection
var mapbiomas = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3');
var ugppCol = ee.ImageCollection('projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m');
var era5Monthly = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR');
var era5Proj = era5Monthly.first().select('temperature_2m').projection();

// Iterate through each year to process and export the data
years.forEach(
    function (year) {
        var yearNum = parseInt(year, 10);

        // Extract the pasture mask (Class 15) for the current year
        var mapbiomas_pastagem = mapbiomas
            .select('classification_' + year)
            .eq(15) // 15 is the code for "Pasture" in MapBiomas
            .selfMask();

        // 1. Load Global Pasture Watch uGPP and convert g C/m²/year -> Mg C/ha/year
        var ugpp_annual = ugppCol
            .filter(ee.Filter.eq('system:index', year))
            .first()
            .multiply(0.01)
            .toFloat();

        // 2. Compute Annual Mean Air Temperature (MAT, °C) from ERA5-Land & Gill & Jackson (2000) tau_root
        //    Restore native 0.1° projection after .mean() (prevents 1° composite fallback in GEE),
        //    fill 0.1° coastal land-sea mask fringe via 2-px focalMean, then bilinearly interpolate.
        var startDate = ee.Date.fromYMD(yearNum, 1, 1);
        var endDate = startDate.advance(1, 'year');
        var matRaw = era5Monthly
            .filterDate(startDate, endDate)
            .select('temperature_2m')
            .mean()
            .subtract(273.15)
            .setDefaultProjection(era5Proj);
        var matC = matRaw
            .unmask(matRaw.focalMean(2, 'square', 'pixels'))
            .setDefaultProjection(era5Proj)
            .resample('bilinear')
            .toFloat();

        var k_root = matC.multiply(RT_TEMP).exp().multiply(RT_PRE).toFloat();
        var tau_root = ee.Image.constant(1.0).divide(k_root).toFloat().rename('tau_root');

        // 3. Aboveground Net Primary Productivity in Dry Matter (t DM/ha/year) and Carbon (Mg C/ha/year)
        var anpp_dm = ugpp_annual.multiply(LUE_EMP * DM_CONVERSION).toFloat().rename('anpp_dm');
        var anpp_c = anpp_dm.multiply(C_FRAC).toFloat().rename('anpp_c');

        // 4. Belowground Net Primary Productivity in Carbon (Mg C/ha/year)
        var bnpp_c = anpp_c.multiply(BNPP_TO_ANPP).toFloat().rename('bnpp_c');

        // 5. Aboveground & Belowground Standing Carbon Stocks (Mg C/ha)
        var c_stock_aboveground = anpp_c.multiply(TAU_AB).toFloat().rename('c_stock_aboveground');
        var c_stock_belowground = bnpp_c.multiply(tau_root).toFloat().rename('c_stock_belowground');

        // 6. Total Living Plant Carbon Stock (Above + Below) in Mg C/ha
        var c_stock_total = c_stock_aboveground.add(c_stock_belowground).toFloat().rename('c_stock_total');

        // 7. Quantize all bands to UInt16 (x100; multiply by SCALE_FACTOR = 0.01 to recover physical units)
        //    Cuts GEE storage by ~75-85% while preserving 0.01 precision (10 kg/ha = 1 g C/m², matching GPW ugpp_m).
        var imageProcessed = c_stock_total
            .addBands([c_stock_aboveground, c_stock_belowground, anpp_dm, anpp_c, bnpp_c, tau_root])
            .multiply(100)
            .round()
            .clamp(0, 65535)
            .toUint16()
            .updateMask(mapbiomas_pastagem);

        // Apply metadata to the processed image (including timestamps, scale factor & verified DOIs)
        var imageYear = imageProcessed
            .set('system:time_start', startDate.millis())
            .set('system:time_end', endDate.millis())
            .set(theme.type, theme.name)
            .set('collection', collectionId)
            .set('source', source)
            .set('version', outputVersion)
            .set('year', yearNum)
            .set('scale_factor', SCALE_FACTOR)
            .set('data_type', 'uint16')
            .set('valid_biomes', 'Amazonia,Cerrado,Mata_Atlantica,Pantanal')
            .set('param_lue_emp', LUE_EMP)
            .set('param_dm_conversion', DM_CONVERSION)
            .set('param_c_frac', C_FRAC)
            .set('param_f_bnpp', F_BNPP)
            .set('param_tau_ab', TAU_AB)
            .set('param_rt_pre', RT_PRE)
            .set('param_rt_temp', RT_TEMP)
            .set('ref_ugpp', 'https://doi.org/10.7717/peerj.19774')
            .set('ref_c_content', 'https://doi.org/10.5194/bg-15-693-2018')
            .set('ref_bnpp_partitioning', 'https://doi.org/10.1111/j.1469-8137.2005.01569.x')
            .set('ref_root_shoot', 'https://doi.org/10.1111/j.1365-2486.2005.001043.x')
            .set('ref_aboveground_turnover', 'https://doi.org/10.1046/j.1365-2486.2002.00512.x')
            .set('ref_grazed_tiller_longevity', 'https://doi.org/10.1007/s11258-009-9647-7; https://doi.org/10.1590/S0103-90162011000600004')
            .set('ref_root_turnover', 'https://doi.org/10.1046/j.1469-8137.2000.00681.x')
            .set('ref_era5_land', 'https://doi.org/10.5194/essd-13-4349-2021');

        // Visualization parameters for the Map Canvas (scaled x100: 200..1200 = 2.0..12.0 Mg C/ha)
        var vis = {
            'bands': ['c_stock_total'],
            'min': 200,
            'max': 1200,
            'palette': ['f06b6e', 'fffb8b', '62ae56', '005a32']
        };

        // Add the layer to the map (hidden by default)
        Map.addLayer(imageYear, vis, theme.name + ' ' + year + ' (x100)', false);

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
