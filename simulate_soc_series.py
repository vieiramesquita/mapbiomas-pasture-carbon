"""
End-to-end GEE server-side verification & multi-biome validation of export_pasture_soc_series.js (v3):
IPCC (2019 Refinement) Tier 2 Three-Pool Dynamic SOC Model (0-30 cm, 2000-2025)
coupled with GPW uGPP, MapBiomas LULC Col. 11, MapBiomas Soil Col. 3, and ERA5-Land.

Version 3 (Pure Biophysical Formulation — Validated for Amazonia, Cerrado, Mata Atlantica, Pantanal):
  - Flux-consistent belowground C input: BNPP_C = ANPP_C * (0.45 / 0.55) * F_ROOT_30CM
    (Hui & Jackson 2006; IPCC 2019 Table 11.1a RS=0.80; Jackson et al. 1996 beta=0.972).
  - Root-vs-shoot mineral stabilization: F_SURFACE_INC = 1 / 2.4 (0.4167) applied to un-incorporated
    surface litter and surface-deposited cattle dung (Rasse, Rumpel & Dignac 2005; Jackson et al. 2017).

Outputs (100% reproducible via GEE):
  1. Annual 2000-2025 series + 150-m paddock buffer + counterfactual 60% degradation test at Goiania control point.
  2. Expanded 4-biome validation (8 major Brazilian livestock regions, up to 50 persistent class-15 pasture
     pixels per region = up to 400 pixels total, seed=42), including independent comparison of pure theoretical
     equilibrium SS_00 vs. observed MapBiomas Soil SOC_2000.
  3. Cross-validation of 25-year dSOC against official MapBiomas Col. 9 Pasture Quality (Degradation) classes
     (1 = Severely degraded, 2 = Moderately degraded, 3 = Non-degraded / high vigor).
"""

import math
import statistics
import ee

LON = -49.271476
LAT = -16.602731
START_YEAR = 2000
END_YEAR = 2025
LAST_SOIL_MAP_YEAR = 2024

# Biophysical & IPCC 2019 Tier 2 parameters (identical to export_pasture_soc_series.js v3)
LUE_EMP = 0.50
DM_CONVERSION = 2.30
C_FRAC = 0.43

F_BNPP = 0.45
BNPP_TO_ANPP = F_BNPP / (1.0 - F_BNPP)       # 0.8182 (Hui & Jackson 2006; IPCC Table 11.1a RS=0.80)
BETA_ROOT = 0.972
F_ROOT_30CM = 1.0 - (BETA_ROOT ** 30)        # 0.5734 (Jackson et al. 1996)

G_EFF = 0.45
D_MD = 0.55
F_SURFACE_INC = 1.0 / 2.4                    # 0.4167 (Rasse, Rumpel & Dignac 2005)

TILL_FAC = 1.0
T_MAX = 45.0
T_OPT = 33.69
TA = 0.20
TB = 2.63
W_INT = 0.2129
W_S = 1.331
W_QUAD = 0.2413

KFAC_A = 7.4
KFAC_S = 0.209
KFAC_P = 0.00689

F1 = 0.378
F2 = 0.368
F3 = 0.455
F5 = 0.0855
F6 = 0.0504
F7 = 0.42
F8 = 0.45

LC_PLANT = 0.049 / C_FRAC
NC_PLANT = 0.0126 / C_FRAC
C_DUNG_FRAC = 19.0 * 0.023
LC_DUNG = 0.09 / C_DUNG_FRAC
NC_DUNG = 1.0 / 19.0

