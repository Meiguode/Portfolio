import argparse
from pathlib import Path
import numpy as np
import pandas as pd

G = 9.81
GAMMA_B = 0.78


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--in-hourly-csv",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/era5_breaking_hourly.csv"),
    )
    ap.add_argument(
        "--in-csv",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/era5_breaking_annual.csv"),
    )
    ap.add_argument(
        "--out-csv",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/cerc_transport_annual.csv"),
    )
    ap.add_argument("--dt-hours", type=float, default=1.0)
    ap.add_argument("--K", type=float, default=0.39)
    ap.add_argument("--s", type=float, default=2.65)
    ap.add_argument("--p", type=float, default=0.40)
    args = ap.parse_args()

    denom = 16.0 * (args.s - 1.0) * (1.0 - args.p)
    coeff = args.K * np.sqrt(G / GAMMA_B) / denom

    if args.in_hourly_csv.exists():
        df = pd.read_csv(args.in_hourly_csv)
        hb_rms = df["hb_m"].to_numpy(dtype=float) / 1.416
        theta_rad = np.deg2rad(df["theta_b_deg"].to_numpy(dtype=float))
        offshore = (
            df["is_offshore_landward"].to_numpy(dtype=bool)
            if "is_offshore_landward" in df.columns
            else (np.abs(theta_rad) >= 0.5 * np.pi)
        )

        q_m3_s = np.where(offshore | (hb_rms <= 0.0), 0.0, coeff * (hb_rms**2.5) * np.sin(2.0 * theta_rad))
        df["q_m3_step"] = q_m3_s * (args.dt_hours * 3600.0)
        out = df.groupby("year", as_index=False).agg(
            n_obs=("q_m3_step", "count"),
            n_offshore_zeroed=("is_offshore_landward", "sum") if "is_offshore_landward" in df.columns else ("q_m3_step", "count"),
            hb_rms_m=("hb_rms_m" if "hb_rms_m" in df.columns else "hb_m", lambda s: float(np.sqrt(np.mean(np.square(s))))),
            theta_b_deg=("theta_b_deg", "mean"),
            q_m3_yr=("q_m3_step", "sum"),
        )
        out["q_m3_s"] = out["q_m3_yr"] / (365.25 * 86400.0)
    else:
        out = pd.read_csv(args.in_csv)
        hb_rms = out["hb_rms_m"].to_numpy(dtype=float)
        theta_rad = np.deg2rad(out["theta_b_deg"].to_numpy(dtype=float))
        q_m3_s = np.where(np.abs(theta_rad) >= 0.5 * np.pi, 0.0, coeff * (hb_rms**2.5) * np.sin(2.0 * theta_rad))
        out["q_m3_s"] = q_m3_s
        out["q_m3_yr"] = q_m3_s * 365.25 * 86400.0

    for mult in (3, 4):
        out[f"q_m3_yr_lo_{mult}x"] = out["q_m3_yr"] / mult
        out[f"q_m3_yr_hi_{mult}x"] = out["q_m3_yr"] * mult

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out_csv, index=False)
    print("Wrote:", args.out_csv, "| median Q (m3/yr):", f"{out['q_m3_yr'].median():.2e}")


if __name__ == "__main__":
    main()
