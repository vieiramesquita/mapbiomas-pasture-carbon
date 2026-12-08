"""
Standalone GEE validation and national/biome summary for:
  gee/export_pasture_carbon_stocks_v2.js (Pasture Living Plant Carbon Stock - v2)

Validates 30-m living aboveground biomass C (TAU_AB = 0.25 yr) and residence-time
sensitivity variants (TAU_AB = 0.30, 0.35 yr) directly against the 136 forage cuts
(`mskgha`) from the Goiás 2022 field campaign
(`data/raw_field_campaigns/brasil_pontos_campo_goias_2022.zip`; Teles, N.,
Mesquita, V., Baumann, L., da Silva, W. L., Andrade, A., & Ferreira, L., 2025,
Land Degradation & Development, 36, 6539-6548, https://doi.org/10.1002/ldr.70089),
and computes 2025 biome-level and Brazil-wide v2 living biomass statistics (class 15).
"""

import os
import tempfile
import zipfile
import ee
import geopandas as gpd
import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GO_ZIP = os.path.join(REPO_ROOT, "data", "raw_field_campaigns", "brasil_pontos_campo_goias_2022.zip")
OUT_FIELD_CSV = os.path.join(REPO_ROOT, "data", "benchmarks", "lapig_goias_2022_biomass_v2_validation.csv")
OUT_BIOME_CSV = os.path.join(REPO_ROOT, "data", "benchmarks", "brazil_2025_biomass_v2_biome_stats.csv")

# Biophysical parameters synchronized 1:1 with gee/export_pasture_carbon_stocks_v2.js
LUE_EMP = 0.50                     # Veloso et al. (2020); MapBiomas Col. 11 ATBD Sec. 9.1-9.2 p. 38
DM_CONVERSION = 2.30               # BcF (43% C; Ma et al. 2018; Zanini et al. 2021; Sanquetta et al. 2022)
C_FRAC = 0.43                      # Ma et al. (2018)
F_BNPP = 0.45                      # Hui & Jackson (2006)
BNPP_TO_ANPP = F_BNPP / (1.0 - F_BNPP)  # 0.8182
TAU_AB = 0.25                      # Scurlock et al. (2002); Sbrissia et al. (2010); Paiva et al. (2011)
RT_PRE = 0.2884                    # Gill & Jackson (2000) / Gill et al. (2002)
RT_TEMP = 0.046                    # Gill & Jackson (2000) (Q10 = 1.6)


def init_ee() -> None:
    try:
        ee.Initialize()
    except Exception:
        ee.Initialize(project="mapbiomas-brazil")


def build_v2_image(year: str) -> ee.Image:
    """Build exact unquantized float32 v2 living biomass stack for a given year."""
    year_num = int(year)
    mapbiomas = ee.Image(
        "projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3"
    )
    ugpp_col = ee.ImageCollection("projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m")
    era5_m = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
    era5_proj = era5_m.first().select("temperature_2m").projection()

    lulc = mapbiomas.select(f"classification_{year}").toFloat().rename("lulc")
    ugpp = ugpp_col.filter(ee.Filter.eq("system:index", year)).first().multiply(0.01).toFloat()

    start_d = ee.Date.fromYMD(year_num, 1, 1)
    mat_raw = (
        era5_m.filterDate(start_d, start_d.advance(1, "year"))
        .select("temperature_2m")
        .mean()
        .subtract(273.15)
        .setDefaultProjection(era5_proj)
    )
    mat_c = (
        mat_raw.unmask(mat_raw.focalMean(2, "square", "pixels"))
        .setDefaultProjection(era5_proj)
        .resample("bilinear")
        .toFloat()
        .rename("mat_c")
    )

    k_root = mat_c.multiply(RT_TEMP).exp().multiply(RT_PRE).toFloat()
    tau_root = ee.Image.constant(1.0).divide(k_root).toFloat().rename("tau_root")

    anpp_dm = ugpp.multiply(LUE_EMP * DM_CONVERSION).toFloat().rename("anpp_dm")
    anpp_c = anpp_dm.multiply(C_FRAC).toFloat().rename("anpp_c")
    bnpp_c = anpp_c.multiply(BNPP_TO_ANPP).toFloat().rename("bnpp_c")

    c_ab = anpp_c.multiply(TAU_AB).toFloat().rename("c_stock_aboveground")
    c_bg = bnpp_c.multiply(tau_root).toFloat().rename("c_stock_belowground")
    c_tot = c_ab.add(c_bg).toFloat().rename("c_stock_total")

    return ee.Image.cat([c_tot, c_ab, c_bg, anpp_dm, anpp_c, bnpp_c, tau_root, mat_c, lulc])


