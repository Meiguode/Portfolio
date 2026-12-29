import argparse
from pathlib import Path
import numpy as np
import pandas as pd

G = 9.80665
GAMMA_B = 0.78


def shoal_snell_breaking(hs_m: np.ndarray, period_s: np.ndarray, dir_deg: np.ndarray,
                       depth_m: float = 50.0, shoreline_az_deg: float = 180.0):
    """Linear shoaling + Snell's law to breaking (gamma_b = 0.78)."""
    omega = 2.0 * np.pi / np.maximum(period_s, 1.0)
    c0 = G / omega
    # Deep-to-offshore approximation; replace with dispersion solver if depth_m is shallow
    k = (omega ** 2) / G
    cg0 = 0.5 * c0
    kh = k * depth_m
    cg = cg0 * np.tanh(np.clip(kh, 1e-3, 50.0))
    ks = np.sqrt(np.clip(cg0 / np.maximum(cg, 1e-6), 0.1, 10.0))

    rel_angle_rad = np.deg2rad((dir_deg - shoreline_az_deg + 180.0) % 360.0 - 180.0)
    sin_theta0 = np.clip(np.sin(rel_angle_rad), -0.95, 0.95)
    # Approximate breaking wave height & angle
    h_深_eq = hs_m * ks
    hb = np.maximum(h_深_eq, 0.05)
    cb = np.sqrt(G * hb / GAMMA_B)
    sin_thetab = np.clip(sin_theta0 * (cb / np.maximum(c0, 1e-6)), -0.95, 0.95)
    thetab_deg = np.rad2deg(np.arcsin(sin_thetab))
    return hb, thetab_deg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--era5-csv", type=Path, required=True,
                    help="CSV with columns: year, hs_m, tp_s, wave_dir_deg")
    ap.add_argument("--shoreline-az-deg", type=float, default=180.0,
                    help="Seaward normal azimuth in degrees")
    ap.add_argument("--out-csv", type=Path,
                    default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/era5_breaking_annual.csv"))
    args = ap.parse_args()

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.era5_csv)
    hb, thetab = shoal_snell_breaking(
        df["hs_m"].to_numpy(dtype=float),
        df["tp_s"].to_numpy(dtype=float),
        df["wave_dir_deg"].to_numpy(dtype=float),
        shoreline_az_deg=args.shoreline_az_deg,
    )
    df["hb_m"] = hb
    df["theta_b_deg"] = thetab
    # RMS breaker height proxy from significant breaking height
    df["hb_rms_sq"] = (df["hb_m"] / np.sqrt(2.0)) ** 2

    annual = df.groupby("year", as_index=False).agg(
        n_obs=("hb_m", "count"),
        hb_rms_m=("hb_rms_sq", lambda s: float(np.sqrt(np.mean(s)))),
        theta_b_deg=("theta_b_deg", "mean"),
    )
    annual.to_csv(args.out_csv, index=False)
    print("Wrote:", args.out_csv, "| rows:", len(annual))


if __name__ == "__main__":
    main()
