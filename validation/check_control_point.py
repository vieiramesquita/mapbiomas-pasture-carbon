"""
Diagnostic script to inspect living plant carbon stocks (export_pasture_carbon_stocks_v2.js)
at a reference pasture coordinate (-49.271476, -16.602731) using GPW uGPP, MapBiomas LULC,
and ERA5-Land temperature-driven root residence time (Gill & Jackson 2000).
"""

import math
import ee

LON = -49.271476
LAT = -16.602731
YEARS = ["2020", "2021", "2022", "2023", "2024", "2025"]

LUE_EMP = 0.50
DM_CONVERSION = 2.30
C_FRAC = 0.43                  # Ma et al. (2018)
F_BNPP = 0.45                  # Hui & Jackson (2006)
BNPP_TO_ANPP = F_BNPP / (1.0 - F_BNPP)
TAU_AB = 0.25                  # Scurlock et al. (2002); Sbrissia et al. (2010); Paiva et al. (2011) (~91 d)
RT_PRE = 0.2884                # Gill & Jackson (2000)
RT_TEMP = 0.046                # Gill & Jackson (2000)


def init_ee() -> None:
    try:
        ee.Initialize()
    except Exception:
        ee.Initialize(project="mapbiomas-brazil")


def main() -> None:
    init_ee()
    point = ee.Geometry.Point([LON, LAT])

    ugpp_col = ee.ImageCollection("projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m")
    mapbiomas = ee.Image(
        "projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3"
    )
    era5_monthly = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
    era5_proj = era5_monthly.first().select("temperature_2m").projection()

    bands = []
    for y in YEARS:
        bands.append(mapbiomas.select(f"classification_{y}").rename(f"lulc_{y}"))
        bands.append(ugpp_col.filter(ee.Filter.eq("system:index", y)).first().rename(f"ugpp_{y}"))
        start_d = ee.Date.fromYMD(int(y), 1, 1)
        mat_raw = (
            era5_monthly.filterDate(start_d, start_d.advance(1, "year"))
            .select("temperature_2m")
            .mean()
            .subtract(273.15)
            .setDefaultProjection(era5_proj)
        )
        mat_c = (
            mat_raw.unmask(mat_raw.focalMean(2, "square", "pixels"))
            .setDefaultProjection(era5_proj)
            .resample("bilinear")
            .rename(f"mat_{y}")
        )
        bands.append(mat_c)

    vals = ee.Image.cat(bands).reduceRegion(ee.Reducer.first(), point, 30).getInfo()

    print(f"Target coordinate: ({LON}, {LAT})")
    print("IPCC 2006/2019 Table 6.4 (Tropical Moist/Wet): AGB ~2.9 Mg C/ha, Total ~7.6 Mg C/ha\n")
    header = (
        f"{'Year':<6} {'LULC':<5} {'MAT_C':>6} {'tau_rt':>7} | "
        f"{'ANPP_DM':>8} {'ANPP_C':>7} {'BNPP_C':>7} | "
        f"{'C_ab':>6} {'C_bg':>6} {'C_total':>8}"
    )
    print(header)
    print("-" * len(header))

    for y in YEARS:
        lulc = vals[f"lulc_{y}"]
        ugpp = vals[f"ugpp_{y}"] * 0.01
        mat_c = vals[f"mat_{y}"]
        k_root = RT_PRE * math.exp(RT_TEMP * mat_c)
        tau_root = 1.0 / k_root

        anpp_dm = ugpp * LUE_EMP * DM_CONVERSION
        anpp_c = anpp_dm * C_FRAC
        bnpp_c = anpp_c * BNPP_TO_ANPP

        c_ab = anpp_c * TAU_AB
        c_bg = bnpp_c * tau_root
        c_tot = c_ab + c_bg

        print(
            f"{y:<6} {str(lulc):<5} {mat_c:>6.2f} {tau_root:>7.2f} | "
            f"{anpp_dm:>8.2f} {anpp_c:>7.2f} {bnpp_c:>7.2f} | "
            f"{c_ab:>6.2f} {c_bg:>6.2f} {c_tot:>8.2f}"
        )


if __name__ == "__main__":
    main()
