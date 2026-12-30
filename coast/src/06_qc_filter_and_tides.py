import argparse
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

import numpy as np
import pandas as pd

QC_DIR = ROOT / "data/processed/coastal/ibeno_25km_qc"
DEFAULT_IN = QC_DIR / "ibeno_raw_transect_intersects.csv"
DEFAULT_OUT = QC_DIR / "ibeno_tidally_corrected_intersects.csv"
DEFAULT_SUMMARY = QC_DIR / "qc_tides_summary.json"


def compute_mad_spikes(df: pd.DataFrame, window: int = 5, z_thresh: float = 4.0) -> pd.Series:
    """Flag per-transect temporal spikes using rolling median and MAD (scale-invariant)."""
    is_spike = pd.Series(False, index=df.index)
    for _, grp in df.sort_values("date_dt").groupby("transect_id", sort=False):
        s = grp["dist_m"]
        med = s.rolling(window=window, center=True, min_periods=1).median()
        abs_dev = (s - med).abs()
        mad = abs_dev.rolling(window=window, center=True, min_periods=1).median()
        # 1.4826 converts MAD to Gaussian sigma; guard zero-MAD segments with fallback
        sigma = 1.4826 * mad
        fallback_sigma = max(float(abs_dev.quantile(0.75)), 25.0)
        eff_sigma = sigma.where(sigma > 5.0, fallback_sigma)
        flagged = (abs_dev > z_thresh * eff_sigma) & (abs_dev > 40.0)
        is_spike.loc[flagged.index] = flagged
    return is_spike


def load_tide_table(tide_csv: Path | None) -> pd.DataFrame | None:
    """
    Optional external tide table with columns: date (or timestamp) and tide_m.
    If omitted, script runs in dry-run mode (tide_m = 0.0) so slope-sensitivity
    wiring can be verified before FES2022 values are merged.
    """
    if tide_csv is None:
        return None
    tides = pd.read_csv(tide_csv)
    date_col = "date" if "date" in tides.columns else tides.columns[0]
    tide_col = "tide_m" if "tide_m" in tides.columns else "tide"
    tides["date_dt"] = pd.to_datetime(tides[date_col], utc=True, errors="coerce").dt.tz_localize(None)
    tides["tide_m"] = pd.to_numeric(tides[tide_col], errors="coerce")
    tides = tides.dropna(subset=["date_dt", "tide_m"]).sort_values("date_dt")
    return tides[["date_dt", "tide_m"]]


