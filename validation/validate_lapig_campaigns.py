"""
Direct GEE validation of:
  1) export_pasture_carbon_stocks_v2.js (v2 living biomass C: C_ab, C_bg, C_total)
  2) export_pasture_soc_series.js (v3 dynamic 3-pool SOC 0-30 cm, pure SS00, dSOC_00_25)
  3) MapBiomas Soil Col. 3 (SOC & sand fraction)
against the official LAPIG field campaigns in `Pontos_Campo_Lapig/`:
  - brasil_pontos_campo_goias_2022.zip (n=460; 136 forage biomass cuts mskgha; 115 lab soil MO% + texture)
  - brasil_pontos_campo_mato_grosso_2022.zip (n=330; Amazonia + Cerrado degradation scores)
  - brasil_pontos_campo_portal_amazonia_2022.zip (n=206; Amazonia degradation scores)
  - brasil_pontos_campo_parada.zip (n=690; 2017-2018 5-biome field pasture conditions)
"""

import concurrent.futures
import math
import os
import tempfile
import time
import zipfile
import ee
import geopandas as gpd
import numpy as np
import pandas as pd

from simulate_soc_series import init_ee, build_gee_soc_v3, LUE_EMP, DM_CONVERSION, C_FRAC

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO_ROOT, "data", "raw_field_campaigns")
OUT_CSV = os.path.join(REPO_ROOT, "data", "benchmarks", "lapig_field_2022_gee_validation.csv")


def load_zip_gdf(fname):
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(os.path.join(ROOT, fname)) as z:
            z.extractall(td)
        for dp, _, fns in os.walk(td):
            for f in fns:
                if f.endswith(".shp"):
                    gdf = gpd.read_file(os.path.join(dp, f))
                    if gdf.crs and gdf.crs.to_epsg() != 4326:
                        gdf = gdf.to_crs(4326)
                    return gdf
    raise FileNotFoundError(fname)


def build_validation_stack():
    soc_col, summary_img = build_gee_soc_v3()
    mapbiomas = ee.Image("projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3")
    soil_carbon = ee.Image("projects/mapbiomas-public/assets/brazil/soil/collection3/mapbiomas_brazil_collection3_soil_carbon_v1")
    ugpp_col = ee.ImageCollection("projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m")
    era5_monthly = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")

    # v2 exact living biomass for 2022 (synchronized with export_pasture_carbon_stocks_v2.js)
    era5_proj = era5_monthly.first().select("temperature_2m").projection()
    ugpp22 = ugpp_col.filter(ee.Filter.eq("system:index", "2022")).first().multiply(0.01).unmask(0).toFloat()
    anpp_dm22 = ugpp22.multiply(LUE_EMP * DM_CONVERSION).toFloat()
    anpp_c22 = anpp_dm22.multiply(C_FRAC).toFloat()
    bnpp_c22 = anpp_c22.multiply(0.45 / 0.55).toFloat()
    # TAU_AB = 0.25 yr (~91 d; Scurlock et al. 2002 range 0.20-0.50 yr; Sbrissia et al. 2010 & Paiva et al. 2011 grazed U. brizantha)
    v2_c_ab22 = anpp_c22.multiply(0.25).toFloat()
    # MAT 2022 (native 0.1 deg ERA5-Land + coastal focal fill + bilinear) -> Gill & Jackson (2000) tau_root
    mat22_raw = era5_monthly.filterDate("2022-01-01", "2023-01-01").select("temperature_2m").mean().subtract(273.15).setDefaultProjection(era5_proj)
    mat22 = mat22_raw.unmask(mat22_raw.focalMean(2, "square", "pixels")).setDefaultProjection(era5_proj).resample("bilinear").toFloat()
    k_root22 = mat22.multiply(0.046).exp().multiply(0.2884).toFloat()
    v2_c_bg22 = bnpp_c22.divide(k_root22).toFloat()
    v2_c_veg22 = v2_c_ab22.add(v2_c_bg22).toFloat()

    img22 = soc_col.filter(ee.Filter.eq("year", 2022)).first()
    img18 = soc_col.filter(ee.Filter.eq("year", 2018)).first()

    return ee.Image.cat([
        img22.select("soc").rename("v3_soc22"),
        img18.select("soc").rename("v3_soc18"),
        summary_img.select("SS00").rename("v3_ss00"),
        summary_img.select("dsoc25").rename("v3_dsoc25"),
        summary_img.select("sand").multiply(100).rename("mb_sand_pct"),
        summary_img.select("anpp21_25").rename("v3_anpp21_25"),
        summary_img.select("pq23").rename("mb_pq23"),
        anpp_dm22.rename("v2_anpp_dm22"),
        v2_c_ab22.rename("v2_c_ab22"),
        v2_c_bg22.rename("v2_c_bg22"),
        v2_c_veg22.rename("v2_c_veg22"),
        soil_carbon.select("carbon_2022").toFloat().rename("mb_soc22"),
        soil_carbon.select("carbon_2018").toFloat().rename("mb_soc18"),
        mapbiomas.select("classification_2022").toFloat().rename("lulc22"),
        mapbiomas.select("classification_2018").toFloat().rename("lulc18"),
    ])


