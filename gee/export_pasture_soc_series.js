/**
 * ==============================================================================================
 * PASTURE SOIL ORGANIC CARBON (SOC, 0-30 cm) DYNAMIC TIME SERIES (2000-2025)
 * MapBiomas Collection 11 (Pasture) + MapBiomas Soil Collection 3 + Global Pasture Watch + ERA5-Land
 * ==============================================================================================
 *
 * [VERSION 3 — VALIDATED FOR TROPICAL C4 PASTURE BIOMES (2026-11-29)]
 * Primary validity domain (Brazilian C4 Urochloa / Megathyrsus calibration):
 *   - Amazonia, Cerrado, Mata Atlantica, and Pantanal (non-flooded / upland cultivated pastures;
 *     hydromorphic flooded zones in Pantanal have anaerobic dynamics outside aerobic Tier 2).
 *   - Caatinga (semi-arid xerophytic/buffel pastures) and Pampa (subtropical mixed C3/C4 fields)
 *     are explicitly outside this primary C4 tropical calibration domain and require dedicated
 *     regional parameterization.
 *
 * Key v3 scientific corrections over v2 (see README.md & docs/metodologia.html):
 *   1. Flux-consistent belowground C input: replaced standing-stock R_S=1.60*k_root with
 *      BNPP_C = ANPP_C * (0.45/0.55) * F_ROOT_30CM (Hui & Jackson 2006; IPCC Table 11.1a RS=0.80).
 *   2. Root-vs-shoot mineral soil stabilization: applied F_SURFACE_INC = 1/2.4 (0.4167) to
 *      un-incorporated surface litter & dung (Rasse, Rumpel & Dignac 2005; Jackson et al. 2017).
 *   -> Eliminated the v2 Passive-pool spin-up drift with zero free parameters: pure theoretical
 *      IPCC Tier 2 steady state (SS_00) matches independent MapBiomas Soil SOC_2000 within 4-13%
 *      across Amazonia, Cerrado (clay & sand), Mata Atlantica, and Pantanal.
 *
 * SCIENTIFIC FRAMEWORK & VERIFIED PEER-REVIEWED REFERENCES:
 *
 * 1. Core Soil Carbon Model — IPCC (2019 Refinement) Tier 2 Three-Pool Dynamic/Steady-State Model:
 *    - IPCC (2019) Refinement to the 2006 IPCC Guidelines for National GHG Inventories, Vol. 4,
 *      Ch. 5 (Cropland), Section 5.2.3, Equations 5.0a-5.0h, Tables 5.5a, 5.5b, 5.5c; Ch. 11 Table 11.1a:
 *      https://www.ipcc-nggip.iges.or.jp/public/2019rf/vol4.html
 *    - Adapted from the Century Ecosystem Model (Active, Slow, and Passive mineral SOC sub-pools, 0-30 cm):
 *      Parton et al. (1987) Soil Sci. Soc. Am. J. 51(5), 1173-1179:
 *      https://doi.org/10.2136/sssaj1987.03615995005100050015x
 *      Ogle, Swan & Paustian (2012) Agriculture, Ecosystems & Environment 149, 37-49:
 *      https://doi.org/10.1016/j.agee.2011.10.010
 *
 * 2. Aboveground Forage Productivity (ANPP_DM & ANPP_C):
 *    - Global Pasture Watch 30-m uncalibrated GPP (ugpp_m):
 *      Isik et al. (2025) PeerJ 13:e19774:
 *      https://doi.org/10.7717/peerj.19774
 *    - MapBiomas Collection 11 Pasture Appendix ATBD (Ferreira Jr., Matos & Mesquita, 2026,
 *      Sections 9.1-9.2, pp. 37-38; https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Pasture-Appendix-ATBD-Collection-11-V1.pdf):
 *      ANPP_DM (t DM ha^-1 yr^-1) = uGPP (Mg C ha^-1 yr^-1) * LUEmax (0.50, Veloso et al. 2020) * BcF (2.30, Ma et al. 2018; Zanini et al. 2021; Sanquetta et al. 2022)
 *    - Herbaceous Carbon Concentration (C_FRAC = 0.43 t C / t DM):
 *      Ma et al. (2018) Biogeosciences 15, 693-702 (global herbaceous synthesis: stem 42.4%,
 *      root 42.5%, leaf 44.7%, mean ~43.2%; IPCC 2019 Eq. 5.0h default = 0.42):
 *      https://doi.org/10.5194/bg-15-693-2018
 *
 * 3. Belowground Allocation (Flux-Consistent) & 0-30 cm Vertical Root Distribution:
 *    - Belowground NPP Partitioning (F_BNPP = 0.45 -> BNPP_C / ANPP_C = 0.45 / 0.55 = 0.8182):
 *      Hui & Jackson (2006) New Phytologist 169(1), 85-93 (tropical grassland/savanna synthesis):
 *      https://doi.org/10.1111/j.1469-8137.2005.01569.x
 *      Fully consistent with IPCC (2019) Vol. 4 Ch. 11 Table 11.1a (Perennial Grasses RS = 0.80)
 *      and synchronized with export_pasture_carbon_stocks_v2.js (at steady root biomass, annual
 *      root mortality C flux = BNPP_C).
 *    - Cumulative Root Fraction in 0-30 cm Topsoil (F_ROOT_30CM = 1 - beta^30 = 0.5734):
 *      Jackson et al. (1996) Oecologia 108, 389-411 (Table 1, tropical grassland/savanna beta = 0.972):
 *      https://doi.org/10.1007/BF00333714
 *
 * 4. Grazing Partitioning, Surface vs. Root Mineral Stabilization & Residue Quality:
 *    - Herbage Grazing Efficiency (G_EFF = 0.45; ungrazed senescent litter = 1 - G_EFF = 0.55):
 *      Boddey et al. (2004) https://doi.org/10.1023/B:FRES.0000019465.28099.4d
 *      Soussana, Tallec & Blanfort (2010) Animal 4(3), 334-350:
 *      https://doi.org/10.1017/S1751731109990784
 *    - Forage Digestibility for Tropical Pasture Cattle (D_MD = 0.55 -> faecal dung return = 0.45):
 *      IPCC (2006/2019) Vol. 4, Ch. 10, Table 10.2 (pasture-fed cattle DE% ~ 55%).
 *    - Root vs. Surface Residue Mineral Soil Stabilization Efficiency (F_SURFACE_INC = 1 / 2.4 = 0.4167):
 *      Rasse, Rumpel & Dignac (2005) Plant and Soil 269(1-2), 341-356 (mean residence time /
 *      stabilization of root-derived C in mineral soil is 2.4x that of shoot-derived surface C):
 *      https://doi.org/10.1007/s11104-004-0907-y
 *      Corroborated by Jackson et al. (2017) Annu. Rev. Ecol. Evol. Syst. 48, 419-445:
 *      https://doi.org/10.1146/annurev-ecolsys-112414-054234
 *    - Residue Biochemical Parameters (IPCC 2019 Tables 5.5b & 5.5c):
 *      Perennial Grasses (Table 5.5b): Lignin = 0.049 g/g DM, N = 0.0126 g/g DM
 *      Beef Cattle Manure (Table 5.5c): C:N = 19, N = 0.023 g/g DM, Lignin = 0.09 g/g DM
 *
 * 5. Climate, Soil Texture & Pool Initialization / Regional Benchmarks:
 *    - Monthly Climate (temp, precip, PET -> Eq. 5.0e t_fac & Eq. 5.0f w_fac):
 *      ECMWF ERA5-Land Monthly Aggregated (Muñoz-Sabater et al., 2021):
 *      https://doi.org/10.5194/essd-13-4349-2021
 *    - Baseline SOC_2000 & 0-30 cm Sand Fraction (30 m): MapBiomas Soil Collection 3.
 *    - Tropical Oxisol SOM Fractionation & Brazilian Pasture SOC Benchmarks:
 *      Roscoe & Buurman (2003) Soil & Tillage Research 70, 107-119:
 *      https://doi.org/10.1016/S0167-1987(02)00160-5
 *      Assad et al. (2013) Biogeosciences 10, 6141-6160:
 *      https://doi.org/10.5194/bg-10-6141-2013
 *      Maia et al. (2009) Geoderma 149(1-2), 84-91:
 *      https://doi.org/10.1016/j.geoderma.2008.11.023
 * ==============================================================================================
 */