# 8 livestock sub-regions spanning the 4 primary tropical C4 pasture biomes (lat/lon boxes)
VALIDATION_REGIONS = [
    ("Amazonia",       "RO (Arco Rondonia)",        [-63.5, -11.8, -61.0,  -9.5]),
    ("Amazonia",       "PA (Sudeste Para)",         [-51.0,  -8.5, -48.5,  -6.0]),
    ("Cerrado",        "GO (Centro Goiano arg.)",   [-50.5, -17.5, -48.0, -15.0]),
    ("Cerrado",        "MT (Centro-Sul arg.)",      [-55.5, -16.5, -53.0, -14.0]),
    ("Cerrado",        "MS (Bacia Parana aren.)",   [-54.5, -21.5, -52.0, -19.0]),
    ("Mata_Atlantica", "MG/RJ/SP (Sudeste)",        [-46.0, -23.0, -42.0, -19.5]),
    ("Mata_Atlantica", "BA/ES (Sul BA / Norte ES)", [-40.8, -18.5, -39.2, -15.5]),
    ("Pantanal",       "MS/MT (Past. cult. cl.15)", [-57.8, -21.0, -54.8, -16.2]),
]


def init_ee() -> None:
    try:
        ee.Initialize()
    except Exception:
        ee.Initialize(project="mapbiomas-brazil")


