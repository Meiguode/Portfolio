import argparse
import subprocess
import sys
from datetime import timezone
from pathlib import Path
import numpy as np
import pandas as pd
import pyfes
from coastsat import SDS_slope

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fes-yaml", type=Path, required=True)
    ap.add_argument("--lon", type=float, default=7.97)
    ap.add_argument("--lat", type=float, default=4.55)
    ap.add_argument("--slopes", nargs="+", default=["0.05", "0.10", "0.15"])
    args = ap.parse_args()

    qc_dir = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")
    raw = pd.read_csv(qc_dir / "ibeno_raw_transect_intersects.csv")

    cfg = pyfes.config.load(str(args.fes_yaml))
    ocean_tide = cfg.models["tide"]
    load_tide = cfg.models["radial"]

    centroid = [args.lon + 360.0 if args.lon < 0 else args.lon, args.lat]
    dates_utc = [
        pd.Timestamp(d).tz_localize(timezone.utc).to_pydatetime()
        if pd.Timestamp(d).tzinfo is None
        else pd.Timestamp(d).tz_convert(timezone.utc).to_pydatetime()
        for d in sorted(raw["date"].unique())
    ]
    tides = SDS_slope.compute_tide_dates(centroid, dates_utc, ocean_tide, load_tide)
    tide_csv = qc_dir / "ibeno_fes2022_tides.csv"
    pd.DataFrame({
        "date": [d.strftime("%Y-%m-%d %H:%M:%S") for d in dates_utc],
        "tide_m": np.asarray(tides, dtype=float),
    }).to_csv(tide_csv, index=False)

    py = sys.executable
    subprocess.run([py, "/home/dollars/portfolio/coastal/src/06_qc_filter_and_tides.py",
                    "--tide-csv", str(tide_csv), "--slopes", *args.slopes, "--default-slope", "0.10"], check=True)
    subprocess.run([py, "/home/dollars/portfolio/coastal/src/07_trends_and_hindcast.py",
                    "--min-years-for-rate", "5", "--hindcast-cutoff", "2012"], check=True)
    subprocess.run([py, "/home/dollars/portfolio/coastal/src/08_project_2050_and_osm.py",
                    "--target-year", "2050",
                    "--osm-roads", str(qc_dir / "osm/ibeno_roads.geojson"),
                    "--osm-places", str(qc_dir / "osm/ibeno_places.geojson")], check=True)

if __name__ == "__main__":
    main()