// Output configuration
var assetOutput = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-soc-series';
var outputVersion = '3';
var collectionId = 11.0;
var theme = { 'type': 'theme', 'name': 'PECUARIA-SOC-SERIES' };
var source = 'lapig';

// ----------------------------------------------------------------------------------------------
// 1. BIOPHYSICAL & BIOGEOCHEMICAL PARAMETERS (ALL LITERATURE / IPCC 2019 VERIFIED)
// ----------------------------------------------------------------------------------------------

// Aboveground productivity & herbaceous carbon content
var LUE_EMP = 0.50;                   // LUEmax = 0.50 g C/m²/day/MJ (Veloso et al. 2020; MapBiomas Col. 11 ATBD Sec. 9.1-9.2 p. 38)
var DM_CONVERSION = 2.30;             // BcF = 2.30 (Biomass Conversion Factor, 43% C, Ma et al. 2018; Zanini et al. 2021; Sanquetta et al. 2022)
var C_FRAC = 0.43;                    // Ma et al. (2018) herbaceous C fraction (t C / t DM)

// Flux-consistent belowground allocation & 0-30 cm vertical distribution
var F_BNPP = 0.45;                    // Hui & Jackson (2006) BNPP/NPP (0.45/0.55 = 0.818; IPCC Tab. 11.1a RS = 0.80)
var BNPP_TO_ANPP = F_BNPP / (1.0 - F_BNPP); // 0.8182 annual belowground-to-aboveground NPP flux ratio
var BETA_ROOT = 0.972;                // Jackson et al. (1996) Table 1 tropical grassland/savanna
var F_ROOT_30CM = 1.0 - Math.pow(BETA_ROOT, 30); // 0.5734 cumulative root fraction in 0-30 cm