def build_gee_soc_v3(anpp_post2005_mult: float = 1.0) -> tuple[ee.ImageCollection, ee.Image]:
    """Build exact server-side GEE graph matching export_pasture_soc_series.js (v3).
    Optionally apply `anpp_post2005_mult` (< 1.0) after 2005 for counterfactual degradation tests.
    """
    mapbiomas = ee.Image(
        "projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3"
    )
    soil_carbon = ee.Image(
        "projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_carbon_v1"
    )
    sand_col = ee.ImageCollection(
        "projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_sand_fraction_v1"
    )
    ugpp_col = ee.ImageCollection("projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m")
    era5_monthly = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
    era5_proj = era5_monthly.first().select("temperature_2m").projection()

    sand = (
        sand_col.filter(
            ee.Filter.inList(
                "system:index",
                ["sand_fraction_000_010_v1", "sand_fraction_010_020_v1", "sand_fraction_020_030_v1"],
            )
        )
        .mean()
        .multiply(0.01)
        .toFloat()
    )
    sand_mod_active = sand.multiply(0.75).add(0.25).toFloat()
    f4 = ee.Image.constant(1.0 - F5 - 0.17).subtract(sand.multiply(0.68)).toFloat()
    alpha_denom = ee.Image.constant(1.0 - (F5 * F8)).subtract(f4.multiply(F7 + (F6 * F8))).toFloat()
    soc2000_raw = soil_carbon.select("carbon_2000").toFloat()
    soc2000 = soc2000_raw.updateMask(soc2000_raw.gt(0))

    def compute_annual_climate(year_num):
        year_num = ee.Number(year_num).toInt()
        start_date = ee.Date.fromYMD(year_num, 1, 1)
        year_era = era5_monthly.filterDate(start_date, start_date.advance(1, "year"))

        def monthly_fn(m_img):
            temp_c = m_img.select("temperature_2m").subtract(273.15)
            x = ee.Image.constant(T_MAX).subtract(temp_c).divide(T_MAX - T_OPT).max(0)
            ti = (
                x.pow(TA)
                .multiply(ee.Image.constant(1.0).subtract(x.pow(TB)).multiply(TA / TB).exp())
                .where(temp_c.gt(T_MAX), 0.0)
                .rename("ti")
            )
            precip = m_img.select("total_precipitation_sum").max(0)
            pet = m_img.select("potential_evaporation_sum").abs().max(1e-6)
            mappet = precip.divide(pet).min(1.25)
            wi = mappet.multiply(W_S).add(W_INT).subtract(mappet.pow(2).multiply(W_QUAD)).rename("wi")
            return ti.addBands(wi)

        mean_clim_raw = year_era.map(monthly_fn).mean().setDefaultProjection(era5_proj)
        mean_clim = (
            mean_clim_raw.unmask(mean_clim_raw.focalMean(2, "square", "pixels"))
            .setDefaultProjection(era5_proj)
            .resample("bilinear")
        )
        tfac = mean_clim.select("ti").toFloat().rename("tfac")
        wfac = mean_clim.select("wi").multiply(1.5).toFloat().rename("wfac")
        return tfac.addBands(wfac)

    def compute_annual_forcing(year_num):
        year_num = ee.Number(year_num).toInt()
        year_str = year_num.format("%d")
        clim = compute_annual_climate(year_num)
        clim_prod = clim.select("tfac").multiply(clim.select("wfac"))

        ugpp = ugpp_col.filter(ee.Filter.eq("system:index", year_str)).first().multiply(0.01).unmask(0).toFloat()
        anpp_dm = ugpp.multiply(LUE_EMP * DM_CONVERSION).toFloat()
        if anpp_post2005_mult != 1.0:
            mult_img = ee.Image.constant(
                ee.Algorithms.If(year_num.gt(2005), anpp_post2005_mult, 1.0)
            ).toFloat()
            anpp_dm = anpp_dm.multiply(mult_img)
        anpp_c = anpp_dm.multiply(C_FRAC)

        # v3 effective mineral-soil C inputs (0-30 cm)
        c_litter = anpp_c.multiply((1.0 - G_EFF) * F_SURFACE_INC)
        c_root30 = anpp_c.multiply(BNPP_TO_ANPP * F_ROOT_30CM)
        c_plant = c_litter.add(c_root30)
        c_dung = anpp_c.multiply(G_EFF * (1.0 - D_MD) * F_SURFACE_INC)
        c_input = c_plant.add(c_dung).toFloat()

        safe_input = c_input.max(1e-6)
        lc = c_plant.multiply(LC_PLANT).add(c_dung.multiply(LC_DUNG)).divide(safe_input)
        nc = c_plant.multiply(NC_PLANT).add(c_dung.multiply(NC_DUNG)).divide(safe_input)

        beta = c_input.multiply(ee.Image.constant(0.85).subtract(lc.divide(nc).multiply(0.018))).max(0)
        struct_non_lig = c_input.multiply(ee.Image.constant(1.0).subtract(lc)).subtract(beta).max(0)
        alpha = (
            beta.multiply(F1)
            .add(struct_non_lig.multiply(F2))
            .add(c_input.multiply(lc).multiply(F3 * (F7 + (F6 * F8))))
            .divide(alpha_denom)
        )

        ka_raw = sand_mod_active.multiply(clim_prod).multiply(KFAC_A * TILL_FAC).max(1e-6)
        ks_raw = clim_prod.multiply(KFAC_S * TILL_FAC).max(1e-6)
        kp_raw = clim_prod.multiply(KFAC_P).max(1e-6)

        active_ss = alpha.divide(ka_raw).toFloat()
        slow_ss = c_input.multiply(lc).multiply(F3).add(alpha.multiply(f4)).divide(ks_raw).toFloat()
        passive_ss = alpha.multiply(F5).add(slow_ss.multiply(ks_raw).multiply(F6)).divide(kp_raw).toFloat()

        return ee.Image.cat([
            active_ss.rename("active_ss"),
            slow_ss.rename("slow_ss"),
            passive_ss.rename("passive_ss"),
            ka_raw.min(1.0).toFloat().rename("ka"),
            ks_raw.min(1.0).toFloat().rename("ks"),
            kp_raw.min(1.0).toFloat().rename("kp"),
            c_input.rename("c_input"),
            anpp_dm.rename("anpp_dm"),
        ]).set("year", year_num)

    forcing_col = ee.ImageCollection.fromImages(ee.List.sequence(START_YEAR, END_YEAR).map(compute_annual_forcing))

    run_in = forcing_col.filter(ee.Filter.lte("year", START_YEAR + 4)).mean()
    a0_ss = run_in.select("active_ss")
    s0_ss = run_in.select("slow_ss")
    p0_ss = run_in.select("passive_ss")
    tot0_ss = a0_ss.add(s0_ss).add(p0_ss).max(1e-6)

    sum_as0 = a0_ss.add(s0_ss)
    prop_scale0 = soc2000.divide(tot0_ss)
    has_headroom0 = soc2000.gt(sum_as0)

    active_init = a0_ss.multiply(prop_scale0).where(has_headroom0, a0_ss).toFloat()
    slow_init = s0_ss.multiply(prop_scale0).where(has_headroom0, s0_ss).toFloat()
    passive_init = p0_ss.multiply(prop_scale0).where(has_headroom0, soc2000.subtract(sum_as0)).toFloat()

    f2000 = forcing_col.filter(ee.Filter.eq("year", START_YEAR)).first()
    init_out = ee.Image.cat([
        soc2000.rename("soc"),
        ee.Image.constant(0).toFloat().rename("delta_soc"),
        ee.Image.constant(0).toFloat().rename("delta_soc_pasture"),
        active_init.rename("soc_active"),
        slow_init.rename("soc_slow"),
        passive_init.rename("soc_passive"),
        f2000.select("c_input").toFloat().rename("c_input"),
        f2000.select("anpp_dm").toFloat().rename("anpp_dm"),
    ]).set("year", START_YEAR)

    init_state = ee.Dictionary({
        "active": active_init,
        "slow": slow_init,
        "passive": passive_init,
        "cum_pasture": ee.Image.constant(0).toFloat(),
        "images": ee.List([init_out]),
    })

    def step_fn(y, acc):
        acc = ee.Dictionary(acc)
        a_prev = ee.Image(acc.get("active"))
        s_prev = ee.Image(acc.get("slow"))
        p_prev = ee.Image(acc.get("passive"))
        cum_past_prev = ee.Image(acc.get("cum_pasture"))
        images = ee.List(acc.get("images"))

        year_num = ee.Number(y).toInt()
        year_str = year_num.format("%d")
        soc_prev = a_prev.add(s_prev).add(p_prev)

        is_pasture = mapbiomas.select(ee.String("classification_").cat(year_str)).eq(15)
        forcing = forcing_col.filter(ee.Filter.eq("year", year_num)).first()

        a_past = a_prev.add(forcing.select("active_ss").subtract(a_prev).multiply(forcing.select("ka")))
        s_past = s_prev.add(forcing.select("slow_ss").subtract(s_prev).multiply(forcing.select("ks")))
        p_past = p_prev.add(forcing.select("passive_ss").subtract(p_prev).multiply(forcing.select("kp")))
        soc_past = a_past.add(s_past).add(p_past)

        soil_year_str = year_num.min(LAST_SOIL_MAP_YEAR).format("%d")
        mb_soc_y = soil_carbon.select(ee.String("carbon_").cat(soil_year_str)).toFloat()
        sum_as_prev = a_prev.add(s_prev)
        scale_non_past = mb_soc_y.divide(soc_prev.max(1e-6))
        headroom_non_past = mb_soc_y.gt(sum_as_prev)

        valid_mb_soc_y = mb_soc_y.gt(0)
        a_non_past = a_prev.where(valid_mb_soc_y, a_prev.multiply(scale_non_past).where(headroom_non_past, a_prev))
        s_non_past = s_prev.where(valid_mb_soc_y, s_prev.multiply(scale_non_past).where(headroom_non_past, s_prev))
        p_non_past = p_prev.where(valid_mb_soc_y, p_prev.multiply(scale_non_past).where(headroom_non_past, mb_soc_y.subtract(sum_as_prev)))

        use_mb = year_num.lte(LAST_SOIL_MAP_YEAR)
        a_fb = ee.Algorithms.If(use_mb, a_non_past, a_prev)
        s_fb = ee.Algorithms.If(use_mb, s_non_past, s_prev)
        p_fb = ee.Algorithms.If(use_mb, p_non_past, p_prev)

        a_curr = ee.Image(a_fb).where(is_pasture, a_past).toFloat()
        s_curr = ee.Image(s_fb).where(is_pasture, s_past).toFloat()
        p_curr = ee.Image(p_fb).where(is_pasture, p_past).toFloat()

        soc_curr = a_curr.add(s_curr).add(p_curr).toFloat()
        delta_soc = soc_curr.subtract(soc2000).toFloat()
        cum_past_curr = cum_past_prev.where(is_pasture, cum_past_prev.add(soc_past.subtract(soc_prev))).toFloat()

        out_img = ee.Image.cat([
            soc_curr.rename("soc"),
            delta_soc.rename("delta_soc"),
            cum_past_curr.rename("delta_soc_pasture"),
            a_curr.rename("soc_active"),
            s_curr.rename("soc_slow"),
            p_curr.rename("soc_passive"),
            forcing.select("c_input").toFloat().rename("c_input"),
            forcing.select("anpp_dm").toFloat().rename("anpp_dm"),
        ]).set("year", year_num)

        return ee.Dictionary({
            "active": a_curr,
            "slow": s_curr,
            "passive": p_curr,
            "cum_pasture": cum_past_curr,
            "images": images.add(out_img),
        })

    sim_res = ee.Dictionary(ee.List.sequence(START_YEAR + 1, END_YEAR).iterate(step_fn, init_state))
    soc_col = ee.ImageCollection.fromImages(ee.List(sim_res.get("images")))

    # Diagnostics summary image (2000 vs 2025 + 5-yr forcing means + sand + MapBiomas Pasture Quality 2023)
    img00 = soc_col.filter(ee.Filter.eq("year", START_YEAR)).first()
    img25 = soc_col.filter(ee.Filter.eq("year", END_YEAR)).first()
    last5 = forcing_col.filter(ee.Filter.gte("year", END_YEAR - 4)).mean()
    pq = ee.Image("projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_pasture_quality_v1")

    summary_img = ee.Image.cat([
        img00.select("soc").rename("soc00"),
        img25.select("soc").rename("soc25"),
        img25.select("delta_soc_pasture").rename("dsoc25"),
        img25.select("soc_active").subtract(img00.select("soc_active")).rename("dA"),
        img25.select("soc_slow").subtract(img00.select("soc_slow")).rename("dS"),
        img25.select("soc_passive").subtract(img00.select("soc_passive")).rename("dP"),
        tot0_ss.rename("SS00"),
        run_in.select("anpp_dm").rename("anpp00_04"),
        last5.select("anpp_dm").rename("anpp21_25"),
        img25.select("anpp_dm").rename("anpp25"),
        img25.select("c_input").rename("cin25"),
        sand.rename("sand"),
        pq.select("pasture_quality_2023").rename("pq23"),
    ])
    return soc_col, summary_img


