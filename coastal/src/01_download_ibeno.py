import argparse
import os
from pathlib import Path
from coastsat import SDS_download, SDS_tools


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve CoastSat imagery for Ibeno AOI.")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="2025-01-01")
    parser.add_argument("--sitename", default="IBENO_SMOKE")
    parser.add_argument("--sats", nargs="+", default=["L8", "L9", "S2"])
    parser.add_argument(
        "--aoi",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_aoi.geojson"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("/home/dollars/portfolio/data/raw/coastal"),
    )
    args = parser.parse_args()

    project_name = os.environ.get("EE_PROJECT")
    if not project_name:
        raise RuntimeError("Set EE_PROJECT (e.g., export EE_PROJECT=ee-dollars) before running.")

    SDS_download.authenticate_and_initialize(project_name)
    polygon = SDS_tools.smallest_rectangle(SDS_tools.polygon_from_geojson(str(args.aoi)))

    inputs = {
        "polygon": polygon,
        "dates": [args.start, args.end],
        "sat_list": args.sats,
        "sitename": args.sitename,
        "filepath": str(args.out_dir),
    }
    metadata = SDS_download.retrieve_images(inputs)
    print("Retrieved missions:", list(metadata.keys()))


if __name__ == "__main__":
    main()
