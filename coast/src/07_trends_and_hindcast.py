import argparse
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

import numpy as np
import pandas as pd
from scipy.stats import linregress, siegelslopes, norm
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_squared_error

QC_DIR = ROOT / "data/processed/coastal/ibeno_25km_qc"
DEFAULT_IN = QC_DIR / "ibeno_tidally_corrected_intersects.csv"


def theil_sen_with_ci(years: np.ndarray, vals: np.ndarray, alpha: float = 0.05) -> tuple[float, float, float, float]:
    """Compute Theil-Sen slope (m/yr), intercept, and approximate 95% CI using Sen's pairwise method."""
    n = len(years)
    if n < 3 or np.ptp(years) == 0:
        return np.nan, np.nan, np.nan, np.nan

    slopes = []
    for i in range(n - 1):
        for j in range(i + 1, n):
            dy = years[j] - years[i]
            if dy != 0:
                slopes.append((vals[j] - vals[i]) / dy)
    if not slopes:
        return np.nan, np.nan, np.nan, np.nan

    s_arr = np.sort(np.asarray(slopes, dtype=float))
    slope = float(np.median(s_arr))
    intercept = float(np.median(vals - slope * years))

    # Approximate nonparametric CI (Sen 1968 / Gilbert 1987)
    m = len(s_arr)
    var_s = n * (n - 1) * (2 * n + 5) / 18.0
    z = norm.ppf(1.0 - alpha / 2.0)
    c_alpha = z * np.sqrt(var_s)
    rank_lo = int(np.floor((m - c_alpha) / 2.0))
    rank_hi = int(np.ceil((m + c_alpha) / 2.0))
    lo = float(s_arr[max(0, min(m - 1, rank_lo))])
    hi = float(s_arr[max(0, min(m - 1, rank_hi))])
    return slope, intercept, lo, hi


