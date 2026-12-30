import argparse
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
from coastsat import SDS_download, SDS_tools


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve CoastSat imagery for Ibeno AOI.")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--start-year", type=int, default=1990)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--sitename", default="IBENO_SMOKE")
    parser.add_argument("--sats", nargs="+", default=["L8", "L9", "S2"])
    parser.add_argument(
        "--aoi",
        type=Path,
        default=ROOT / "data/processed/coastal/ibeno_aoi.geojson",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data/raw/coastal",
    )
    args = parser.parse_args()

    project_name = os.environ.get("EE_PROJECT")
    if not project_name:
        raise RuntimeError("Set EE_PROJECT (e.g., export EE_PROJECT=ee-dollars) before running.")

    SDS_download.authenticate_and_initialize(project_name)
    polygon = SDS_tools.smallest_rectangle(SDS_tools.polygon_from_geojson(str(args.aoi)))

    inputs = {
        "polygon": polygon,
        "dates": [
            args.start if args.start is not None else f"{args.start_year}-01-01",
            args.end if args.end is not None else f"{args.end_year}-12-31",
        ],
        "sat_list": args.sats,
        "sitename": args.sitename,
        "filepath": str(args.out_dir),
    }
    metadata = SDS_download.retrieve_images(inputs)
    print("Retrieved missions:", list(metadata.keys()))


if __name__ == "__main__":
    main()
