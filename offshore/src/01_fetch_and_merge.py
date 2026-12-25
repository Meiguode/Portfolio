import argparse
import zipfile
from pathlib import Path
import cdsapi
import numpy as np
import pandas as pd


def fetch_era5_zip(lat: float, lon: float, start_year: int, end_year: int, out_zip: Path) -> None:
    req = {
        "variable": [
            "significant_height_of_combined_wind_waves_and_swell",
            "mean_wave_period",
            "mean_wave_direction",
            "10m_u_component_of_wind",
            "10m_v_component_of_wind",
        ],
        "location": {"longitude": lon, "latitude": lat},
        "date": [f"{start_year}-01-01/{end_year}-12-31"],
        "data_format": "csv",
    }
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    cdsapi.Client().retrieve("reanalysis-era5-single-levels-timeseries", req, str(out_zip))


def load_and_merge_csvs(extract_dir: Path) -> pd.DataFrame:
    csv_files = sorted(extract_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {extract_dir}")

    frames = []
    for path in csv_files:
        df = pd.read_csv(path)
        time_col = next((c for c in df.columns if "time" in c.lower() or "date" in c.lower()), None)
        if time_col is None:
            raise ValueError(f"Could not find timestamp column in {path.name}: {list(df.columns)}")

        df["valid_time"] = pd.to_datetime(df[time_col], utc=True)
        df = df.drop_duplicates(subset=["valid_time"]).set_index("valid_time")
        drop_cols = [time_col] if time_col in df.columns else []
        df = df.drop(columns=drop_cols)
        frames.append(df)

    merged = pd.concat(frames, axis=1)
    merged = merged.loc[:, ~merged.columns.duplicated()].sort_index()
    return merged



def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lat", type=float, default=4.0)
    parser.add_argument("--lon", type=float, default=7.5)
    parser.add_argument("--start-year", type=int, default=2024)
    parser.add_argument("--end-year", type=int, default=2024)
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    repo_root = Path.home() / "portfolio"
    raw_dir = repo_root / "data" / "raw" / "offshore"
    out_zip = raw_dir / f"era5_{args.start_year}_{args.end_year}.zip"
    extract_dir = raw_dir / f"extracted_{args.start_year}_{args.end_year}"
    out_parquet = repo_root / "data" / "processed" / "offshore" / f"era5_{args.start_year}_{args.end_year}.parquet"

    if not args.skip_download:
        fetch_era5_zip(args.lat, args.lon, args.start_year, args.end_year, out_zip)

    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "r") as zf:
        zf.extractall(extract_dir)

    merged = load_and_merge_csvs(extract_dir)

    # Hourly completeness audit
    full_idx = pd.date_range(
        f"{args.start_year}-01-01 00:00:00+00:00",
        f"{args.end_year}-12-31 23:00:00+00:00",
        freq="h",
    )
    missing_hours = full_idx.difference(merged.index)
    merged = merged.reindex(full_idx)

    # Compute wind speed if u10/v10 columns are present
    u_col = next((c for c in merged.columns if "u10" in c.lower() or "10m_u" in c.lower()), None)
    v_col = next((c for c in merged.columns if "v10" in c.lower() or "10m_v" in c.lower()), None)
    if u_col and v_col:
        merged["wind_speed_10m"] = np.sqrt(merged[u_col] ** 2 + merged[v_col] ** 2)

    out_parquet.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(out_parquet, engine="pyarrow")

    print(f"Saved: {out_parquet}")
    print(f"Rows: {len(merged)} | Missing hours vs full grid: {len(missing_hours)}")
    print(f"Columns: {list(merged.columns)}")


if __name__ == "__main__":
    main()
