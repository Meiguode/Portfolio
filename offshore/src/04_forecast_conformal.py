from pathlib import Path
import numpy as np
import pandas as pd
import lightgbm as lgb


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    feats = {}
    for col in ["swh", "mwp", "wind_speed_10m"]:
        for lag in [0, 3, 6, 12, 24, 48]:
            feats[f"{col}_lag{lag}"] = df[col].shift(lag)

    doy = df.index.dayofyear.to_numpy()
    hod = df.index.hour.to_numpy()
    feats["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    feats["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    feats["hod_sin"] = np.sin(2 * np.pi * hod / 24.0)
    feats["hod_cos"] = np.cos(2 * np.pi * hod / 24.0)
    return pd.DataFrame(feats, index=df.index)


def split_mask(idx: pd.DatetimeIndex, start_yr: int, end_yr: int) -> np.ndarray:
    return (idx.year >= start_yr) & (idx.year <= end_yr)


def main() -> None:
    repo = Path.home() / "portfolio"
    in_path = repo / "data" / "processed" / "offshore" / "era5_1990_2025.parquet"
    out_dir = repo / "offshore" / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(in_path).sort_index()
    X_all = build_features(df)
    swh = df["swh"].astype(float)

    train_m = split_mask(df.index, 1990, 2018)
    cal_m = split_mask(df.index, 2019, 2021)
    test_m = split_mask(df.index, 2022, 2025)

    # Monthly climatology from training split only
    train_clim = swh[train_m].groupby(swh[train_m].index.month).mean()

    horizons = [6, 24, 48, 72]
    metrics_rows = []
    cov_rows = []

    for h in horizons:
        y_target = swh.shift(-h)
        target_year = pd.Series(df.index.year, index=df.index).shift(-h)

        valid_base = X_all.notna().all(axis=1) & y_target.notna()
        tr_idx = valid_base & train_m & (target_year <= 2018)
        ca_idx = valid_base & cal_m & (target_year >= 2019) & (target_year <= 2021)
        te_idx = valid_base & test_m & (target_year >= 2022) & (target_year <= 2025)

        model = lgb.LGBMRegressor(
            n_estimators=400,
            learning_rate=0.03,
            num_leaves=31,
            subsample_for_bin=50000,
            random_state=42,
            n_jobs=-1,
            verbose=-1,
        )
        model.fit(X_all.loc[tr_idx], y_target.loc[tr_idx])

        pred_cal = model.predict(X_all.loc[ca_idx])
        y_cal = y_target.loc[ca_idx].to_numpy()
        q_hat = float(np.quantile(np.abs(y_cal - pred_cal), 0.90))

        pred_test = model.predict(X_all.loc[te_idx])
        y_test = y_target.loc[te_idx].to_numpy()
        pers_test = swh.loc[te_idx].to_numpy()
        clim_test = pd.Series(df.index[te_idx].month).map(train_clim).to_numpy()

        mae_lgb = float(np.mean(np.abs(y_test - pred_test)))
        rmse_lgb = float(np.sqrt(np.mean((y_test - pred_test) ** 2)))
        mae_pers = float(np.mean(np.abs(y_test - pers_test)))
        rmse_pers = float(np.sqrt(np.mean((y_test - pers_test) ** 2)))
        mae_clim = float(np.mean(np.abs(y_test - clim_test)))
        rmse_clim = float(np.sqrt(np.mean((y_test - clim_test) ** 2)))

        covered = np.abs(y_test - pred_test) <= q_hat
        metrics_rows.append({
            "horizon_h": h,
            "q_hat_90_m": q_hat,
            "mae_lgb": mae_lgb,
            "rmse_lgb": rmse_lgb,
            "mae_persistence": mae_pers,
            "rmse_persistence": rmse_pers,
            "mae_clim": mae_clim,
            "rmse_clim": rmse_clim,
            "skill_mae_vs_pers": 1.0 - mae_lgb / mae_pers,
            "skill_mae_vs_clim": 1.0 - mae_lgb / mae_clim,
            "coverage_90_overall": float(np.mean(covered)),
        })

        te_months = df.index[te_idx].month
        cov_df = pd.DataFrame({"month": te_months, "covered": covered})
        for m, g in cov_df.groupby("month"):
            cov_rows.append({
                "horizon_h": h,
                "month": int(m),
                "coverage_90": float(g["covered"].mean()),
                "n": int(len(g)),
            })

    pd.DataFrame(metrics_rows).to_csv(out_dir / "forecast_metrics_test.csv", index=False)
    pd.DataFrame(cov_rows).to_csv(out_dir / "conformal_coverage_monthly.csv", index=False)
    print(f"Saved forecast & conformal outputs to {out_dir}")


if __name__ == "__main__":
    main()
