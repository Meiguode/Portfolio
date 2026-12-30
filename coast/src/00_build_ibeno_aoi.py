import argparse
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import geopandas as gpd
from coastsat import SDS_tools


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Ibeno sandy-beach AOI GeoJSON.")
    parser.add_argument("--lon-min", type=float, default=7.99)
    parser.add_argument("--lon-max", type=float, default=8.22)
    parser.add_argument("--lat-min", type=float, default=4.53)
    parser.add_argument("--lat-max", type=float, default=4.59)
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "data/processed/coastal/ibeno_aoi.geojson",
    )
    args = parser.parse_args()

    coords = [[
        [args.lon_min, args.lat_min],
        [args.lon_max, args.lat_min],
        [args.lon_max, args.lat_max],
        [args.lon_min, args.lat_max],
        [args.lon_min, args.lat_min],
    ]]
    rect = SDS_tools.smallest_rectangle(coords)

    payload = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {
                "name": "ibeno_25km_open_sand",
                "crs": "EPSG:4326",
                "notes": "Draft bounding box east of Qua Iboe mouth; excludes main Obio Iyata wetland channels.",
            },
            "geometry": {"type": "Polygon", "coordinates": rect},
        }],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n")

    gdf = gpd.read_file(args.out)
    utm = gdf.to_crs("EPSG:32632")
    minx, miny, maxx, maxy = utm.total_bounds
    print(f"Wrote {args.out} | W-E: {(maxx-minx)/1000:.2f} km | S-N: {(maxy-miny)/1000:.2f} km")


if __name__ == "__main__":
    main()
