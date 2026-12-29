import argparse
import json
import pickle
from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
from coastsat import SDS_preprocess, SDS_shoreline, SDS_tools

SITE_DIR = Path("/home/dollars/portfolio/data/raw/coastal/IBENO_25KM")
REF_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_ref_shoreline.geojson")
AOI_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_aoi.geojson")
OUT_DIR = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")


def parse_meta_flags(site_dir: Path) -> dict[str, str]:
    """Read per-scene quality/georeferencing flags from meta/*.txt if present."""
    flags: dict[str, str] = {}
    meta_dir = site_dir / "meta"
    if not meta_dir.exists():
        return flags
    for txt in sorted(meta_dir.glob("*.txt")):
        for line in txt.read_text(errors="ignore").splitlines():
            parts = line.strip().split()
            if len(parts) >= 2:
                flags[parts[0]] = parts[-1]
    return flags


def filter_metadata_slice(
    metadata: dict,
    sats: list[str],
    start_year: int,
    end_year: int,
    flags: dict[str, str],
) -> dict:
    sliced: dict = {}
    for sat in sats:
        if sat not in metadata:
            continue
        sat_meta = metadata[sat]
        dates = sat_meta.get("dates", [])
        filenames = sat_meta.get("filenames", [])
        georef = sat_meta.get("georef", [])
        keep_idx = []
        for i, dt in enumerate(dates):
            yr_str = str(dt)[:4]
            if not yr_str.isdigit():
                continue
            yr = int(yr_str)
            if not (start_year <= yr <= end_year):
                continue
            fname = filenames[i] if i < len(filenames) else ""
            stem = Path(fname).stem
            flag = flags.get(stem, "")
            g_flag = georef[i] if i < len(georef) else ""
            if sat == "S2" and ("FAILED" in flag.upper() or "FAILED" in str(g_flag).upper()):
                continue
            keep_idx.append(i)

        if not keep_idx:
            continue

        new_entry = {}
        n_total = len(dates)
        for k, v in sat_meta.items():
            if isinstance(v, list) and len(v) == n_total:
                new_entry[k] = [v[i] for i in keep_idx]
            elif isinstance(v, np.ndarray) and v.shape[0] == n_total:
                new_entry[k] = v[keep_idx]
            else:
                new_entry[k] = v
        sliced[sat] = new_entry
    return sliced


def main() -> None:
    parser = argparse.ArgumentParser(description="Bounded CoastSat QC extraction slice.")
    parser.add_argument("--sats", nargs="+", default=["S2", "L8"])
    parser.add_argument("--start-year", type=int, default=2023)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--no-check", action="store_true", help="Disable interactive check_detection")
    parser.add_argument("--epsg", type=int, default=32632)
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (SITE_DIR / "IBENO_25KM_metadata.pkl").open("rb") as f:
        metadata = pickle.load(f)

    flags = parse_meta_flags(SITE_DIR)
    meta_slice = filter_metadata_slice(metadata, args.sats, args.start_year, args.end_year, flags)
    if not meta_slice:
        raise RuntimeError("Slice is empty after year/S2-FAILED filtering.")

    ref_32632 = gpd.read_file(REF_PATH).to_crs(args.epsg)
    ref_coords = np.asarray(ref_32632.geometry.iloc[0].coords)[:, :2]

    polygon = SDS_tools.smallest_rectangle(SDS_tools.polygon_from_geojson(str(AOI_PATH)))
    settings = {
        "inputs": {
            "polygon": polygon,
            "dates": [f"{args.start_year}-01-01", f"{args.end_year}-12-31"],
            "sat_list": list(meta_slice.keys()),
            "sitename": "IBENO_25KM",
            "filepath": str(SITE_DIR.parent),
        },
        "cloud_thresh": 0.5,
        "dist_clouds": 300,
        "output_epsg": args.epsg,
        "check_detection": not args.no_check,
        "adjust_detection": False,
        "save_figure": True,
        "min_beach_area": 1000,
        "min_length_sl": 500,
        "cloud_mask_issue": False,
        "sand_color": "default",
        "pan_off": False,
        "s2cloudless_prob": 40,
        "landsat_collection": "C02",
        "reference_shoreline": ref_coords,
        "max_dist_ref": 300,
    }

    output = SDS_shoreline.extract_shorelines(meta_slice, settings)

    out_pkl = OUT_DIR / "IBENO_25KM_output.pkl"
    with out_pkl.open("wb") as f:
        pickle.dump(output, f)

    kept_by_year = Counter()
    if isinstance(output, dict):
        if "dates" in output:
            for dt in output["dates"]:
                kept_by_year[str(dt)[:4]] += 1
        else:
            for sat, sat_out in output.items():
                if isinstance(sat_out, dict):
                    for dt in sat_out.get("dates", []):
                        kept_by_year[str(dt)[:4]] += 1

    (OUT_DIR / "kept_per_year.json").write_text(
        json.dumps(dict(sorted(kept_by_year.items())), indent=2) + "\n"
    )
    print(f"Saved {out_pkl} | Keys: {list(output.keys()) if isinstance(output, dict) else type(output)}")


if __name__ == "__main__":
    main()