def load_goias_cuts() -> pd.DataFrame:
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(GO_ZIP) as z:
            z.extractall(td)
        for dp, _, fns in os.walk(td):
            for fn in fns:
                if fn.endswith(".shp"):
                    gdf = gpd.read_file(os.path.join(dp, fn))
                    if gdf.crs and gdf.crs.to_epsg() != 4326:
                        gdf = gdf.to_crs(4326)
                    df = pd.DataFrame({
                        "lat": gdf.geometry.y.astype(float),
                        "lon": gdf.geometry.x.astype(float),
                        "biome": gdf["bioma"].astype(str),
                        "uf": gdf["uf"].astype(str),
                        "municipio": gdf["municipio"].astype(str),
                        "data": gdf["data"].astype(str) if "data" in gdf.columns else "",
                        "especie": gdf["especie"].astype(str),
                        "class_ded": pd.to_numeric(gdf["class_ded"], errors="coerce"),
                        "altura_cm": pd.to_numeric(gdf["altura"], errors="coerce"),
                        "mskgha": pd.to_numeric(gdf["mskgha"], errors="coerce"),
                        "msfvkgha": pd.to_numeric(gdf["msfvkgha"], errors="coerce"),
                    })
                    df = df[df["mskgha"].notna()].reset_index(drop=True)
                    df["obs_dm_t"] = df["mskgha"] / 1000.0
                    df["obs_c_ab"] = df["obs_dm_t"] * C_FRAC
                    return df
    raise FileNotFoundError(GO_ZIP)


def extract_field_cuts(df: pd.DataFrame) -> pd.DataFrame:
    stack22 = build_v2_image("2022")
    feats = [
        ee.Feature(ee.Geometry.Point([float(r["lon"]), float(r["lat"])]), {"row_idx": int(i)})
        for i, r in df.iterrows()
    ]
    info = stack22.reduceRegions(ee.FeatureCollection(feats), ee.Reducer.first(), scale=30, tileScale=4).getInfo()
    rows = {}
    for f in info["features"]:
        p = f["properties"]
        rows[int(p["row_idx"])] = {
            "lulc22": p.get("lulc"),
            "mat22_c": p.get("mat_c"),
            "tau_root22": p.get("tau_root"),
            "v2_anpp_dm22": p.get("anpp_dm"),
            "v2_anpp_c22": p.get("anpp_c"),
            "v2_bnpp_c22": p.get("bnpp_c"),
            "v2_c_ab22": p.get("c_stock_aboveground"),
            "v2_c_bg22": p.get("c_stock_belowground"),
            "v2_c_total22": p.get("c_stock_total"),
        }
    res = df.join(pd.DataFrame.from_dict(rows, orient="index"))
    res.to_csv(OUT_FIELD_CSV, index=False)
    return res