def extract_in_chunks(stack, df, chunk_size=80, max_workers=6):
    # Spatially sort by (lon, lat) so each chunk sits in a compact GEE tile footprint
    df_sorted = df.sort_values(["lon", "lat"])
    chunks = [df_sorted.iloc[i:i + chunk_size] for i in range(0, len(df_sorted), chunk_size)]
    results = {}

    def run_chunk(ci_sub):
        ci, sub = ci_sub
        t0 = time.time()
        feats = [
            ee.Feature(ee.Geometry.Point([float(r["lon"]), float(r["lat"])]), {"row_idx": int(idx)})
            for idx, r in sub.iterrows()
        ]
        fc = ee.FeatureCollection(feats)
        info = stack.reduceRegions(fc, ee.Reducer.first(), scale=30, tileScale=4).getInfo()
        out = {}
        for f in info["features"]:
            p = f["properties"]
            out[int(p["row_idx"])] = p
        print(f"  chunk {ci+1}/{len(chunks)} ({len(sub)} pts) done in {time.time()-t0:.1f}s", flush=True)
        return out

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for part in ex.map(run_chunk, enumerate(chunks)):
            results.update(part)

    res_df = pd.DataFrame.from_dict(results, orient="index")
    res_df.drop(columns=["row_idx"], inplace=True, errors="ignore")
    return df.join(res_df)