def main() -> None:
    parser = argparse.ArgumentParser(description="Yearly medians, OLS/Theil-Sen rates, and 2013-2025 hindcast.")
    parser.add_argument("--input-csv", type=Path, default=DEFAULT_IN)
    parser.add_argument("--val-col", type=str, default="dist_corr_m")
    parser.add_argument("--min-obs-per-year", type=int, default=1)
    parser.add_argument("--min-years-for-rate", type=int, default=5)
    parser.add_argument("--hindcast-cutoff", type=int, default=2012)
    parser.add_argument("--out-dir", type=Path, default=QC_DIR / "trends_hindcast")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.input_csv)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["year", "transect_id", args.val_col]).copy()
    df["year"] = df["year"].astype(int)

    # Step 6: Yearly medians per transect
    annual = (
        df.groupby(["transect_id", "chainage_m", "year"], as_index=False)[args.val_col]
        .agg(median_m="median", n_obs="count")
    )
    annual["sparse_year_flag"] = annual["n_obs"] < max(3, args.min_obs_per_year)
    annual_path = args.out_dir / "ibeno_annual_medians.csv"
    annual.to_csv(annual_path, index=False)

    rate_rows = []
    hindcast_rows = []

    for (tid, chainage), grp in annual.groupby(["transect_id", "chainage_m"], sort=False):
        grp = grp.sort_values("year")
        yrs = grp["year"].to_numpy(dtype=float)
        meds = grp["median_m"].to_numpy(dtype=float)
        n_yrs = len(yrs)

        ols_slope = ols_ci_lo = ols_ci_hi = np.nan
        ts_slope = ts_int = ts_ci_lo = ts_ci_hi = np.nan

        if n_yrs >= args.min_years_for_rate and np.ptp(yrs) > 0:
            lr = linregress(yrs, meds)
            ols_slope = float(lr.slope)
            se = float(lr.stderr) if lr.stderr is not None else np.nan
            t_crit = 1.96 if n_yrs > 30 else 2.045
            if np.isfinite(se):
                ols_ci_lo = ols_slope - t_crit * se
                ols_ci_hi = ols_slope + t_crit * se
            ts_slope, ts_int, ts_ci_lo, ts_ci_hi = theil_sen_with_ci(yrs, meds)

        # Flag transects too uncertain/sparse for reliable screening forecasts
        ci_width = (ts_ci_hi - ts_ci_lo) if (np.isfinite(ts_ci_lo) and np.isfinite(ts_ci_hi)) else np.inf
        uncertain_flag = (n_yrs < args.min_years_for_rate) or (ci_width > 10.0)

        rate_rows.append(
            {
                "transect_id": tid,
                "chainage_m": chainage,
                "n_years": n_yrs,
                "year_min": int(yrs.min()) if n_yrs else None,
                "year_max": int(yrs.max()) if n_yrs else None,
                "ols_slope_m_yr": ols_slope,
                "ols_ci95_lo": ols_ci_lo,
                "ols_ci95_hi": ols_ci_hi,
                "theil_sen_slope_m_yr": ts_slope,
                "theil_sen_ci95_lo": ts_ci_lo,
                "theil_sen_ci95_hi": ts_ci_hi,
                "ts_ci95_width_m_yr": ci_width,
                "uncertain_forecast_flag": bool(uncertain_flag),
            }
        )

        # Step 8: Hindcast fit <= cutoff, predict > cutoff (if enough training years exist)
        train = grp[grp["year"] <= args.hindcast_cutoff]
        test = grp[grp["year"] > args.hindcast_cutoff]
        if len(train) >= 4 and len(test) >= 1:
            x_tr = train["year"].to_numpy(dtype=float)
            y_tr = train["median_m"].to_numpy(dtype=float)
            x_te = test["year"].to_numpy(dtype=float)
            y_te = test["median_m"].to_numpy(dtype=float)

            lr_tr = linregress(x_tr, y_tr)
            pred_ols = lr_tr.intercept + lr_tr.slope * x_te

            ts_s, ts_i, _, _ = theil_sen_with_ci(x_tr, y_tr)
            pred_ts = ts_i + ts_s * x_te if np.isfinite(ts_s) else np.full_like(y_te, np.nan)

            # Simple lag-position feature for GBDT (falls back to NaN if too few rows)
            pred_gbm = np.full_like(y_te, np.nan)
            if len(train) >= 6:
                lag_y = np.roll(y_tr, 1)
                lag_y[0] = y_tr[0]
                X_tr = np.column_stack([x_tr, lag_y])
                gbm = GradientBoostingRegressor(max_depth=2, n_estimators=50, random_state=42)
                gbm.fit(X_tr, y_tr)
                prev_val = y_tr[-1]
                gbm_preds = []
                for yr in x_te:
                    p = float(gbm.predict(np.array([[yr, prev_val]]))[0])
                    gbm_preds.append(p)
                    prev_val = p
                pred_gbm = np.asarray(gbm_preds, dtype=float)

            rmse_ols = float(np.sqrt(mean_squared_error(y_te, pred_ols)))
            rmse_ts = float(np.sqrt(mean_squared_error(y_te, pred_ts))) if np.all(np.isfinite(pred_ts)) else np.nan
            rmse_gbm = float(np.sqrt(mean_squared_error(y_te, pred_gbm))) if np.all(np.isfinite(pred_gbm)) else np.nan
            last_pos = float(y_tr[-1]) if len(y_tr) else np.nan
            rmse_persistence = float(np.sqrt(np.mean((y_te - last_pos) ** 2))) if np.isfinite(last_pos) and len(y_te) else np.nan

            baseline_best = np.nanmin([rmse_ols, rmse_ts])
            keep_gbm = bool(np.isfinite(rmse_gbm) and rmse_gbm < baseline_best)

            hindcast_rows.append(
                {
                    "transect_id": tid,
                    "chainage_m": chainage,
                    "n_train": len(train),
                    "n_test": len(test),
                    "rmse_ols_m": rmse_ols,
                    "rmse_theil_sen_m": rmse_ts,
                    "rmse_gbm_m": rmse_gbm,
                    "rmse_persistence_m": rmse_persistence,
                    "keep_gbm": keep_gbm,
                }
            )

    rates_df = pd.DataFrame(rate_rows)
    rates_path = args.out_dir / "ibeno_transect_rates.csv"
    rates_df.to_csv(rates_path, index=False)

    hc_df = pd.DataFrame(hindcast_rows)
    hc_path = args.out_dir / "ibeno_hindcast_skill.csv"
    hc_df.to_csv(hc_path, index=False)

    summary = {
        "annual_medians_csv": str(annual_path),
        "rates_csv": str(rates_path),
        "hindcast_csv": str(hc_path),
        "transects_total": int(len(rates_df)),
        "transects_rate_ready": int((rates_df["n_years"] >= args.min_years_for_rate).sum()),
        "transects_flagged_uncertain": int(rates_df["uncertain_forecast_flag"].sum()),
        "hindcast_evaluated_transects": int(len(hc_df)),
        "hindcast_median_rmse_ols_m": round(float(hc_df["rmse_ols_m"].median()), 2) if len(hc_df) else None,
        "hindcast_median_rmse_theil_sen_m": round(float(hc_df["rmse_theil_sen_m"].median()), 2) if len(hc_df) else None,
        "hindcast_median_rmse_gbm_m": round(float(hc_df["rmse_gbm_m"].dropna().median()), 2) if len(hc_df) and hc_df["rmse_gbm_m"].notna().any() else None,
        "hindcast_median_rmse_persistence_m": round(float(hc_df["rmse_persistence_m"].dropna().median()), 2) if len(hc_df) and "rmse_persistence_m" in hc_df and hc_df["rmse_persistence_m"].notna().any() else None,
        "gbm_wins_count": int(hc_df["keep_gbm"].sum()) if len(hc_df) else 0,
        "gbm_extrapolation_caveat": "Tree-based GBM with calendar year as a feature cannot extrapolate trends beyond the training range; predict yearly change (dy/dt) or keep Theil-Sen as primary.",
        "disclaimer": "Screening-level shoreline analysis; not a coastal engineering or design assessment.",
    }
    (args.out_dir / "trends_hindcast_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