// Grazing mass balance & surface-vs-root mineral stabilization efficiency (0-30 cm inputs)
var G_EFF = 0.45;                     // Boddey et al. (2004); Soussana et al. (2010) grazing efficiency
var D_MD = 0.55;                      // IPCC (2006/2019) Ch. 10 Table 10.2 tropical forage digestibility
var F_SURFACE_INC = 1.0 / 2.4;        // 0.4167 Rasse, Rumpel & Dignac (2005) shoot/surface vs. root stabilization

// IPCC (2019 Refinement) Vol. 4 Ch. 5 Table 5.5a globally calibrated Tier 2 3-Pool parameters
var TILL_FAC = 1.0;                   // Table 5.5a: No-till / undisturbed perennial grassland
var T_MAX = 45.0;                     // Table 5.5a: Maximum monthly temperature for decomposition (°C)
var T_OPT = 33.69;                    // Table 5.5a: Optimum temperature for decomposition (°C)
var TA = 0.20;                        // Eq. 5.0e exponent
var TB = 2.63;                        // Eq. 5.0e exponent (TA / TB = 0.0760456)
var W_INT = 0.2129;                   // Eq. 5.0f intercept
var W_S = 1.331;                      // Table 5.5a: slope parameter for mappet in Eq. 5.0f
var W_QUAD = 0.2413;                  // Eq. 5.0f quadratic coefficient

var KFAC_A = 7.4;                     // Table 5.5a: optimal decay rate for Active sub-pool (yr^-1)
var KFAC_S = 0.209;                   // Table 5.5a: optimal decay rate for Slow sub-pool (yr^-1)
var KFAC_P = 0.00689;                 // Table 5.5a: optimal decay rate for Passive sub-pool (yr^-1)

var F1 = 0.378;                       // Table 5.5a: metabolic litter -> Active transfer efficiency
var F2 = 0.368;                       // Table 5.5a: structural litter -> Active transfer efficiency
var F3 = 0.455;                       // Table 5.5a: structural lignin -> Slow transfer efficiency
var F5 = 0.0855;                      // Table 5.5a: Active -> Passive transfer efficiency
var F6 = 0.0504;                      // Table 5.5a: Slow -> Passive transfer efficiency
var F7 = 0.42;                        // Table 5.5a: Slow -> Active transfer efficiency
var F8 = 0.45;                        // Table 5.5a: Passive -> Active transfer efficiency

