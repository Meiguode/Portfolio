import json
import pickle
from collections import Counter
from pathlib import Path
from coastsat import SDS_preprocess, SDS_shoreline, SDS_tools

SITE_DIR = Path("/home/dollars/portfolio/data/raw/coastal/IBENO_25KM")
AOI_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_aoi.geojson")
OUT_DIR = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pkl_path = SITE_DIR / "IBENO_25KM_metadata.pkl"
    with pkl_path.open("rb") as f:
        metadata = pickle.load(f)

    # Keep AOI polygon in CoastSat format for reference shoreline digitization
    polygon = SDS_tools.smallest_rectangle(SDS_tools.polygon_from_geojson(str(AOI_PATH)))

    settings = {
        "inputs": {
            "polygon": polygon,
            "dates": ["1985-01-01", "2025-12-31"],
            "sat_list": ["L5", "L7", "L8", "L9", "S2"],
            "sitename": "IBENO_25KM",
            "filepath": str(SITE_DIR.parent),
        },
        "cloud_thresh": 0.5,
        "dist_clouds": 300,
        "output_epsg": 32632,
        "check_detection": True,     # Visual QC on; reject cloudy/wrong detections
        "adjust_detection": False,
        "save_figure": True,
        "min_beach_area": 1000,
        "min_length_sl": 500,
        "cloud_mask_issue": False,
        "sand_color": "default",
        "pan_off": False,
        "s2cloudless_prob": 40,
        "landsat_collection": "C02",
    }

    # Step 3a: Digitize reference shoreline interactively on a clear image
    settings["reference_shoreline"] = SDS_preprocess.get_reference_sl(metadata, settings)

    # Step 3b: Extract shorelines with visual checking enabled
    output = SDS_shoreline.extract_shorelines(metadata, settings)

    # Save raw extraction bundle and per-year kept counts for LOGBOOK.md
    out_pkl = OUT_DIR / "IBENO_25KM_output.pkl"
    with out_pkl.open("wb") as f:
        pickle.dump(output, f)

    kept_by_year = Counter()
    for sat, sat_out in output.items():
        if sat == "dates":
            continue
        for dt in sat_out.get("dates", []):
            kept_by_year[str(dt)[:4]] += 1

    summary_path = OUT_DIR / "kept_per_year.json"
    summary_path.write_text(json.dumps(dict(sorted(kept_by_year.items())), indent=2) + "\n")
    print(f"Saved {out_pkl} and {summary_path}")


if __name__ == "__main__":
    main()