def compute_biome_stats_2025() -> pd.DataFrame:
    stack25 = build_v2_image("2025")
    past_mask = stack25.select("lulc").eq(15).selfMask()
    rs = stack25.select("c_stock_belowground").divide(stack25.select("c_stock_aboveground")).rename("rs_ratio")
    masked = stack25.select(
        ["c_stock_total", "c_stock_aboveground", "c_stock_belowground", "anpp_dm", "anpp_c", "bnpp_c", "tau_root", "mat_c"]
    ).addBands(rs).updateMask(past_mask)

    biomes_fc = ee.FeatureCollection("projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old").map(
        lambda f: f.simplify(5000)
    )
    red = ee.Reducer.mean().combine(ee.Reducer.percentile([2, 50, 98]), sharedInputs=True)

    # Biome-level stats (simplified polygons + 5 km grid -> fast & accurate national biome summaries)
    b_info = masked.reduceRegions(biomes_fc, red, scale=5000, tileScale=4).getInfo()
    records = []
    for f in b_info["features"]:
        p = f["properties"]
        name = p.get("Bioma") or p.get("CD_Bioma") or "Unknown"
        if p.get("c_stock_total_mean") is None:
            continue
        records.append({
            "region": name,
            "mat_c_mean": round(p["mat_c_mean"], 2),
            "tau_root_mean": round(p["tau_root_mean"], 2),
            "tau_root_p50": round(p["tau_root_p50"], 2),
            "tau_root_p2": round(p["tau_root_p2"], 2),
            "tau_root_p98": round(p["tau_root_p98"], 2),
            "anpp_dm_mean": round(p["anpp_dm_mean"], 2),
            "anpp_dm_p50": round(p["anpp_dm_p50"], 2),
            "anpp_dm_p2": round(p["anpp_dm_p2"], 2),
            "anpp_dm_p98": round(p["anpp_dm_p98"], 2),
            "anpp_c_p50": round(p["anpp_c_p50"], 2),
            "anpp_c_p2": round(p["anpp_c_p2"], 2),
            "anpp_c_p98": round(p["anpp_c_p98"], 2),
            "bnpp_c_p50": round(p["bnpp_c_p50"], 2),
            "bnpp_c_p2": round(p["bnpp_c_p2"], 2),
            "bnpp_c_p98": round(p["bnpp_c_p98"], 2),
            "c_ab_mean": round(p["c_stock_aboveground_mean"], 2),
            "c_ab_p50": round(p["c_stock_aboveground_p50"], 2),
            "c_ab_p2": round(p["c_stock_aboveground_p2"], 2),
            "c_ab_p98": round(p["c_stock_aboveground_p98"], 2),
            "c_bg_mean": round(p["c_stock_belowground_mean"], 2),
            "c_bg_p50": round(p["c_stock_belowground_p50"], 2),
            "c_bg_p2": round(p["c_stock_belowground_p2"], 2),
            "c_bg_p98": round(p["c_stock_belowground_p98"], 2),
            "c_total_mean": round(p["c_stock_total_mean"], 2),
            "c_total_p50": round(p["c_stock_total_p50"], 2),
            "c_total_p2": round(p["c_stock_total_p2"], 2),
            "c_total_p98": round(p["c_stock_total_p98"], 2),
            "rs_ratio_mean": round(p["rs_ratio_mean"], 2),
        })

    # Brazil-wide stats (all class 15)
    br_geom = ee.Geometry.Polygon(
        [[[-75.46319738935682, 6.627809464162168],
          [-75.46319738935682, -34.62753178950752],
          [-32.92413488935683, -34.62753178950752],
          [-32.92413488935683, 6.627809464162168]]],
        None,
        False,
    )
    p = masked.reduceRegion(red, br_geom, scale=5000, maxPixels=1e13, tileScale=4).getInfo()
    records.append({
        "region": "Brasil (Total cl. 15)",
        "mat_c_mean": round(p["mat_c_mean"], 2),
        "tau_root_mean": round(p["tau_root_mean"], 2),
        "tau_root_p50": round(p["tau_root_p50"], 2),
        "tau_root_p2": round(p["tau_root_p2"], 2),
        "tau_root_p98": round(p["tau_root_p98"], 2),
        "anpp_dm_mean": round(p["anpp_dm_mean"], 2),
        "anpp_dm_p50": round(p["anpp_dm_p50"], 2),
        "anpp_dm_p2": round(p["anpp_dm_p2"], 2),
        "anpp_dm_p98": round(p["anpp_dm_p98"], 2),
        "anpp_c_p50": round(p["anpp_c_p50"], 2),
        "anpp_c_p2": round(p["anpp_c_p2"], 2),
        "anpp_c_p98": round(p["anpp_c_p98"], 2),
        "bnpp_c_p50": round(p["bnpp_c_p50"], 2),
        "bnpp_c_p2": round(p["bnpp_c_p2"], 2),
        "bnpp_c_p98": round(p["bnpp_c_p98"], 2),
        "c_ab_mean": round(p["c_stock_aboveground_mean"], 2),
        "c_ab_p50": round(p["c_stock_aboveground_p50"], 2),
        "c_ab_p2": round(p["c_stock_aboveground_p2"], 2),
        "c_ab_p98": round(p["c_stock_aboveground_p98"], 2),
        "c_bg_mean": round(p["c_stock_belowground_mean"], 2),
        "c_bg_p50": round(p["c_stock_belowground_p50"], 2),
        "c_bg_p2": round(p["c_stock_belowground_p2"], 2),
        "c_bg_p98": round(p["c_stock_belowground_p98"], 2),
        "c_total_mean": round(p["c_stock_total_mean"], 2),
        "c_total_p50": round(p["c_stock_total_p50"], 2),
        "c_total_p2": round(p["c_stock_total_p2"], 2),
        "c_total_p98": round(p["c_stock_total_p98"], 2),
        "rs_ratio_mean": round(p["rs_ratio_mean"], 2),
    })

    out = pd.DataFrame(records)
    out.to_csv(OUT_BIOME_CSV, index=False)
    return out