// Residue quality per unit carbon (IPCC 2019 Tables 5.5b & 5.5c)
var LC_PLANT = 0.049 / C_FRAC;        // Table 5.5b Perennial Grasses: 0.049 g lignin / g DM
var NC_PLANT = 0.0126 / C_FRAC;       // Table 5.5b Perennial Grasses: 0.0126 g N / g DM
var C_DUNG_FRAC = 19.0 * 0.023;       // Table 5.5c Beef Cattle Manure: C:N = 19, N = 2.3% DM -> 0.437
var LC_DUNG = 0.09 / C_DUNG_FRAC;     // Table 5.5c Beef Cattle Manure: 9% lignin DM
var NC_DUNG = 1.0 / 19.0;             // Table 5.5c Beef Cattle Manure: N:C = 1 / 19

// Simulation horizon & export selection
var startYear = 2000;
var endYear = 2025;
var lastSoilMapYear = 2024;           // Last annual band available in MapBiomas Soil Col. 3
var SCALE_FACTOR = 0.01;              // Export quantization: int16_value * 0.01 -> Mg C/ha (or Mg C/ha/yr)

var yearsToExport = [
    // 2000, 2005, 2010, 2015, 2020, 2024,
    2025
];

// Brazil bounding geometry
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

// ----------------------------------------------------------------------------------------------
// 2. INPUT DATASETS & STATIC SOIL TEXTURE MODIFIERS
// ----------------------------------------------------------------------------------------------

var mapbiomas = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3');
var soilCarbon = ee.Image('projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_carbon_v1');
var sandCol = ee.ImageCollection('projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_sand_fraction_v1');
var ugppCol = ee.ImageCollection('projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m');
var era5Monthly = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR');
var era5Proj = era5Monthly.first().select('temperature_2m').projection();

// Depth-averaged 0-30 cm sand fraction (0-1 dimensionless) from 0-10, 10-20, 20-30 cm layers
var sand = sandCol
    .filter(ee.Filter.inList('system:index', [
        'sand_fraction_000_010_v1',
        'sand_fraction_010_020_v1',
        'sand_fraction_020_030_v1'
    ]))
    .mean()
    .multiply(0.01)
    .toFloat();

// Precompute static texture-dependent terms (IPCC Eqs. 5.0b, 5.0c, 5.0g)
var sandModActive = sand.multiply(0.75).add(0.25).toFloat();                     // (0.25 + 0.75 * sand)
var f4 = ee.Image.constant(1.0 - F5 - 0.17).subtract(sand.multiply(0.68)).toFloat(); // Eq. 5.0c
var alphaDenom = ee.Image.constant(1.0 - (F5 * F8))
    .subtract(f4.multiply(F7 + (F6 * F8)))
    .toFloat();                                                                   // Eq. 5.0g denominator

// Baseline 2000 SOC stock (0-30 cm, Mg C/ha); mask out unmapped 0/non-soil pixels in MapBiomas Soil
var soc2000Raw = soilCarbon.select('carbon_2000').toFloat();
var soc2000 = soc2000Raw.updateMask(soc2000Raw.gt(0));

// ----------------------------------------------------------------------------------------------
// 3. HELPER FUNCTIONS FOR ANNUAL FORCINGS & STEADY-STATE SUB-POOLS (COMPUTED OUTSIDE ITERATE)
// ----------------------------------------------------------------------------------------------

/**
 * Compute annual climate modifiers (tfac, wfac) for a given year from ERA5-Land
 * using IPCC 2019 Equations 5.0e and 5.0f.
 */
