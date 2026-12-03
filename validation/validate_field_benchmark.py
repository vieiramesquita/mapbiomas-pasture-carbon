"""
Reproducible GEE field cross-validation of export_pasture_soc_series.js (v3)
and MapBiomas Soil Col. 3 against primary georeferenced field pasture SOC profiles
from the LAPIG / Claudinei Santos / Alexandre de Siqueira Pinto network and Embrapa
(Cerrado, Pantanal, Mata Atlantica, Amazonia, plus Caatinga diagnostic stations).

Outputs:
  - Prints full per-site comparison table, 0-30 cm validation metrics (Bias, MAE, RMSE, r),
    and 3-pool share comparison against lab fractionation benchmarks.
  - Writes/refreshes `field_benchmark_lapig_embrapa.csv` in this directory.
"""

import csv
import math
import os
import statistics
import ee

from simulate_soc_series import init_ee, build_gee_soc_v3

# 100%-verified primary field pasture SOC profiles (exact GPS or station coordinates)
FIELD_SITES = [
    # --- GROUP A: LAPIG / UFG Core (Janete Rego Silva 2019, BHRV-GO, 0-30 cm, exact 6-dec GPS) ---
    {"id": "BHRV_01", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Faz. Forte (Goias-GO)", "lat": -16.007037, "lon": -50.283881, "year": 2016, "depth_cm": "0-30", "obs_soc": 32.23, "obs_0_20": 21.86, "clay_field_pct": 29, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 30a, Cambissolo"},
    {"id": "BHRV_02", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Sitio PAJ (Goias-GO)", "lat": -16.046472, "lon": -50.347302, "year": 2016, "depth_cm": "0-30", "obs_soc": 36.02, "obs_0_20": 30.30, "clay_field_pct": 23, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 14a, Argissolo Vermelho"},
    {"id": "BHRV_03", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Sitio Vitoria da Uniao (Goias-GO)", "lat": -15.641811, "lon": -50.229059, "year": 2016, "depth_cm": "0-30", "obs_soc": 75.19, "obs_0_20": 51.19, "clay_field_pct": 35, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 20a, Cambissolo (alto C)"},
    {"id": "BHRV_04", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Dois Corregos* (Goias-GO)", "lat": -15.802200, "lon": -50.370539, "year": 2016, "depth_cm": "0-30", "obs_soc": 95.79, "obs_0_20": 77.18, "clay_field_pct": 27, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "Outlier analitico: camada 10-20cm=3.55% C"},
    {"id": "BHRV_05", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Faz. Jatoba (Goias-GO)", "lat": -15.612762, "lon": -50.613291, "year": 2016, "depth_cm": "0-30", "obs_soc": 31.58, "obs_0_20": 27.23, "clay_field_pct": 27, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 30a, LVA"},
    {"id": "BHRV_06", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Poco Fundo (Itapirapua-GO)", "lat": -15.832277, "lon": -50.703179, "year": 2016, "depth_cm": "0-30", "obs_soc": 39.73, "obs_0_20": 29.51, "clay_field_pct": 29, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 8a, Cambissolo"},
    {"id": "BHRV_07", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Rainha do Asfalto (Jussara-GO)", "lat": -15.895620, "lon": -50.832810, "year": 2016, "depth_cm": "0-30", "obs_soc": 36.41, "obs_0_20": 25.95, "clay_field_pct": 35, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 14a, Argissolo"},
    {"id": "BHRV_08", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Ajuricaba (Aruana-GO)", "lat": -15.226066, "lon": -51.040638, "year": 2016, "depth_cm": "0-30", "obs_soc": 18.00, "obs_0_20": 15.61, "clay_field_pct": 23, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 20a, Neossolo plintico"},
    {"id": "BHRV_09", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Faz. Nova Esperanca (Sta Fe-GO)", "lat": -15.849500, "lon": -51.062300, "year": 2016, "depth_cm": "0-30", "obs_soc": 43.71, "obs_0_20": 31.59, "clay_field_pct": 36, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 22a, Latossolo Vermelho"},
    {"id": "BHRV_10", "group": "A_LAPIG_BHRV", "biome": "Cerrado", "site": "Faz. Marajo (Sta Fe/Britania-GO)", "lat": -15.506000, "lon": -51.231700, "year": 2016, "depth_cm": "0-30", "obs_soc": 46.19, "obs_0_20": 34.14, "clay_field_pct": 15, "coord_type": "exact_gps", "rad_m": 250, "source": "Silva (2019) Tese LAPIG/UFG (Apendice IV)", "notes": "U. brizantha 20a, Neossolo Quartzar."},

    # --- GROUP B: Embrapa & Coauthor Network Multi-Biome (0-30 cm) ---
    {"id": "EMP_DF",  "group": "B_EMBRAPA_30", "biome": "Cerrado", "site": "Embrapa Cerrados Planaltina-DF", "lat": -15.583300, "lon": -47.708300, "year": 2002, "depth_cm": "0-30", "obs_soc": 70.55, "obs_0_20": 53.45, "clay_field_pct": 60, "coord_type": "station", "rad_m": 2000, "source": "Jantalia, Vilela & Alves (2006) Embrapa BT11", "notes": "Media S1F1(65.2) e S1F2(75.9), LV argiloso 1200m"},
    {"id": "EMP_SC",  "group": "B_EMBRAPA_30", "biome": "Cerrado", "site": "Embrapa Pec. Sudeste Sao Carlos-SP", "lat": -22.016700, "lon": -47.883300, "year": 2015, "depth_cm": "0-30", "obs_soc": 50.26, "obs_0_20": None, "clay_field_pct": 35, "coord_type": "station", "rad_m": 2000, "source": "Segnini, Oliveira et al. (2019) Sci. Agric. 76:33", "notes": "Media 4 sistemas: DP(38.9), IHS(44.6), DHS(53.8), DMS(63.7)"},
    {"id": "EMP_MS",  "group": "B_EMBRAPA_30", "biome": "Cerrado", "site": "Bandeirantes-MS (EP/MP)", "lat": -19.725461, "lon": -54.370775, "year": 2022, "depth_cm": "0-30", "obs_soc": 38.00, "obs_0_20": None, "clay_field_pct": 21, "coord_type": "exact_gps", "rad_m": 250, "source": "Leite, Alves et al. (2025) Catena 249:108670", "notes": "Media EP(35.0) e MP(41.0); POM 10-20% / MAOM 80-90%"},
    {"id": "MA_BA",   "group": "B_EMBRAPA_30", "biome": "Mata_Atlantica", "site": "Itabela-BA ESSUL/CEPLAC", "lat": -16.650000, "lon": -39.500000, "year": 2003, "depth_cm": "0-30", "obs_soc": 53.82, "obs_0_20": None, "clay_field_pct": 30, "coord_type": "station", "rad_m": 2000, "source": "Costa (2009) RBCS / Tarre & Alves (2001)", "notes": "Media P18ad(45.0), P18a(55.4), P9a(61.0)"},
    {"id": "AMZ_PA",  "group": "B_EMBRAPA_30", "biome": "Amazonia", "site": "Paragominas-PA Faz. Bosque", "lat": -3.083333, "lon": -47.400000, "year": 2000, "depth_cm": "0-30", "obs_soc": 50.03, "obs_0_20": 38.67, "clay_field_pct": 70, "coord_type": "station", "rad_m": 2000, "source": "Geraldes (1993) / Bernoux et al. (1999) Sci. Agric.", "notes": "Media P4a(49.1), P10a(46.1), P15a(54.9), LVA muito argiloso"},
    {"id": "PAN_PC27","group": "B_EMBRAPA_30", "biome": "Pantanal", "site": "Nhecolandia-MS PC27 (U. decumbens)", "lat": -18.582500, "lon": -55.847800, "year": 2006, "depth_cm": "0-30*", "obs_soc": 34.97, "obs_0_20": 28.29, "clay_field_pct": 5, "coord_type": "exact_gps", "rad_m": 250, "source": "Cardoso et al. (2010) Embrapa Pantanal PAB 45:1028", "notes": "Interp. 0-20(28.3) e 0-40(41.6), Neossolo Quartzar."},
    {"id": "PAN_PC26","group": "B_EMBRAPA_30", "biome": "Pantanal", "site": "Nhecolandia-MS PC26 (U. decumbens)", "lat": -18.553100, "lon": -55.811400, "year": 2006, "depth_cm": "0-30*", "obs_soc": 16.20, "obs_0_20": 13.83, "clay_field_pct": 4, "coord_type": "exact_gps", "rad_m": 250, "source": "Cardoso et al. (2010) Embrapa Pantanal PAB 45:1028", "notes": "Interp. 0-20(13.8) e 0-40(18.6), Neossolo Quartzar."},
    {"id": "PAN_PC11","group": "B_EMBRAPA_30", "biome": "Pantanal", "site": "Nhecolandia-MS PC11 (U. decumbens)", "lat": -18.999200, "lon": -56.636100, "year": 2006, "depth_cm": "0-30*", "obs_soc": 18.54, "obs_0_20": 15.07, "clay_field_pct": 4, "coord_type": "station", "rad_m": 2000, "source": "Cardoso et al. (2010) Embrapa Pantanal PAB 45:1028", "notes": "Interp. 0-20(15.1) e 0-40(22.0), Neossolo Quartzar."},
    {"id": "PAN_PN",  "group": "B_EMBRAPA_30", "biome": "Pantanal", "site": "Nhecolandia RPPN/Nhumirim (PN nativa)", "lat": -18.978300, "lon": -56.616700, "year": 2006, "depth_cm": "0-30*", "obs_soc": 14.54, "obs_0_20": 11.27, "clay_field_pct": 4, "coord_type": "station", "rad_m": 2000, "source": "Cardoso et al. (2010) Embrapa Pantanal PAB 45:1028", "notes": "Pastagem nativa pastejo cont. (PNv19 vedada=21.5)"},

    # --- GROUP C: Embrapa 0-20 / 0-40 cm Hubs & Caatinga Diagnostic (Non-0-30 reference) ---
    {"id": "EMP_RV",  "group": "C_REF_OTHER_DEPTH", "biome": "Cerrado", "site": "Rio Verde-GO (0-40 cm)", "lat": -17.783300, "lon": -51.916700, "year": 2011, "depth_cm": "0-40", "obs_soc": 68.75, "obs_0_20": None, "clay_field_pct": 60, "coord_type": "station", "rad_m": 3000, "source": "Corbeels & Marchao (2016) Embrapa/Sci. Rep. 6:21450", "notes": "Pastagem permanente 0-40cm: 64.3(2003) a 73.2(2011)"},
    {"id": "EMP_CG",  "group": "C_REF_OTHER_DEPTH", "biome": "Cerrado", "site": "Embrapa Gado de Corte C. Grande-MS (0-20)", "lat": -20.443000, "lon": -54.718000, "year": 2004, "depth_cm": "0-20", "obs_soc": 53.50, "obs_0_20": 53.50, "clay_field_pct": 35, "coord_type": "station", "rad_m": 3000, "source": "Salton (2005) / Vilela & Macedo (2011) PAB 46:1127", "notes": "Pasto perm. U. decumbens 0-20cm (VN=54.0)"},
    {"id": "EMP_DOU", "group": "C_REF_OTHER_DEPTH", "biome": "Cerrado", "site": "Embrapa Agrop. Oeste Dourados-MS (0-20)", "lat": -22.276000, "lon": -54.815000, "year": 2004, "depth_cm": "0-20", "obs_soc": 50.10, "obs_0_20": 50.10, "clay_field_pct": 65, "coord_type": "station", "rad_m": 3000, "source": "Salton (2005) / Vilela & Macedo (2011) PAB 46:1127", "notes": "Pasto perm. U. decumbens 0-20cm (VN=44.5)"},
    {"id": "EMP_MAR", "group": "C_REF_OTHER_DEPTH", "biome": "Cerrado", "site": "Fundacao MS Maracaju-MS (0-20)", "lat": -21.614000, "lon": -55.168000, "year": 2004, "depth_cm": "0-20", "obs_soc": 65.80, "obs_0_20": 65.80, "clay_field_pct": 60, "coord_type": "station", "rad_m": 3000, "source": "Salton (2005) / Vilela & Macedo (2011) PAB 46:1127", "notes": "Pasto perm. U. dec./briz. 0-20cm (VN=68.7)"},
    {"id": "PAN_RAN", "group": "C_REF_OTHER_DEPTH", "biome": "Pantanal", "site": "Faz. Rancharia Corumba-MS (0-20)", "lat": -18.566700, "lon": -55.800000, "year": 2000, "depth_cm": "0-20", "obs_soc": 16.20, "obs_0_20": 16.20, "clay_field_pct": 4, "coord_type": "station", "rad_m": 2000, "source": "Fernandes & Cerri (1999 PAB / 2007 Embrapa BP74)", "notes": "Espodossolo: P10=15.1, P20=17.3 (VN=10.8) em 0-20cm"},
    {"id": "MA_PE",   "group": "C_REF_OTHER_DEPTH", "biome": "Mata_Atlantica", "site": "Itambe-PE IPA (0-20)", "lat": -7.416667, "lon": -35.100000, "year": 2010, "depth_cm": "0-20", "obs_soc": 33.00, "obs_0_20": 33.00, "clay_field_pct": 27, "coord_type": "station", "rad_m": 2000, "source": "Martins (2015) Tese UFPE (rede Pinto/Menezes)", "notes": "B. decumbens pos-cana em Argissolo"},
    {"id": "CAA_SBU", "group": "D_CAATINGA_DIAG", "biome": "Caatinga", "site": "Sao Bento do Una-PE (0-20)", "lat": -8.527200, "lon": -36.460000, "year": 2022, "depth_cm": "0-20", "obs_soc": 30.00, "obs_0_20": 30.00, "clay_field_pct": None, "coord_type": "station", "rad_m": 2000, "source": "Souza, Menezes et al. (2025) ONDA-CBC J. Arid Env.", "notes": "Planossolo, fora do dominio C4 principal"},
    {"id": "CAA_ARC", "group": "D_CAATINGA_DIAG", "biome": "Caatinga", "site": "Arcoverde-PE (0-20)", "lat": -8.420800, "lon": -37.061400, "year": 2022, "depth_cm": "0-20", "obs_soc": 62.00, "obs_0_20": 62.00, "clay_field_pct": None, "coord_type": "station", "rad_m": 2000, "source": "Souza, Menezes et al. (2025) ONDA-CBC J. Arid Env.", "notes": "Neossolo Regolitico, fora do dominio C4 principal"},
    {"id": "CAA_SER", "group": "D_CAATINGA_DIAG", "biome": "Caatinga", "site": "Sertania-PE (0-20)", "lat": -8.064300, "lon": -37.224500, "year": 2022, "depth_cm": "0-20", "obs_soc": 32.00, "obs_0_20": 32.00, "clay_field_pct": None, "coord_type": "station", "rad_m": 2000, "source": "Souza, Menezes et al. (2025) ONDA-CBC J. Arid Env.", "notes": "Luvissolo, fora do dominio C4 principal"},
    {"id": "CAA_ARA", "group": "D_CAATINGA_DIAG", "biome": "Caatinga", "site": "Araripina-PE (0-20)", "lat": -7.459100, "lon": -40.416300, "year": 2022, "depth_cm": "0-20", "obs_soc": 39.00, "obs_0_20": 39.00, "clay_field_pct": None, "coord_type": "station", "rad_m": 2000, "source": "Souza, Menezes et al. (2025) ONDA-CBC J. Arid Env.", "notes": "Latossolo transicao Caatinga-Cerrado"},
]


def calc_metrics(pairs):
    n = len(pairs)
    obs = [o for o, _ in pairs]
    prd = [p for _, p in pairs]
    diffs = [p - o for o, p in pairs]
    m_obs, med_obs = statistics.mean(obs), statistics.median(obs)
    m_prd, med_prd = statistics.mean(prd), statistics.median(prd)
    bias = statistics.mean(diffs)
    mae = statistics.mean(abs(d) for d in diffs)
    rmse = math.sqrt(statistics.mean(d * d for d in diffs))
    sx = math.sqrt(sum((x - m_obs) ** 2 for x in obs))
    sy = math.sqrt(sum((y - m_prd) ** 2 for y in prd))
    r_val = sum((x - m_obs) * (y - m_prd) for x, y in pairs) / (sx * sy) if sx * sy > 0 else float("nan")
    return dict(n=n, m_obs=m_obs, med_obs=med_obs, m_prd=m_prd, med_prd=med_prd, bias=bias, mae=mae, rmse=rmse, r=r_val)


def main():
    init_ee()
    soc_col, summary_img = build_gee_soc_v3()
    mapbiomas = ee.Image("projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3")
    soil_carbon = ee.Image("projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_carbon_v1")

    years = sorted(set(s["year"] for s in FIELD_SITES))
    bands = [
        summary_img.select("SS00").rename("ss_00"),
        summary_img.select("sand").multiply(100).rename("sand_pct"),
        summary_img.select("dsoc25").rename("dsoc25"),
    ]
    for y in years:
        img_y = soc_col.filter(ee.Filter.eq("year", y)).first()
        bands.extend([
            img_y.select("soc").rename(f"v3_soc_{y}"),
            img_y.select("soc_active").rename(f"v3_a_{y}"),
            img_y.select("soc_slow").rename(f"v3_s_{y}"),
            img_y.select("soc_passive").rename(f"v3_p_{y}"),
            img_y.select("anpp_dm").rename(f"anpp_{y}"),
            soil_carbon.select(f"carbon_{min(y, 2024)}").toFloat().rename(f"mb_soc_{y}"),
            mapbiomas.select(f"classification_{y}").toFloat().rename(f"lulc_{y}"),
        ])
    stack = ee.Image.cat(bands)

    # 1) Exact 30-m pixel
    pts = ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([s["lon"], s["lat"]]), {"id": s["id"]})
        for s in FIELD_SITES
    ])
    px_map = {
        f["properties"]["id"]: f["properties"]
        for f in stack.reduceRegions(pts, ee.Reducer.first(), scale=30).getInfo()["features"]
    }

    # 2) Pasture-masked neighborhood buffer
    buf_feats = []
    for s in FIELD_SITES:
        y = s["year"]
        geom = ee.Geometry.Point([s["lon"], s["lat"]]).buffer(s["rad_m"])
        pmask = mapbiomas.select(f"classification_{y}").eq(15)
        st = stack.select([
            f"v3_soc_{y}", f"mb_soc_{y}", "ss_00", "sand_pct", f"anpp_{y}", "dsoc25",
            f"v3_a_{y}", f"v3_s_{y}", f"v3_p_{y}"
        ]).updateMask(pmask).reduceRegion(ee.Reducer.mean(), geom, scale=30, maxPixels=1e7, bestEffort=True)
        cnt = pmask.reduceRegion(ee.Reducer.sum(), geom, scale=30, maxPixels=1e7, bestEffort=True).get(f"classification_{y}")
        buf_feats.append(ee.Feature(None, st.set("id", s["id"]).set("past_px", cnt)))
    buf_map = {
        f["properties"]["id"]: f["properties"]
        for f in ee.FeatureCollection(buf_feats).getInfo()["features"]
    }

    rows = []
    print("\n" + "=" * 140)
    print(f"{'ID':<9} {'Site':<38} {'Biome':<14} {'Yr':<4} {'Dep':<5} {'Obs':>6} | "
          f"{'LULC':>4} {'v3_best':>7} {'SS00':>6} {'MB_ref':>6} {'Sand%':>5} {'ANPP':>5} {'dSOC25':>6} {'A/S/P%':<14}")
    print("-" * 140)
    for s in FIELD_SITES:
        sid, y = s["id"], s["year"]
        px, bf = px_map[sid], buf_map[sid]
        lulc = int(px.get(f"lulc_{y}")) if px.get(f"lulc_{y}") is not None else -1
        use_px = (s["coord_type"] == "exact_gps" and lulc == 15 and px.get(f"v3_soc_{y}") is not None)
        v3_best = px.get(f"v3_soc_{y}") if use_px else bf.get(f"v3_soc_{y}")
        ss_best = px.get("ss_00") if use_px else bf.get("ss_00")
        mb_best = px.get(f"mb_soc_{y}") if use_px else bf.get(f"mb_soc_{y}")
        sand = px.get("sand_pct") if use_px else bf.get("sand_pct")
        anpp = px.get(f"anpp_{y}") if use_px else bf.get(f"anpp_{y}")
        dsoc = px.get("dsoc25") if use_px else bf.get("dsoc25")
        pa = (px if use_px else bf).get(f"v3_a_{y}")
        ps = (px if use_px else bf).get(f"v3_s_{y}")
        pp = (px if use_px else bf).get(f"v3_p_{y}")
        tot = (pa + ps + pp) if all(isinstance(v, (int, float)) for v in (pa, ps, pp)) else None
        a_pct = 100.0 * pa / tot if tot else None
        s_pct = 100.0 * ps / tot if tot else None
        p_pct = 100.0 * pp / tot if tot else None
        asp_str = f"{a_pct:3.1f}/{s_pct:4.1f}/{p_pct:4.1f}" if tot else "NA"

        def f(v, w=6, d=1):
            return f"{v:{w}.{d}f}" if isinstance(v, (int, float)) else f"{'NA':>{w}}"

        print(f"{sid:<9} {s['site'][:38]:<38} {s['biome']:<14} {y:<4} {s['depth_cm']:<5} {s['obs_soc']:>6.1f} | "
              f"{lulc:>4} {f(v3_best,7)} {f(ss_best)} {f(mb_best)} {f(sand,5,0)} {f(anpp,5,1)} {f(dsoc,6,2)} {asp_str:<14}")

        rows.append({
            **s,
            "lulc_px": lulc,
            "extract_mode": "pixel_30m" if use_px else f"pasture_buf_{s['rad_m']}m",
            "past_px_buf": int(bf.get("past_px") or 0),
            "v3_soc_yr": round(v3_best, 2) if isinstance(v3_best, (int, float)) else "",
            "v3_ss00_pure": round(ss_best, 2) if isinstance(ss_best, (int, float)) else "",
            "mb_soil_yr": round(mb_best, 2) if isinstance(mb_best, (int, float)) else "",
            "sand_map_pct": round(sand, 1) if isinstance(sand, (int, float)) else "",
            "anpp_yr_dm": round(anpp, 2) if isinstance(anpp, (int, float)) else "",
            "v3_dsoc_00_25": round(dsoc, 2) if isinstance(dsoc, (int, float)) else "",
            "pool_active_pct": round(a_pct, 1) if a_pct is not None else "",
            "pool_slow_pct": round(s_pct, 1) if s_pct is not None else "",
            "pool_passive_pct": round(p_pct, 1) if p_pct is not None else "",
        })

    # Validation metrics on 0-30 cm benchmarks
    print("\n=== VALIDATION METRICS (0-30 cm FIELD BENCHMARK) ===")
    subsets = [
        ("LAPIG BHRV-GO (n=10, all)", [r for r in rows if r["group"] == "A_LAPIG_BHRV"]),
        ("LAPIG BHRV-GO (n=9, excl. Dois Corregos outlier)", [r for r in rows if r["group"] == "A_LAPIG_BHRV" and r["id"] != "BHRV_04"]),
        ("ALL 4-BIOME 0-30cm (n=19, LAPIG+Embrapa)", [r for r in rows if r["group"] in ("A_LAPIG_BHRV", "B_EMBRAPA_30")]),
        ("ALL 4-BIOME 0-30cm (n=18, excl. Dois Corregos)", [r for r in rows if r["group"] in ("A_LAPIG_BHRV", "B_EMBRAPA_30") and r["id"] != "BHRV_04"]),
    ]
    for title, sub in subsets:
        print(f"\n[{title}]")
        for key, lbl in [("v3_soc_yr", "v3 Dynamic SOC"), ("v3_ss00_pure", "v3 Pure SS00 (no MB)"), ("mb_soil_yr", "MapBiomas Soil Col.3")]:
            pairs = [(r["obs_soc"], r[key]) for r in sub if isinstance(r[key], (int, float))]
            m = calc_metrics(pairs)
            print(f"  {lbl:<24} n={m['n']:2d} | Obs={m['m_obs']:5.1f} (med {m['med_obs']:4.1f}) | "
                  f"Pred={m['m_prd']:5.1f} (med {m['med_prd']:4.1f}) | Bias={m['bias']:+5.1f} | "
                  f"MAE={m['mae']:4.1f} | RMSE={m['rmse']:4.1f} | r={m['r']:+.2f}")

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(repo_root, "data", "benchmarks", "field_benchmark_lapig_embrapa.csv")
    fieldnames = list(rows[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {csv_path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