def run_goiania_benchmark(soc_col: ee.ImageCollection, summary_img: ee.Image) -> None:
    pt = ee.Geometry.Point([LON, LAT])
    buf = pt.buffer(150)

    year_bands = []
    for y in range(START_YEAR, END_YEAR + 1):
        img = soc_col.filter(ee.Filter.eq("year", y)).first()
        for b in ["anpp_dm", "c_input", "soc_active", "soc_slow", "soc_passive", "soc", "delta_soc_pasture"]:
            year_bands.append(img.select(b).rename(f"{b}_{y}"))
    vals = ee.Image.cat(year_bands).reduceRegion(ee.Reducer.first(), pt, 30).getInfo()

    print(f"=== 1. GOIANIA CONTROL POINT ({LON}, {LAT}) — v3 FULL SERIES (2000-2025) ===", flush=True)
    header = (
        f"{'Year':<5} {'ANPP_DM':>8} {'C_in_30':>8} | "
        f"{'Active':>7} {'Slow':>7} {'Passive':>8} | {'SOC_tot':>8} {'dSOC_past':>10}"
    )
    print(header, flush=True)
    print("-" * len(header), flush=True)
    for y in range(START_YEAR, END_YEAR + 1):
        print(
            f"{y:<5} {vals[f'anpp_dm_{y}']:>8.2f} {vals[f'c_input_{y}']:>8.2f} | "
            f"{vals[f'soc_active_{y}']:>7.2f} {vals[f'soc_slow_{y}']:>7.2f} {vals[f'soc_passive_{y}']:>8.2f} | "
            f"{vals[f'soc_{y}']:>8.2f} {vals[f'delta_soc_pasture_{y}']:>+10.2f}",
            flush=True,
        )

    # 150-m buffer (heterogeneous managed paddock)
    buf_reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.stdDev(), "", True)
        .combine(ee.Reducer.minMax(), "", True)
        .combine(ee.Reducer.count(), "", True)
    )
    bstats = summary_img.select(["anpp25", "cin25", "soc25", "dsoc25"]).reduceRegion(buf_reducer, buf, 30).getInfo()
    print("\n--- 150-m Buffer around Goiania Control Point (2025, 30-m pixels) ---", flush=True)
    for k, lbl in [("anpp25", "ANPP_DM (t MS/ha)"), ("cin25", "C_in 0-30cm (Mg C/ha)"),
                   ("soc25", "SOC 2025 (Mg C/ha)"), ("dsoc25", "dSOC 2000-25 (Mg C/ha)")]:
        print(
            f"  {lbl:<24}: mean={bstats[f'{k}_mean']:+.2f} +/- {bstats[f'{k}_stdDev']:.2f} "
            f"[{bstats[f'{k}_min']:+.2f} .. {bstats[f'{k}_max']:+.2f}] (N={bstats[f'{k}_count']})",
            flush=True,
        )

    # Counterfactual 60% severe degradation after 2005
    _, cf_summary = build_gee_soc_v3(anpp_post2005_mult=0.40)
    cf = cf_summary.select(["soc00", "soc25", "dsoc25"]).reduceRegion(ee.Reducer.first(), pt, 30).getInfo()
    pct = 100.0 * cf["dsoc25"] / cf["soc00"]
    print(
        f"\n--- Counterfactual Severe Degradation (-60% ANPP after 2005) at Goiania ---\n"
        f"  SOC_2000={cf['soc00']:.2f} -> SOC_2025={cf['soc25']:.2f} Mg C/ha "
        f"(dSOC={cf['dsoc25']:+.2f} Mg C/ha | {pct:+.1f}% | {cf['dsoc25']/25.0:+.2f} Mg C/ha/yr)\n",
        flush=True,
    )