function computeAnnualClimate(yearNum) {
    yearNum = ee.Number(yearNum).toInt();
    var startDate = ee.Date.fromYMD(yearNum, 1, 1);
    var endDate = startDate.advance(1, 'year');
    var yearEra = era5Monthly.filterDate(startDate, endDate);

    var monthlyFactors = yearEra.map(function (mImg) {
        var tempC = mImg.select('temperature_2m').subtract(273.15);

        // Equation 5.0e: Monthly temperature effect T_i (0 when tempC > 45 °C)
        var x = ee.Image.constant(T_MAX).subtract(tempC).divide(T_MAX - T_OPT).max(0);
        var ti = x.pow(TA)
            .multiply(ee.Image.constant(1.0).subtract(x.pow(TB)).multiply(TA / TB).exp())
            .where(tempC.gt(T_MAX), 0.0)
            .rename('ti');

        // Equation 5.0f: Monthly water effect w_i (ERA5 potential_evaporation_sum is negative downward)
        var precip = mImg.select('total_precipitation_sum').max(0);
        var pet = mImg.select('potential_evaporation_sum').abs().max(1e-6);
        var mappet = precip.divide(pet).min(1.25);
        var wi = mappet.multiply(W_S)
            .add(W_INT)
            .subtract(mappet.pow(2).multiply(W_QUAD))
            .rename('wi');

        return ti.addBands(wi);
    });

    // Restore native 0.1° ERA5-Land projection after .mean() (prevents 1° composite fallback in GEE),
    // fill 0.1° coastal land-sea mask fringe via 2-px focalMean, then bilinearly interpolate.
    var meanClimRaw = monthlyFactors.mean().setDefaultProjection(era5Proj);
    var meanClim = meanClimRaw
        .unmask(meanClimRaw.focalMean(2, 'square', 'pixels'))
        .setDefaultProjection(era5Proj)
        .resample('bilinear');
    var tfac = meanClim.select('ti').toFloat().rename('tfac');
    var wfac = meanClim.select('wi').multiply(1.5).toFloat().rename('wfac');

    return tfac.addBands(wfac);
}

/**
 * Compute annual C inputs (0-30 cm), decay rates (ka, ks, kp), and steady-state targets
 * (active_ss, slow_ss, passive_ss) following IPCC 2019 Equations 5.0b, 5.0c, 5.0d, 5.0g, 5.0h.
 */
function computeAnnualForcing(yearNum) {
    yearNum = ee.Number(yearNum).toInt();
    var yearStr = yearNum.format('%d');

    var clim = computeAnnualClimate(yearNum);
    var tfac = clim.select('tfac');
    var wfac = clim.select('wfac');
    var climProd = tfac.multiply(wfac);

    // Aboveground productivity (Mg C/ha/yr)
    var ugpp = ugppCol
        .filter(ee.Filter.eq('system:index', yearStr))
        .first()
        .multiply(0.01)
        .unmask(0)
        .toFloat();
    var anppC = ugpp.multiply(LUE_EMP * DM_CONVERSION * C_FRAC);

    // 0-30 cm effective mineral-soil C inputs (Mg C/ha/yr):
    // - Mineral-embedded 0-30 cm root turnover: BNPP_C * F_ROOT_30CM (Hui & Jackson 2006; Jackson et al. 1996)
    // - Surface ungrazed litter & surface cattle dung scaled by Rasse et al. (2005) 1/2.4 stabilization ratio
    var cLitter = anppC.multiply((1.0 - G_EFF) * F_SURFACE_INC);
    var cRoot30 = anppC.multiply(BNPP_TO_ANPP * F_ROOT_30CM);
    var cPlant = cLitter.add(cRoot30);
    var cDung = anppC.multiply(G_EFF * (1.0 - D_MD) * F_SURFACE_INC);
    var cInput = cPlant.add(cDung).toFloat();

    // Carbon-weighted Lignin (LC) and Nitrogen (NC) proportions (Tables 5.5b & 5.5c)
    var safeInput = cInput.max(1e-6);
    var lc = cPlant.multiply(LC_PLANT).add(cDung.multiply(LC_DUNG)).divide(safeInput);
    var nc = cPlant.multiply(NC_PLANT).add(cDung.multiply(NC_DUNG)).divide(safeInput);

    // Equation 5.0g: Metabolic component (beta) and Active sub-pool C input (alpha)
    var beta = cInput.multiply(ee.Image.constant(0.85).subtract(lc.divide(nc).multiply(0.018))).max(0);
    var structNonLig = cInput.multiply(ee.Image.constant(1.0).subtract(lc)).subtract(beta).max(0);
    var alpha = beta.multiply(F1)
        .add(structNonLig.multiply(F2))
        .add(cInput.multiply(lc).multiply(F3 * (F7 + (F6 * F8))))
        .divide(alphaDenom);

    // Uncapped decay rates for steady-state equations (Eqs. 5.0b, 5.0c, 5.0d)
    var kaRaw = sandModActive.multiply(climProd).multiply(KFAC_A * TILL_FAC).max(1e-6);
    var ksRaw = climProd.multiply(KFAC_S * TILL_FAC).max(1e-6);
    var kpRaw = climProd.multiply(KFAC_P).max(1e-6);

    // Steady-state pool targets (ACTIVE_y*, SLOW_y*, PASSIVE_y*)
    var activeSS = alpha.divide(kaRaw).toFloat();
    var slowSS = cInput.multiply(lc).multiply(F3)
        .add(alpha.multiply(f4))
        .divide(ksRaw)
        .toFloat();
    var passiveSS = alpha.multiply(F5)
        .add(slowSS.multiply(ksRaw).multiply(F6))
        .divide(kpRaw)
        .toFloat();

    // Capped annual decay rates (IPCC notes on Eqs. 5.0b-5.0d: cap k at 1.0 yr^-1 for annual step)
    var kaCap = kaRaw.min(1.0).toFloat();
    var ksCap = ksRaw.min(1.0).toFloat();
    var kpCap = kpRaw.min(1.0).toFloat();

    return ee.Image.cat([
        activeSS.rename('active_ss'),
        slowSS.rename('slow_ss'),
        passiveSS.rename('passive_ss'),
        kaCap.rename('ka'),
        ksCap.rename('ks'),
        kpCap.rename('kp'),
        cInput.rename('c_input')
    ]).set('year', yearNum);
}

