import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

G = 9.81
GAMMA_B = 0.78
RMS_FACTOR = 1.416


def wavenumber(T: float, h: float, g: float = G) -> float:
    T = max(float(T), 1e-3)
    h = max(float(h), 1e-3)
    w = 2.0 * np.pi / T
    k = w / np.sqrt(g * h)
    for _ in range(50):
        th = np.tanh(k * h)
        denom = g * (th + k * h * (1.0 - th**2))
        if denom == 0.0:
            break
        k -= (g * k * th - w**2) / denom
    return float(k)


def group_speed(T: float, h: float, g: float = G) -> tuple[float, float]:
    k = wavenumber(T, h, g=g)
    c = (2.0 * np.pi / T) / k
    sh = np.sinh(2.0 * k * h)
    cg = 0.5 * c * (1.0 + (2.0 * k * h / sh)) if np.isfinite(sh) and sh > 1e-12 else 0.5 * c
    return float(c), float(cg)


def breaking(H: float, T: float, th0: float, d: float = 50.0) -> tuple[float, float]:
    # th0: radians from the seaward normal, use only if abs(th0) < pi/2
    if not (np.isfinite(H) and np.isfinite(T) and np.isfinite(th0)) or H <= 0.0 or T <= 0.0:
        return 0.0, float(th0)
    if abs(th0) >= 0.5 * np.pi:
        return 0.0, float(th0)

    c0, cg0 = group_speed(T, d)
    Hb, thb = float(H), float(th0)
    for _ in range(50):
        h_b = max(Hb / GAMMA_B, 0.05)
        c, cg = group_speed(T, h_b)
        thb = float(np.arcsin(np.clip(np.sin(th0) * c / c0, -1.0, 1.0)))
        cos_thb = max(float(np.cos(thb)), 1e-3)
        ratio = max((cg0 / max(cg, 1e-6)) * (np.cos(th0) / cos_thb), 0.0)
        new = float(H) * np.sqrt(ratio)
        Hb = 0.5 * (Hb + new)
    return float(Hb), float(thb)


def relative_angle_rad(wave_dir_deg: np.ndarray, shoreline_az_deg: float) -> np.ndarray:
    rel_deg = (wave_dir_deg - shoreline_az_deg + 180.0) % 360.0 - 180.0
    return np.deg2rad(rel_deg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--era5-csv", type=Path, required=True)
    ap.add_argument("--period-col", type=str, default="tp_s")
    ap.add_argument(
        "--period-type",
        type=str,
        default="mean_period_fallback",
        choices=["mean_period_fallback", "peak_period_tp"],
    )
    ap.add_argument("--depth-m", type=float, default=50.0)
    ap.add_argument("--shoreline-az-deg", type=float, default=180.0)
    ap.add_argument(
        "--out-hourly-csv",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/era5_breaking_hourly.csv"),
    )
    ap.add_argument(
        "--out-csv",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/stretch/era5_breaking_annual.csv"),
    )
    args = ap.parse_args()

    df = pd.read_csv(args.era5_csv)
    hs = df["hs_m"].to_numpy(dtype=float)
    per = df[args.period_col].to_numpy(dtype=float)
    th0 = relative_angle_rad(df["wave_dir_deg"].to_numpy(dtype=float), args.shoreline_az_deg)
    offshore = np.abs(th0) >= 0.5 * np.pi

    hb = np.zeros(len(df), dtype=float)
    thb = np.zeros(len(df), dtype=float)
    for i in range(len(df)):
        if offshore[i]:
            hb[i], thb[i] = 0.0, th0[i]
        else:
            hb[i], thb[i] = breaking(hs[i], per[i], th0[i], d=args.depth_m)

    df["period_used_s"] = per
    df["theta0_rad"] = th0
    df["is_offshore_landward"] = offshore
    df["hb_m"] = hb
    df["hb_rms_m"] = hb / RMS_FACTOR
    df["theta_b_rad"] = thb
    df["theta_b_deg"] = np.rad2deg(thb)

    args.out_hourly_csv.parent.mkdir(parents=True, exist_ok=True)
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_hourly_csv, index=False)

    annual = df.groupby("year", as_index=False).agg(
        n_obs=("hb_m", "count"),
        n_offshore_zeroed=("is_offshore_landward", "sum"),
        hb_rms_m=("hb_rms_m", lambda s: float(np.sqrt(np.mean(np.square(s))))),
        theta_b_deg=("theta_b_deg", "mean"),
    )
    annual.to_csv(args.out_csv, index=False)

    meta = {
        "input_csv": str(args.era5_csv),
        "period_column": args.period_col,
        "period_type": args.period_type,
        "rms_divisor": RMS_FACTOR,
        "offshore_rule": "abs(theta0) >= pi/2 -> Hb=0",
        "hourly_csv": str(args.out_hourly_csv),
        "annual_csv": str(args.out_csv),
    }
    (args.out_csv.parent / "era5_wave_transform_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