def main() -> None:
    init_ee()
    print("1) Extracting v2 living biomass at 136 LAPIG Goiás 2022 forage cuts (30 m)...", flush=True)
    go_df = load_goias_cuts()
    res = extract_field_cuts(go_df)
    print(f"   Saved {OUT_FIELD_CSV} ({len(res)} rows)")

    o = res["obs_c_ab"].values
    anpp_c = res["v2_anpp_c22"].values
    print(f"\n   Field GO 2022 (n={len(o)}): mean={np.mean(o):.2f}, med={np.median(o):.2f}, "
          f"Q1={np.quantile(o, 0.25):.2f}, Q3={np.quantile(o, 0.75):.2f} Mg C/ha")

    print("\n   Sensitivity vs. 136 LAPIG GO 2022 cuts:")
    variants = [
        ("v2 Oficial (tau_ab=0.25)", anpp_c * 0.25),
        ("v2 Teste   (tau_ab=0.30)", anpp_c * 0.30),
        ("v2 Dossel  (tau_ab=0.35)", anpp_c * 0.35),
    ]
    for name, p in variants:
        bias = np.mean(p - o)
        mae = np.mean(np.abs(p - o))
        rmse = np.sqrt(np.mean((p - o) ** 2))
        print(f"     {name:<26} | mean={np.mean(p):.2f} med={np.median(p):.2f} | "
              f"Bias={bias:+.2f} ({100*bias/np.mean(o):+5.1f}%) | MAE={mae:.2f} | RMSE={rmse:.2f}")

    print("\n   Breakdown by field condition class (class_ded, lulc22 == 15):")
    c15 = res[res["lulc22"] == 15]
    for k in [4, 1, 2, 3, 5]:
        g = c15[c15["class_ded"] == k]
        if len(g):
            print(f"     class_ded={k} (n={len(g):2d}) | Campo={g['obs_c_ab'].mean():.2f} (med {g['obs_c_ab'].median():.2f}) | "
                  f"v2(0.25)={g['v2_c_ab22'].mean():.2f} (med {g['v2_c_ab22'].median():.2f}) | ANPP={g['v2_anpp_dm22'].mean():.2f}")

    print("\n2) Computing 2025 biome-level & Brazil-wide v2 living biomass stats (scale=5000 m)...", flush=True)
    bdf = compute_biome_stats_2025()
    print(f"   Saved {OUT_BIOME_CSV} ({len(bdf)} rows)\n")
    print(bdf[["region", "mat_c_mean", "tau_root_mean", "anpp_dm_p50", "c_ab_p50", "c_bg_p50", "c_total_p50", "c_total_p2", "c_total_p98", "rs_ratio_mean"]].to_string(index=False))


if __name__ == "__main__":
    main()