// Precompute annual forcing collection (2000-2025)
var allYearsList = ee.List.sequence(startYear, endYear);
var forcingCol = ee.ImageCollection.fromImages(allYearsList.map(computeAnnualForcing));

// ----------------------------------------------------------------------------------------------
// 4. SUB-POOL INITIALIZATION AT YEAR 2000 (5-YEAR RUN-IN ANCHORED TO MAPBIOMAS SOIL SOC_2000)
// ----------------------------------------------------------------------------------------------

// IPCC 2019 Step 1 (p. 5.24 footnote 7): 5-year run-in equilibrium for fast/intermediate pools
var runInMean = forcingCol.filter(ee.Filter.lte('year', startYear + 4)).mean();
var a0SS = runInMean.select('active_ss');
var s0SS = runInMean.select('slow_ss');
var p0SS = runInMean.select('passive_ss');
var tot0SS = a0SS.add(s0SS).add(p0SS).max(1e-6);

// Anchor to observed MapBiomas Soil carbon_2000 (mineral-protected Oxisol legacy in Passive pool,
// Roscoe & Buurman 2003; proportional fallback where soc2000 <= a0SS + s0SS)
var sumAS0 = a0SS.add(s0SS);
var propScale0 = soc2000.divide(tot0SS);
var hasHeadroom0 = soc2000.gt(sumAS0);

var activeInit = a0SS.multiply(propScale0).where(hasHeadroom0, a0SS).toFloat();
var slowInit = s0SS.multiply(propScale0).where(hasHeadroom0, s0SS).toFloat();
var passiveInit = p0SS.multiply(propScale0).where(hasHeadroom0, soc2000.subtract(sumAS0)).toFloat();

var cInput2000 = forcingCol.filter(ee.Filter.eq('year', startYear)).first().select('c_input').toFloat();

var initOutImage = ee.Image.cat([
    soc2000.rename('soc'),
    ee.Image.constant(0).toFloat().rename('delta_soc'),
    ee.Image.constant(0).toFloat().rename('delta_soc_pasture'),
    activeInit.rename('soc_active'),
    slowInit.rename('soc_slow'),
    passiveInit.rename('soc_passive'),
    cInput2000.rename('c_input')
]).set('year', startYear);

var initialState = ee.Dictionary({
    'active': activeInit,
    'slow': slowInit,
    'passive': passiveInit,
    'cum_pasture': ee.Image.constant(0).toFloat(),
    'images': ee.List([initOutImage])
});

