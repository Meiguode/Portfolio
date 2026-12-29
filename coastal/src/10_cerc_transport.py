import argparse
from pathlib import Path
import numpy as np
import pandas as pd

G = 9.80665
GAMMA_B = 0.78


def main():
    ap = argparse.ArgumentParser()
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
    ap.add_argument("--K", type=float, default=0.39)
    ap.add_argument("--s", type=float, default=2.65)
    ap.add_argument("--p", type=float, default=0.40)
    args = ap.parse_args()

    df = pd.read_csv(args.in_csv)
    hb_rms = df["hb_rms_m"].to_numpy(dtype=float)
    theta_rad = np.deg2rad(df["theta_b_deg"].to_numpy(dtype=float))

    denom = 16.0 * (args.s - 1.0) * (1.0 - args.p)
    q_m3_s = (
        args.K
        * (hb_rms ** 2.5)
        * np.sin(2.0 * theta_rad)
        * np.sqrt(G / GAMMA_B)
        / denom
    )

    df["q_m3_s"] = q_m3_s
    df["q_m3_yr"] = q_m3_s * 365.25 * 86400.0
    # Treat CERC transport as uncertain by a factor of several
    df["q_m3_yr_lo_3x"] = df["q_m3_yr"] / 3.0
    df["q_m3_yr_hi_3x"] = df["q_m3_yr"] * 3.0
    df["q_m3_yr_lo_4x"] = df["q_m3_yr"] / 4.0
    df["q_m3_yr_hi_4x"] = df["q_m3_yr"] * 4.0

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_csv, index=False)
    print("Wrote:", args.out_csv, "| median Q (m3/yr):", f"{df['q_m3_yr'].median():.2e}")


if __name__ == "__main__":
    main()
