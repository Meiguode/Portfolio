import argparse
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import LineString

REF_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_ref_shoreline.geojson")
OUT_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_transects_100m.geojson")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate shore-normal transects along reference shoreline.")
    parser.add_argument("--spacing-m", type=float, default=100.0)
    parser.add_argument("--half-length-m", type=float, default=500.0, help="Total length is 2 * half_length_m")
    parser.add_argument("--smooth-step", type=int, default=3, help="Vertex step for tangent estimation")
    args = parser.parse_args()

    ref = gpd.read_file(REF_PATH).to_crs(32632)
    line = ref.geometry.iloc[0]
    total_len = line.length
    distances = np.arange(0.0, total_len + 1e-6, args.spacing_m)

    # Sample smoothed centerline points to compute stable shore normals
    step = max(1, args.smooth_step)
    rows = []
    for i, d in enumerate(distances):
        p = line.interpolate(d)
        d_prev = max(0.0, d - args.spacing_m * step)
        d_next = min(total_len, d + args.spacing_m * step)
        p_prev = line.interpolate(d_prev)
        p_next = line.interpolate(d_next)

        dx = p_next.x - p_prev.x
        dy = p_next.y - p_prev.y
        norm = math.hypot(dx, dy)
        if norm == 0:
            continue

        # Unit tangent (t) and perpendicular normal (n)
        tx, ty = dx / norm, dy / norm
        nx, ny = -ty, tx

        p_start = (p.x - nx * args.half_length_m, p.y - ny * args.half_length_m)
        p_end = (p.x + nx * args.half_length_m, p.y + ny * args.half_length_m)
        rows.append(
            {
                "transect_id": f"T{i:03d}",
                "chainage_m": round(float(d), 1),
                "geometry": LineString([p_start, p_end]),
            }
        )

    gdf = gpd.GeoDataFrame(rows, crs="EPSG:32632").to_crs("EPSG:4326")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(OUT_PATH, driver="GeoJSON")
    print(f"Wrote {len(gdf)} transects ({args.spacing_m} m spacing, {args.half_length_m*2:.0f} m total) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