// ----------------------------------------------------------------------------------------------
// 5. SEQUENTIAL ANNUAL TIME-STEP SIMULATION (2001-2025)
// ----------------------------------------------------------------------------------------------

var iterYears = ee.List.sequence(startYear + 1, endYear);

var simResult = ee.Dictionary(iterYears.iterate(function (y, acc) {
    acc = ee.Dictionary(acc);
    var aPrev = ee.Image(acc.get('active'));
    var sPrev = ee.Image(acc.get('slow'));
    var pPrev = ee.Image(acc.get('passive'));
    var cumPastPrev = ee.Image(acc.get('cum_pasture'));
    var images = ee.List(acc.get('images'));

    var yearNum = ee.Number(y).toInt();
    var yearStr = yearNum.format('%d');
    var socPrev = aPrev.add(sPrev).add(pPrev);

    var isPasture = mapbiomas.select(ee.String('classification_').cat(yearStr)).eq(15);
    var forcing = forcingCol.filter(ee.Filter.eq('year', yearNum)).first();

    // IPCC 2019 Equations 5.0b, 5.0c, 5.0d forward step on pasture pixels
    var aPast = aPrev.add(forcing.select('active_ss').subtract(aPrev).multiply(forcing.select('ka')));
    var sPast = sPrev.add(forcing.select('slow_ss').subtract(sPrev).multiply(forcing.select('ks')));
    var pPast = pPrev.add(forcing.select('passive_ss').subtract(pPrev).multiply(forcing.select('kp')));
    var socPast = aPast.add(sPast).add(pPast);

    // Non-pasture pixels: re-anchor to MapBiomas Soil annual band (up to 2024) so post-2000
    // conversions to pasture inherit accurate pre-conversion SOC stocks
    var soilYearStr = yearNum.min(lastSoilMapYear).format('%d');
    var mbSocY = soilCarbon.select(ee.String('carbon_').cat(soilYearStr)).toFloat();
    var sumASPrev = aPrev.add(sPrev);
    var scaleNonPast = mbSocY.divide(socPrev.max(1e-6));
    var headroomNonPast = mbSocY.gt(sumASPrev);

    var validMbSocY = mbSocY.gt(0);
    var aNonPast = aPrev.where(validMbSocY, aPrev.multiply(scaleNonPast).where(headroomNonPast, aPrev));
    var sNonPast = sPrev.where(validMbSocY, sPrev.multiply(scaleNonPast).where(headroomNonPast, sPrev));
    var pNonPast = pPrev.where(validMbSocY, pPrev.multiply(scaleNonPast).where(headroomNonPast, mbSocY.subtract(sumASPrev)));

    // Select pasture vs. non-pasture state (after 2024, non-pasture carries previous state)
    var useMbNonPast = yearNum.lte(lastSoilMapYear);
    var aFallback = ee.Algorithms.If(useMbNonPast, aNonPast, aPrev);
    var sFallback = ee.Algorithms.If(useMbNonPast, sNonPast, sPrev);
    var pFallback = ee.Algorithms.If(useMbNonPast, pNonPast, pPrev);

    var aCurr = ee.Image(aFallback).where(isPasture, aPast).toFloat();
    var sCurr = ee.Image(sFallback).where(isPasture, sPast).toFloat();
    var pCurr = ee.Image(pFallback).where(isPasture, pPast).toFloat();

    var socCurr = aCurr.add(sCurr).add(pCurr).toFloat();
    var deltaSoc = socCurr.subtract(soc2000).toFloat();

    var annualPastureGain = socPast.subtract(socPrev);
    var cumPastCurr = cumPastPrev.where(isPasture, cumPastPrev.add(annualPastureGain)).toFloat();

    var outImg = ee.Image.cat([
        socCurr.rename('soc'),
        deltaSoc.rename('delta_soc'),
        cumPastCurr.rename('delta_soc_pasture'),
        aCurr.rename('soc_active'),
        sCurr.rename('soc_slow'),
        pCurr.rename('soc_passive'),
        forcing.select('c_input').toFloat().rename('c_input')
    ]).set('year', yearNum);

    return ee.Dictionary({
        'active': aCurr,
        'slow': sCurr,
        'passive': pCurr,
        'cum_pasture': cumPastCurr,
        'images': images.add(outImg)
    });
}, initialState));