def run_4biome_validation(summary_img: ee.Image) -> None:
    mb = ee.Image(
        "projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3"
    )
    pers_past = (
        mb.select("classification_2000")
        .eq(15)
        .And(mb.select("classification_2010").eq(15))
        .And(mb.select("classification_2020").eq(15))
        .And(mb.select("classification_2025").eq(15))
        .selfMask()
        .rename("mask")
    )

    print("=== 2. EXPANDED 4-BIOME GEE VALIDATION (PERSISTENT PASTURE CL.15, 2000-2025, seed=42) ===", flush=True)
    hdr = (
        f"{'Biome / Region':<34} {'N':>3} | {'Sand':>4} {'ANPP00':>6} {'ANPP25':>6} {'Cin25':>5} | "
        f"{'SOC00':>5} {'SS00':>5} {'Err%':>5} | {'SOC25':>5} {'dSOC':>6} {'SD':>4} {'Rate':>5} | "
        f"{'dA+dS':>6} {'dP':>6} | {'Neg%':>5} | {'LowTerc':>8} {'HiTerc':>8}"
    )
    print(hdr, flush=True)
    print("-" * len(hdr), flush=True)

    all_rows = []
    by_biome = {}

    for biome, label, bbox in VALIDATION_REGIONS:
        geom = ee.Geometry.Rectangle(bbox)
        fc = pers_past.sample(region=geom, scale=100, numPixels=1200, seed=42, geometries=True).limit(50)
        feats = summary_img.reduceRegions(collection=fc, reducer=ee.Reducer.first(), scale=30).getInfo()["features"]
        props = [f["properties"] for f in feats if f["properties"].get("soc00") is not None]
        for p in props:
            p["biome"] = biome
            p["region"] = label
        all_rows.extend(props)
        by_biome.setdefault(biome, []).extend(props)

        _print_row(f"{biome[:6]}: {label}", props)

    print("-" * len(hdr), flush=True)
    print("AGGREGATED BY BIOME:", flush=True)
    for biome, rows in by_biome.items():
        _print_row(f"TOTAL {biome}", rows)
    print("-" * len(hdr), flush=True)
    _print_row("ALL 4 TROPICAL BIOMES", all_rows)

    # 3. Cross-validation against MapBiomas Col. 9 Pasture Quality (2023)
    print("\n=== 3. CROSS-VALIDATION VS. MAPBIOMAS COL. 9 PASTURE QUALITY (2023) ===", flush=True)
    pq_labels = {
        1: "1 - Severamente Degradada",
        2: "2 - Moderadamente Degradada",
        3: "3 - Nao Degradada (Alto Vigor)",
    }
    print(
        f"{'Classe MapBiomas Pasture Quality (2023)':<34} {'N':>4} | {'ANPP25':>6} {'Cin25':>5} | "
        f"{'SOC00':>5} {'SS00':>5} {'SOC25':>5} | {'dSOC':>6} {'SD':>5} {'Rate/yr':>7} | {'Neg%':>5}",
        flush=True,
    )
    print("-" * 112, flush=True)
    for code, lbl in pq_labels.items():
        sub = [p for p in all_rows if p.get("pq23") == code]
        if not sub:
            print(f"{lbl:<34}    0 | NO PIXELS", flush=True)
            continue
        n = len(sub)
        avg = lambda k: sum(p[k] for p in sub) / n
        ds = [p["dsoc25"] for p in sub]
        sd = statistics.stdev(ds) if n > 1 else 0.0
        neg_pct = 100.0 * sum(1 for v in ds if v < 0) / n
        print(
            f"{lbl:<34} {n:>4} | {avg('anpp21_25'):>6.2f} {avg('cin25'):>5.2f} | "
            f"{avg('soc00'):>5.1f} {avg('SS00'):>5.1f} {avg('soc25'):>5.1f} | "
            f"{avg('dsoc25'):>+6.2f} {sd:>5.2f} {avg('dsoc25')/25.0:>+7.3f} | {neg_pct:>4.0f}%",
            flush=True,
        )