def pearson_r(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 3:
        return float("nan")
    return float(np.corrcoef(x[m], y[m])[0, 1])


def spearman_r(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 3:
        return float("nan")
    return float(pd.Series(x[m]).corr(pd.Series(y[m]), method="spearman"))


def main():
    init_ee()
    stack = build_validation_stack()

    # Load all 3 2022 structured campaigns
    go = load_zip_gdf("brasil_pontos_campo_goias_2022.zip")
    mt = load_zip_gdf("brasil_pontos_campo_mato_grosso_2022.zip")
    pa = load_zip_gdf("brasil_pontos_campo_portal_amazonia_2022.zip")
    par = load_zip_gdf("brasil_pontos_campo_parada.zip")

    frames = []
    for camp, gdf in [("GO_2022", go), ("MT_2022", mt), ("PA_2022", pa)]:
        d = pd.DataFrame({
            "campaign": camp,
            "lat": gdf.geometry.y.astype(float),
            "lon": gdf.geometry.x.astype(float),
            "biome": gdf["bioma"].astype(str),
            "uf": gdf["uf"].astype(str),
            "municipio": gdf["municipio"].astype(str),
            "class_ded": pd.to_numeric(gdf["class_ded"], errors="coerce"),
            "cob_solo": pd.to_numeric(gdf["cob_solo"], errors="coerce"),
            "altura_cm": pd.to_numeric(gdf["altura"], errors="coerce"),
            "disp_forr": pd.to_numeric(gdf["disp_forr"], errors="coerce"),
            "degr_score": pd.to_numeric(gdf["degr_past"], errors="coerce") if "degr_past" in gdf.columns else pd.to_numeric(gdf["degr_bio"], errors="coerce"),
            "mskgha": pd.to_numeric(gdf["mskgha"], errors="coerce") if "mskgha" in gdf.columns else np.nan,
            "msfvkgha": pd.to_numeric(gdf["msfvkgha"], errors="coerce") if "msfvkgha" in gdf.columns else np.nan,
            "mo_solo_pc": pd.to_numeric(gdf["mo_solo_pc"], errors="coerce") if "mo_solo_pc" in gdf.columns else np.nan,
            "argila_pct": pd.to_numeric(gdf["argila_pct"], errors="coerce") if "argila_pct" in gdf.columns else np.nan,
            "areia_pctg": pd.to_numeric(gdf["areia_pctg"], errors="coerce") if "areia_pctg" in gdf.columns else np.nan,
            "ctc": pd.to_numeric(gdf["ctc"], errors="coerce") if "ctc" in gdf.columns else np.nan,
            "especie": gdf["especie"].astype(str),
        })
        frames.append(d)

    df22 = pd.concat(frames, ignore_index=True)
    print(f"Extracting GEE at {len(df22)} LAPIG 2022 field points...", flush=True)
    df22 = extract_in_chunks(stack, df22, chunk_size=80, max_workers=6)

    # Also extract GEE for parada (2017-2018 national 5 biomes)
    dpar = pd.DataFrame({
        "campaign": "PARADA_17_18",
        "lat": par.geometry.y.astype(float),
        "lon": par.geometry.x.astype(float),
        "biome": par["bioma"].astype(str),
        "uf": par["uf"].astype(str),
        "cobertura": par["cobertura"].astype(str),
        "solo_exp": par["solo_exp"].astype(str),
        "altura_cat": par["altura"].astype(str),
    })
    print(f"Extracting GEE at {len(dpar)} LAPIG Parada 2017-2018 points...", flush=True)
    dpar = extract_in_chunks(stack, dpar, chunk_size=80, max_workers=6)

    # Save 2022 enriched table
    df22.to_csv(OUT_CSV, index=False)
    print(f"Saved {OUT_CSV} ({len(df22)} rows)")

    # =========================================================================
    # ANALYSIS 1: LIVING BIOMASS VALIDATION (GO_2022, n=136 real forage cuts!)
    # =========================================================================
    print("\n" + "=" * 100)
    print("1) VALIDACAO DE BIOMASSA AEREA VIVA (export_pasture_carbon_stocks_v2.js vs. 136 CORTES GOIAS 2022)")
    print("=" * 100)
    bio = df22[df22["mskgha"].notna()].copy()
    bio["obs_dm_t"] = bio["mskgha"] / 1000.0
    bio["obs_c_ab"] = bio["obs_dm_t"] * C_FRAC
    bio["v2_dm_ab"] = bio["v2_c_ab22"] / C_FRAC
    bio_p15 = bio[bio["lulc22"] == 15].copy()
    for label, sub in [("Todos os cortes (GO 2022)", bio), ("Somente MapBiomas Classe 15", bio_p15)]:
        o = sub["obs_c_ab"].values
        p = sub["v2_c_ab22"].values
        m = np.isfinite(o) & np.isfinite(p)
        o, p = o[m], p[m]
        bias = np.mean(p - o)
        mae = np.mean(np.abs(p - o))
        rmse = np.sqrt(np.mean((p - o) ** 2))
        r = pearson_r(o, p)
        rho = spearman_r(o, p)
        print(f"  {label:<32} n={len(o):3d} | Campo={np.mean(o):.2f} Mg C/ha (med {np.median(o):.2f}; {np.mean(o)/C_FRAC:.2f} t MS/ha) | "
              f"v2={np.mean(p):.2f} Mg C/ha (med {np.median(p):.2f}; {np.mean(p)/C_FRAC:.2f} t MS/ha) | "
              f"Bias={bias:+.2f} | MAE={mae:.2f} | RMSE={rmse:.2f} | r={r:+.2f} (rho={rho:+.2f})")

    # =========================================================================
    # ANALYSIS 2: SOIL ORGANIC MATTER & TEXTURE LAB VALIDATION (GO_2022, n=115)
    # =========================================================================
    print("\n" + "=" * 100)
    print("2) VALIDACAO DE SOLO EM LABORATORIO (115 AMOSTRAS GOIAS 2022: MO%, C_org%, Textura)")
    print("=" * 100)
    soil = df22[df22["mo_solo_pc"].notna()].copy()
    soil["field_sand_pct"] = soil["areia_pctg"] * 100.0
    soil["field_clay_pct"] = soil["argila_pct"] * 100.0
    # Van Bemmelen conversion: OC (%) = MO (%) / 1.724 -> g/kg = OC% * 10
    soil["oc_pct"] = (soil["mo_solo_pc"] * 100.0) / 1.724
    soil["oc_gkg"] = soil["oc_pct"] * 10.0
    # Benites et al. (2007) Brazilian pedotransfer function for bulk density (g/cm3):
    # BD = 1.5600 - 0.0005*clay(g/kg) - 0.010*OC(g/kg) + 0.0075*SB (use clay + OC term if SB missing, ~1.30-1.45)
    soil["bd_est"] = 1.5600 - 0.0005 * (soil["field_clay_pct"] * 10.0) - 0.010 * soil["oc_gkg"]
    soil["bd_est"] = soil["bd_est"].clip(1.05, 1.65)
    # 0-20 cm stock (Mg C/ha) = OC(%) * BD * 20; 0-30 cm harmonized (x1.30 empirical Cerrado ratio from Silva 2019)
    soil["soc20_est"] = soil["oc_pct"] * soil["bd_est"] * 20.0
    soil["soc30_harm"] = soil["soc20_est"] * 1.30
    soil_p15 = soil[soil["lulc22"] == 15].copy()

    for label, sub in [("Todas amostras solo (GO 2022)", soil), ("Somente MapBiomas Classe 15", soil_p15)]:
        print(f"\n  [{label} | n={len(sub)}]")
        print(f"    Textura Areia%: Campo={sub['field_sand_pct'].mean():.1f}% vs MapBiomas={sub['mb_sand_pct'].mean():.1f}% | "
              f"Bias={np.mean(sub['mb_sand_pct']-sub['field_sand_pct']):+.1f}% | MAE={np.mean(np.abs(sub['mb_sand_pct']-sub['field_sand_pct'])):.1f}% | "
              f"r={pearson_r(sub['field_sand_pct'].values, sub['mb_sand_pct'].values):+.2f}")
        print(f"    Lab MO%={sub['mo_solo_pc'].mean()*100:.2f}% (med {sub['mo_solo_pc'].median()*100:.2f}%) -> OC={sub['oc_pct'].mean():.2f}% ({sub['oc_gkg'].mean():.1f} g/kg) | BD_est={sub['bd_est'].mean():.2f}")
        print(f"    Correlacao direta com OC% lab (sem premissa de BD): "
              f"v3_soc22 r={pearson_r(sub['oc_pct'].values, sub['v3_soc22'].values):+.2f} (rho={spearman_r(sub['oc_pct'].values, sub['v3_soc22'].values):+.2f}) | "
              f"v3_ss00 r={pearson_r(sub['oc_pct'].values, sub['v3_ss00'].values):+.2f} | "
              f"MB_soc22 r={pearson_r(sub['oc_pct'].values, sub['mb_soc22'].values):+.2f}")
        for col, name in [("v3_soc22", "v3 Dynamic SOC22"), ("v3_ss00", "v3 Pure SS00"), ("mb_soc22", "MapBiomas Soil22")]:
            o = sub["soc30_harm"].values
            p = sub[col].values
            m = np.isfinite(o) & np.isfinite(p)
            o, p = o[m], p[m]
            print(f"    vs SOC30_harm (0-20*1.30={np.mean(o):.1f}, med {np.median(o):.1f}): {name:<18} mean={np.mean(p):5.1f} (med {np.median(p):4.1f}) | "
                  f"Bias={np.mean(p-o):+5.1f} | MAE={np.mean(np.abs(p-o)):4.1f} | RMSE={np.sqrt(np.mean((p-o)**2)):4.1f} | r={pearson_r(o,p):+.2f}")

    # =========================================================================
    # ANALYSIS 3: FIELD DEGRADATION GRADIENT (n=996 LAPIG 2022 POINTS!)
    # =========================================================================
    print("\n" + "=" * 100)
    print("3) VALIDACAO CONTRA CLASSES DE DEGRADACAO EM CAMPO (996 PONTOS LAPIG 2022: GO + MT + PORTAL AMAZONIA)")
    print("=" * 100)
    # Order from best to worst: 4 (Excelente), 1 (Boa), 2 (Moderada), 3 (Degr. Biologica / Solo Exposto), 5 (Degr. Agricola / Invasoras)
    order = [4, 1, 2, 3, 5]
    labels = {
        4: "4 - Excelente (Alto vigor)",
        1: "1 - Boa (Sem degradacao)",
        2: "2 - Moderada",
        3: "3 - Severa Biologica (Solo exp.)",
        5: "5 - Severa Agricola (Invasoras)",
    }
    p15 = df22[df22["lulc22"] == 15].copy()
    print(f"  Total 2022={len(df22)} | Confirmados Classe 15 (2022)={len(p15)} ({100*len(p15)/len(df22):.1f}%)")
    for title, sub in [("TODOS 2022 (cl. 15)", p15), ("CERRADO 2022 (cl. 15)", p15[p15["biome"] == "Cerrado"]), ("AMAZONIA 2022 (cl. 15)", p15[p15["biome"] == "Amazônia"])]:
        print(f"\n  [{title} | n={len(sub)}]")
        print(f"    {'Classe Campo (class_ded)':<33} {'n':>4} | {'ANPP22':>6} {'v2_Cab':>6} {'SOC22':>6} {'SS00':>6} {'dSOC25':>7} {'%Neg':>5} | {'ObsMS':>6} {'ObsMO%':>6}")
        for k in order:
            g = sub[sub["class_ded"] == k]
            if len(g) == 0:
                continue
            neg = 100.0 * (g["v3_dsoc25"] < 0).mean()
            obs_ms = g["mskgha"].mean() / 1000.0 if g["mskgha"].notna().any() else float("nan")
            obs_mo = g["mo_solo_pc"].mean() * 100.0 if g["mo_solo_pc"].notna().any() else float("nan")
            ms_s = f"{obs_ms:6.2f}" if np.isfinite(obs_ms) else "    NA"
            mo_s = f"{obs_mo:6.2f}" if np.isfinite(obs_mo) else "    NA"
            print(f"    {labels[k]:<33} {len(g):4d} | {g['v2_anpp_dm22'].mean():6.2f} {g['v2_c_ab22'].mean():6.2f} "
                  f"{g['v3_soc22'].mean():6.1f} {g['v3_ss00'].mean():6.1f} {g['v3_dsoc25'].mean():+7.2f} {neg:4.0f}% | {ms_s} {mo_s}")

    # =========================================================================
    # ANALYSIS 4: PARADA 2017-2018 (690 NATIONAL POINTS ACROSS 5 BIOMES)
    # =========================================================================
    print("\n" + "=" * 100)
    print("4) VALIDACAO NACIONAL PARADA 2017-2018 (Pasto bem manejado vs regular vs sujo vs solo exposto)")
    print("=" * 100)
    pp = dpar[(dpar["lulc18"] == 15) & (dpar["biome"].isin(["CERRADO", "AMAZÔNIA", "MATA ATLÂNTICA"]))].copy()
    print(f"  Pontos Parada nos biomas-alvo C4 (cl. 15 em 2018): n={len(pp)}")
    for cob in ["Pasto bem manejado", "Pasto regular", "Pasto sujo", "Pasto com solo exposto"]:
        g = pp[pp["cobertura"] == cob]
        if len(g) == 0:
            continue
        neg = 100.0 * (g["v3_dsoc25"] < 0).mean()
        print(f"    {cob:<26} n={len(g):3d} | ANPP21-25={g['v3_anpp21_25'].mean():5.2f} | SOC18={g['v3_soc18'].mean():5.1f} | "
              f"SS00={g['v3_ss00'].mean():5.1f} | dSOC25={g['v3_dsoc25'].mean():+6.2f} | %Neg={neg:4.0f}%")


if __name__ == "__main__":
    main()