def attach_tides(df: pd.DataFrame, tides: pd.DataFrame | None, tol_hours: float = 6.0) -> tuple[pd.Series, str]:
    if tides is None or tides.empty:
        return pd.Series(0.0, index=df.index), "dry_run_zero_tide"

    left = df[["date_dt"]].copy()
    left["_orig_idx"] = df.index
    left = left.sort_values("date_dt")
    merged = pd.merge_asof(
        left,
        tides,
        on="date_dt",
        direction="nearest",
        tolerance=pd.Timedelta(hours=tol_hours),
    )
    tide_series = pd.Series(merged["tide_m"].to_numpy(), index=merged["_orig_idx"]).reindex(df.index)
    return tide_series, f"merge_asof_tol_{tol_hours}h"


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated QC, FES2022 tidal correction, and slope sensitivity.")
    parser.add_argument("--input-csv", type=Path, default=DEFAULT_IN)
    parser.add_argument("--output-csv", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--summary-json", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--tide-csv", type=Path, default=None, help="Optional FES2022 tide table (date, tide_m)")
    parser.add_argument("--ref-tide-m", type=float, default=0.0, help="Reference datum tide level (m)")
    parser.add_argument("--max-abs-dist-m", type=float, default=340.0, help="Hard envelope inside +/-350 m transect")
    parser.add_argument("--max-cloud", type=float, default=0.80, help="Drop scenes above this cloud fraction")
    parser.add_argument("--mad-window", type=int, default=5)
    parser.add_argument("--mad-z", type=float, default=4.0)
    parser.add_argument("--slopes", nargs="+", type=float, default=[0.05, 0.10, 0.15])
    parser.add_argument("--default-slope", type=float, default=0.10)
    parser.add_argument("--align-sat-median", action="store_true", help="Subtract per-sat median offset relative to L8")
    args = parser.parse_args()

    df = pd.read_csv(args.input_csv)
    n_raw = len(df)
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date_dt", "dist_m"]).copy()

    # 1. Metadata & envelope QC
    cloud_ok = df["cloud_cover"].isna() | (df["cloud_cover"] <= args.max_cloud)
    env_ok = df["dist_m"].abs() <= args.max_abs_dist_m
    df["qc_pass_meta_env"] = cloud_ok & env_ok

    # 2. Per-transect MAD spike detection on envelope-valid rows
    df["qc_spike"] = False
    valid_idx = df.index[df["qc_pass_meta_env"]]
    df.loc[valid_idx, "qc_spike"] = compute_mad_spikes(
        df.loc[valid_idx], window=args.mad_window, z_thresh=args.mad_z
    )
    df["qc_keep"] = df["qc_pass_meta_env"] & (~df["qc_spike"])

    # 3. Optional sensor-offset diagnostic/alignment (keep raw dist_m intact)
    df["dist_sat_aligned_m"] = df["dist_m"]
    sat_offsets = {}
    if args.align_sat_median and "sat" in df.columns:
        kept = df[df["qc_keep"]]
        ref_med = kept.loc[kept["sat"] == "L8", "dist_m"].median()
        if pd.isna(ref_med):
            ref_med = kept["dist_m"].median()
        for sat, grp in kept.groupby("sat"):
            offset = float(grp["dist_m"].median() - ref_med)
            sat_offsets[sat] = round(offset, 3)
            df.loc[df["sat"] == sat, "dist_sat_aligned_m"] = df.loc[df["sat"] == sat, "dist_m"] - offset

    # 4. Tide join + slope-sensitivity corrections: corrected = dist + (tide - ref_tide) / slope
    tides = load_tide_table(args.tide_csv)
    tide_m, tide_mode = attach_tides(df, tides)
    df["tide_m"] = tide_m
    df["ref_tide_m"] = args.ref_tide_m

    slope_cols = []
    for slope in args.slopes:
        tag = f"{slope:.2f}".replace(".", "p")
        col = f"dist_tide_corr_s{tag}_m"
        df[col] = df["dist_sat_aligned_m"] + (df["tide_m"] - args.ref_tide_m) / slope
        slope_cols.append((slope, col))

    default_tag = f"{args.default_slope:.2f}".replace(".", "p")
    default_col = f"dist_tide_corr_s{default_tag}_m"
    if default_col not in df.columns:
        df[default_col] = df["dist_sat_aligned_m"] + (df["tide_m"] - args.ref_tide_m) / args.default_slope
    df["dist_corr_m"] = df[default_col]

    kept_df = df[df["qc_keep"]].drop(columns=["date_dt"])
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    kept_df.to_csv(args.output_csv, index=False)

    # Slope-sensitivity spread (max minus min corrected position per observation)
    corr_matrix = kept_df[[c for _, c in slope_cols]]
    spread = corr_matrix.max(axis=1) - corr_matrix.min(axis=1) if not kept_df.empty else pd.Series(dtype=float)

    summary = {
        "input_csv": str(args.input_csv),
        "output_csv": str(args.output_csv),
        "rows_raw": int(n_raw),
        "rows_dropped_meta_env": int((~df["qc_pass_meta_env"]).sum()),
        "rows_dropped_spike": int(df["qc_spike"].sum()),
        "rows_kept": int(len(kept_df)),
        "unique_dates_kept": int(kept_df["date"].nunique()) if not kept_df.empty else 0,
        "transects_kept": int(kept_df["transect_id"].nunique()) if not kept_df.empty else 0,
        "tide_mode": tide_mode,
        "ref_tide_m": args.ref_tide_m,
        "sat_offsets_m": sat_offsets,
        "slopes_tested": args.slopes,
        "slope_sensitivity_median_spread_m": round(float(spread.median()), 2) if len(spread) else None,
        "slope_sensitivity_p95_spread_m": round(float(spread.quantile(0.95)), 2) if len(spread) else None,
        "disclaimer": "Screening-level shoreline analysis; not a coastal engineering or design assessment.",
    }
    args.summary_json.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
