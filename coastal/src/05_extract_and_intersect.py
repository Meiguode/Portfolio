import argparse
import json
import pickle
from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point

PKL_PATH = Path("/home/dollars/portfolio/data/raw/coastal/IBENO_25KM/IBENO_25KM_metadata.pkl")
REF_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_ref_shoreline.geojson")
TRANSECT_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_transects_100m.geojson")
OUT_DIR = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")


def check_transect_crossings(gdf_32632: gpd.GeoDataFrame) -> int:
    crossings = 0
    geoms = list(gdf_32632.geometry)
    for i, g1 in enumerate(geoms):
        for j in range(i + 2, len(geoms)):
            if g1.intersects(geoms[j]):
                crossings += 1
    return crossings


def nearest_point(geom, anchor: Point) -> Point | None:
    if geom is None or geom.is_empty:
        return None
    if isinstance(geom, Point):
        return geom
    geoms = getattr(geom, "geoms", None)
    if not geoms:
        return None
    pts = [g for g in geoms if isinstance(g, Point)]
    return min(pts, key=lambda p: p.distance(anchor)) if pts else None


def safe_float(val) -> float:
    if val is None:
        return float("nan")
    try:
        return float(val)
    except (TypeError, ValueError):
        return float("nan")


def main() -> None:
    parser = argparse.ArgumentParser(description="Intersect CoastSat output shorelines with 100 m transects.")
    parser.add_argument("--output-pkl", type=Path, default=OUT_DIR / "IBENO_25KM_output.pkl")
    parser.add_argument("--epsg", type=int, default=32632)
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    transects = gpd.read_file(TRANSECT_PATH).to_crs(args.epsg)
    ref_line = gpd.read_file(REF_PATH).to_crs(args.epsg).geometry.iloc[0]

    n_cross = check_transect_crossings(transects)
    print(f"Transects: {len(transects)} | Self-crossings (non-adjacent): {n_cross}")

    if not args.output_pkl.exists():
        print(f"No CoastSat output pickle yet at {args.output_pkl}.")
        print("Run your QC extraction first (saving output.pkl + kept_per_year.json), then re-run this script.")
        return

    with args.output_pkl.open("rb") as f:
        output = pickle.load(f)

    # Precompute reference shoreline projection per transect (handles MultiPoint/empty safely)
    transect_anchors = []
    for row in transects.itertuples():
        anchor = row.geometry.interpolate(0.5, normalized=True)
        ref_pt = nearest_point(row.geometry.intersection(ref_line), anchor)
        ref_dist = row.geometry.project(ref_pt) if ref_pt is not None else row.geometry.length / 2.0
        transect_anchors.append((row.transect_id, row.chainage_m, row.geometry, anchor, ref_dist))

    # Normalize CoastSat output whether nested by mission or flat
    records = []
    kept_by_year = Counter()
    mission_entries = (
        [(k, v) for k, v in output.items() if isinstance(v, dict) and "dates" in v]
        if isinstance(output, dict)
        else []
    )
    if not mission_entries and isinstance(output, dict) and "dates" in output:
        mission_entries = [("ALL", output)]

    for sat, sat_out in mission_entries:
        dates = sat_out.get("dates", [])
        shorelines = sat_out.get("shorelines", [])
        satnames = sat_out.get("satname", [sat] * len(dates))
        clouds = sat_out.get("cloud_cover", [np.nan] * len(dates))
        geoaccs = sat_out.get("geoaccuracy", [np.nan] * len(dates))
        filenames = sat_out.get("filename", [""] * len(dates))

        for idx, (dt, sl) in enumerate(zip(dates, shorelines)):
            if sl is None or len(sl) < 2:
                continue
            year = str(dt)[:4]
            kept_by_year[year] += 1
            sl_arr = np.asarray(sl)
            if sl_arr.ndim != 2 or sl_arr.shape[0] < 2 or sl_arr.shape[1] < 2:
                continue
            sl_line = LineString(sl_arr[:, :2])

            scene_sat = satnames[idx] if idx < len(satnames) else sat
            scene_cloud = safe_float(clouds[idx]) if idx < len(clouds) else float("nan")
            scene_geo = safe_float(geoaccs[idx]) if idx < len(geoaccs) else float("nan")
            scene_file = filenames[idx] if idx < len(filenames) else ""

            for tid, chainage, geom, anchor, ref_dist in transect_anchors:
                best_pt = nearest_point(geom.intersection(sl_line), anchor)
                if best_pt is None:
                    continue
                hit_dist = geom.project(best_pt)
                records.append(
                    {
                        "date": str(dt),
                        "year": int(year) if year.isdigit() else None,
                        "sat": scene_sat,
                        "cloud_cover": scene_cloud,
                        "geoaccuracy": scene_geo,
                        "filename": scene_file,
                        "transect_id": tid,
                        "chainage_m": chainage,
                        "dist_m": float(hit_dist - ref_dist),
                        "x": float(best_pt.x),
                        "y": float(best_pt.y),
                    }
                )

    df = pd.DataFrame(records)
    csv_path = OUT_DIR / "ibeno_raw_transect_intersects.csv"
    df.to_csv(csv_path, index=False)
    (OUT_DIR / "kept_per_year.json").write_text(json.dumps(dict(sorted(kept_by_year.items())), indent=2) + "\n")
    print(f"Wrote {len(df)} transect intersections -> {csv_path}")


if __name__ == "__main__":
    main()
