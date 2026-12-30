import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Polygon

QC_DIR = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")
TRANSECT_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_transects_100m.geojson")


def build_band_polygon(geom: LineString, ref_dist: float, d_min: float, d_max: float) -> Polygon | None:
    """Build a screening polygon along a transect between two signed distances from ref."""
    if not (np.isfinite(d_min) and np.isfinite(d_max)):
        return None
    lo, hi = sorted([float(d_min), float(d_max)])
    if hi - lo < 0.5:
        hi = lo + 0.5
    p0 = geom.interpolate(max(0.0, ref_dist + lo))
    p1 = geom.interpolate(min(geom.length, ref_dist + hi))
    seg = LineString([p0, p1])
    return seg.buffer(55.0, cap_style=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="2050 Theil-Sen screening band + OSM exposure.")
    parser.add_argument("--annual-csv", type=Path, default=QC_DIR / "trends_hindcast/ibeno_annual_medians.csv")
    parser.add_argument("--rates-csv", type=Path, default=QC_DIR / "trends_hindcast/ibeno_transect_rates.csv")
    parser.add_argument("--transects-geojson", type=Path, default=TRANSECT_PATH)
    parser.add_argument("--osm-roads", type=Path, default=None, help="Optional OSM roads vector (EPSG/GeoJSON/GPKG)")
    parser.add_argument("--osm-places", type=Path, default=None, help="Optional OSM settlements/buildings vector")
    parser.add_argument("--target-year", type=int, default=2050)
    parser.add_argument("--epsg", type=int, default=32632)
    parser.add_argument("--out-dir", type=Path, default=QC_DIR / "projection_2050")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    annual = pd.read_csv(args.annual_csv)
    rates = pd.read_csv(args.rates_csv)
    transects = gpd.read_file(args.transects_geojson).to_crs(args.epsg)

    last_obs = (
        annual.sort_values("year")
        .groupby("transect_id", as_index=False)
        .last()[["transect_id", "year", "median_m"]]
        .rename(columns={"year": "anchor_year", "median_m": "anchor_m"})
    )
    m = rates.merge(last_obs, on="transect_id", how="left")
    dt = args.target_year - m["anchor_year"]

    m["proj_2050_ts_m"] = m["anchor_m"] + m["theil_sen_slope_m_yr"] * dt
    m["proj_2050_ci95_lo_m"] = m["anchor_m"] + m["theil_sen_ci95_lo"] * dt
    m["proj_2050_ci95_hi_m"] = m["anchor_m"] + m["theil_sen_ci95_hi"] * dt
    hc_path = args.out_dir.parent / "trends_hindcast" / "ibeno_hindcast_skill.csv"
    if hc_path.exists():
        hc = pd.read_csv(hc_path)[["transect_id", "rmse_theil_sen_m"]]
        m = m.merge(hc, on="transect_id", how="left")
    rmse_ts = m["rmse_theil_sen_m"].to_numpy(dtype=float) if "rmse_theil_sen_m" in m else np.full(len(m), 21.91)
    med_rmse = float(np.nanmedian(rmse_ts)) if np.any(np.isfinite(rmse_ts)) else 21.91
    rmse_ts = np.where(np.isfinite(rmse_ts), rmse_ts, med_rmse)
    slope_half = 0.5 * (m["proj_2050_ci95_hi_m"] - m["proj_2050_ci95_lo_m"]).abs().to_numpy(dtype=float)
    quad_half = np.sqrt(np.square(slope_half) + np.square(rmse_ts))
    m["proj_2050_ci95_lo_m"] = m["proj_2050_ts_m"] - quad_half
    m["proj_2050_ci95_hi_m"] = m["proj_2050_ts_m"] + quad_half
    m["proj_2050_band_width_m"] = 2.0 * quad_half

    proj_csv = args.out_dir / "ibeno_2050_theilsen_band.csv"
    m.to_csv(proj_csv, index=False)

    gdf = transects.merge(m, on="transect_id", how="inner")
    polys = []
    for row in gdf.itertuples():
        ref_dist = row.geometry.length / 2.0
        poly = build_band_polygon(row.geometry, ref_dist, row.proj_2050_ci95_lo_m, row.proj_2050_ci95_hi_m)
        polys.append(poly)

    band_gdf = gpd.GeoDataFrame(gdf.drop(columns=["geometry"]), geometry=polys, crs=args.epsg).dropna(subset=["geometry"])
    band_path = args.out_dir / "ibeno_2050_band.gpkg"
    band_gdf.to_file(band_path, driver="GPKG")

    exposure = {"roads_intersected": None, "places_intersected": None}
    if args.osm_roads and args.osm_roads.exists():
        roads = gpd.read_file(args.osm_roads).to_crs(args.epsg)
        road_hits = gpd.overlay(roads, band_gdf[["transect_id", "geometry"]], how="intersection")
        road_hits.to_file(args.out_dir / "osm_roads_in_2050_band.gpkg", driver="GPKG")
        exposure["roads_intersected"] = int(len(road_hits))

    if args.osm_places and args.osm_places.exists():
        places = gpd.read_file(args.osm_places).to_crs(args.epsg)
        place_hits = gpd.overlay(places, band_gdf[["transect_id", "geometry"]], how="intersection")
        place_hits.to_file(args.out_dir / "osm_places_in_2050_band.gpkg", driver="GPKG")
        exposure["places_intersected"] = int(len(place_hits))

    summary = {
        "target_year": args.target_year,
        "model_kept": "Theil-Sen (GBM dropped: 28.36 m vs 21.91 m median hindcast RMSE)",
        "band_gpkg": str(band_path),
        "median_2050_band_width_m": round(float(m["proj_2050_band_width_m"].median()), 1),
        "band_uncertainty_formula": "2 * sqrt((0.5 * slope_ci95_width)**2 + rmse_theil_sen_m**2)",
        "osm_exposure": exposure,
        "disclaimer": "Screening-level shoreline projection; not a coastal engineering or design assessment.",
    }
    (args.out_dir / "projection_2050_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