def _print_row(name: str, props: list[dict]) -> None:
    n = len(props)
    if n == 0:
        print(f"{name:<34}   0 | NO SAMPLES", flush=True)
        return
    avg = lambda k: sum(p[k] for p in props) / n
    ds = [p["dsoc25"] for p in props]
    sd = statistics.stdev(ds) if n > 1 else 0.0
    neg_pct = 100.0 * sum(1 for v in ds if v < 0) / n
    soc00 = avg("soc00")
    ss00 = avg("SS00")
    err_pct = 100.0 * (ss00 - soc00) / soc00

    sp = sorted(props, key=lambda p: p["anpp21_25"])
    k = max(1, n // 3)
    low_t = sum(p["dsoc25"] for p in sp[:k]) / k
    hi_t = sum(p["dsoc25"] for p in sp[-k:]) / k
    print(
        f"{name:<34} {n:>3} | {avg('sand'):>4.2f} {avg('anpp00_04'):>6.2f} {avg('anpp21_25'):>6.2f} {avg('cin25'):>5.2f} | "
        f"{soc00:>5.1f} {ss00:>5.1f} {err_pct:>+4.0f}% | {avg('soc25'):>5.1f} {avg('dsoc25'):>+6.2f} {sd:>4.1f} {avg('dsoc25')/25.0:>+5.2f} | "
        f"{avg('dA')+avg('dS'):>+6.2f} {avg('dP'):>+6.2f} | {neg_pct:>4.0f}% | {low_t:>+8.2f} {hi_t:>+8.2f}",
        flush=True,
    )


def main() -> None:
    init_ee()
    soc_col, summary_img = build_gee_soc_v3()
    run_goiania_benchmark(soc_col, summary_img)
    run_4biome_validation(summary_img)


if __name__ == "__main__":
    main()