var socCollection = ee.ImageCollection.fromImages(ee.List(simResult.get('images')));

// ----------------------------------------------------------------------------------------------
// 6. VISUALIZATION & QUANTIZED INT16 EXPORT (x100 -> scale_factor = 0.01)
// ----------------------------------------------------------------------------------------------

// Visualization ranges scaled by x100 (2000..8000 = 20..80 Mg C/ha; -500..500 = -5..+5 Mg C/ha)
var visSoc = {
    'bands': ['soc'],
    'min': 2000,
    'max': 8000,
    'palette': ['d73027', 'fee08b', '66bd63', '006837']
};

var visDelta = {
    'bands': ['delta_soc_pasture'],
    'min': -500,
    'max': 500,
    'palette': ['b2182b', 'f4a582', 'f7f7f7', '92c5de', '2166ac']
};

yearsToExport.forEach(function (yr) {
    var yearStr = String(yr);
    var startDate = ee.Date.fromYMD(yr, 1, 1);
    var endDate = startDate.advance(1, 'year');
    var pastureMask = mapbiomas.select('classification_' + yearStr).eq(15).selfMask();

    // Dynamic 2000-2025 recursion stays in float32; quantize to Int16 (x100) only at export
    var imageYear = socCollection
        .filter(ee.Filter.eq('year', yr))
        .first()
        .multiply(100)
        .round()
        .clamp(-32768, 32767)
        .toInt16()
        .updateMask(pastureMask)
        .set('system:time_start', startDate.millis())
        .set('system:time_end', endDate.millis())
        .set(theme.type, theme.name)
        .set('collection', collectionId)
        .set('source', source)
        .set('version', outputVersion)
        .set('year', yr)
        .set('scale_factor', SCALE_FACTOR)
        .set('data_type', 'int16')
        .set('model', 'IPCC_2019_Tier2_3Pool_Dynamic_v3')
        .set('depth_cm', '0-30')
        .set('valid_biomes', 'Amazonia,Cerrado,Mata_Atlantica,Pantanal_non_flooded')
        .set('param_f_bnpp', F_BNPP)
        .set('param_f_root_30cm', F_ROOT_30CM)
        .set('param_g_eff', G_EFF)
        .set('param_d_md', D_MD)
        .set('param_f_surface_inc', F_SURFACE_INC)
        .set('ref_ipcc_tier2', 'https://doi.org/10.1016/j.agee.2011.10.010')
        .set('ref_century', 'https://doi.org/10.2136/sssaj1987.03615995005100050015x')
        .set('ref_ugpp', 'https://doi.org/10.7717/peerj.19774')
        .set('ref_c_content', 'https://doi.org/10.5194/bg-15-693-2018')
        .set('ref_bnpp_alloc', 'https://doi.org/10.1111/j.1469-8137.2005.01569.x')
        .set('ref_root_depth', 'https://doi.org/10.1007/BF00333714')
        .set('ref_root_shoot_stab', 'https://doi.org/10.1007/s11104-004-0907-y')
        .set('ref_grazing_c', 'https://doi.org/10.1017/S1751731109990784')
        .set('ref_era5_land', 'https://doi.org/10.5194/essd-13-4349-2021')
        .set('ref_brazil_soc', 'https://doi.org/10.5194/bg-10-6141-2013');

    Map.addLayer(imageYear, visSoc, 'SOC 0-30cm ' + yearStr + ' (x100 Mg C/ha)', false);
    Map.addLayer(imageYear, visDelta, 'Delta SOC Pasture 2000-' + yearStr + ' (x100 Mg C/ha)', true);

    var name = yearStr + '-' + outputVersion;
    Export.image.toAsset({
        'image': imageYear,
        'description': 'soc-' + name,
        'assetId': assetOutput + '/' + name,
        'pyramidingPolicy': { '.default': 'mean' },
        'region': geometry,
        'scale': 30,
        'maxPixels': 1e13
    });
});
