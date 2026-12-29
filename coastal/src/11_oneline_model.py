import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_QC = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cerc-csv", type=Path, default=BASE_QC / "stretch/cerc_transport_annual.csv")
    ap.add_argument("--annual-csv", type=Path, default=BASE_QC / "trends_hindcast/ibeno_annual_medians.csv")
    ap.add_argument("--cutoff-year", type=int, default=2012)
    ap.add_argument("--dx-m", type=float, default=100.0)
    ap.add_argument("--hc-m", type=float, default=10.0, help="Active profile height (closure depth + berm)")
    ap.add_argument("--out-json", type=Path, default=BASE_QC / "stretch/oneline_hindcast_summary.json")
    args = ap.parse_args()

    cerc = pd.read_csv(args.cerc_csv).sort_values("year")
    ann = pd.read_csv(args.annual_csv)

    # Corridor-mean observed shoreline change per year (m/yr)
    obs_yr = ann.groupby("year", as_index=False)["median_m"].median().sort_values("year")
    obs_yr["dy_dt_obs"] = obs_yr["median_m"].diff() / obs_yr["year"].diff()

    # Alongshore transport gradient proxy (dQ/dx) from interannual Q swings
    cerc["dq_dx_proxy"] = cerc["q_m3_yr"].diff() / (args.dx_m * 262.0)
    m = obs_yr.merge(cerc[["year", "q_m3_yr", "dq_dx_proxy"]], on="year", how="inner").dropna()

    train = m[m["year"] <= args.cutoff_year]
    test = m[m["year"] > args.cutoff_year]

    # Fit linear scale alpha on -dQ/dx / hc -> dy/dt (absorbs effective K/geometry calibration)
    x_tr = (-train["dq_dx_proxy"] / args.hc_m).to_numpy(dtype=float)
    y_tr = train["dy_dt_obs"].to_numpy(dtype=float)
    denom = float(np.dot(x_tr, x_tr))
    alpha = float(np.dot(x_tr, y_tr) / denom) if denom > 0 else 0.0

    # Reconstruct test shoreline positions from last training observation
    anchor_row = m[m["year"] == args.cutoff_year]
    y_curr = float(anchor_row["median_m"].iloc[0]) if len(anchor_row) else float(train["median_m"].iloc[-1])

    preds, obs_vals = [], []
    for r in test.itertuples():
        dy_pred = alpha * (-r.dq_dx_proxy / args.hc_m)
        y_curr = y_curr + dy_pred
        preds.append(y_curr)
        obs_vals.append(r.median_m)

    preds = np.asarray(preds, dtype=float)
    obs_vals = np.asarray(obs_vals, dtype=float)
    rmse_m = float(np.sqrt(np.mean((preds - obs_vals) ** 2))) if len(preds) else None

    summary = {
        "cutoff_year": args.cutoff_year,
        "dx_m": args.dx_m,
        "hc_m": args.hc_m,
        "calibrated_alpha": round(alpha, 6),
        "n_test_years": int(len(test)),
        "corridor_mean_hindcast_rmse_m": round(rmse_m, 2) if rmse_m is not None else None,
        "theilsen_median_rmse_ref_m": 21.91,
        "note": "Crude 1-line screen using interannual Q proxy; keep Theil-Sen as primary forecast unless calibrated skill beats 21.91 m.",
    }
    args.out_json.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
