from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def compute_wait_times(valid_start: np.ndarray) -> np.ndarray:
    """Hours from each index t until the next True in valid_start (NaN if none ahead)."""
    n = len(valid_start)
    wait = np.full(n, np.nan, dtype=np.float64)
    next_idx = np.full(n, -1, dtype=np.int64)
    last = -1
    for i in range(n - 1, -1, -1):
        if valid_start[i]:
            last = i
        next_idx[i] = last
    mask = next_idx >= 0
    wait[mask] = (next_idx[mask] - np.arange(n)[mask]).astype(np.float64)
    return wait


def plot_wave_rose(df: pd.DataFrame, out_png: Path) -> None:
    sectors = np.arange(0, 360, 30)
    sector_labels = [f"{s}°" for s in sectors]
    dirs = np.mod(df["mwd"].to_numpy() + 15.0, 360.0)
    sector_idx = (dirs // 30).astype(int) % 12

    bins = [0.0, 1.0, 1.5, 2.0, 2.5, np.inf]
    labels = ["<1.0 m", "1.0–1.5 m", "1.5–2.0 m", "2.0–2.5 m", ">2.5 m"]
    swh_bin = pd.cut(df["swh"], bins=bins, labels=labels, right=False)

    ct = pd.crosstab(pd.Series(sector_idx, index=df.index), swh_bin)
    ct = ct.reindex(index=range(12), columns=labels, fill_value=0)
    pct = ct / len(df) * 100.0

    angles = np.deg2rad(sectors)
    width = np.deg2rad(26)

    fig = plt.figure(figsize=(8, 8))
    ax = fig.add_subplot(111, polar=True)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)

    bottom = np.zeros(12)
    for col in labels:
        vals = pct[col].to_numpy()
        ax.bar(angles, vals, width=width, bottom=bottom, label=col, edgecolor="none")
        bottom += vals

    ax.set_xticks(angles)
    ax.set_xticklabels(sector_labels)
    ax.set_ylabel("Share of hours (%)", labelpad=28)
    ax.set_title("ERA5 Wave Rose (4.0°N, 7.5°E, 1990–2025)", pad=20)
    ax.legend(title="Hs bins", loc="upper right", bbox_to_anchor=(1.28, 1.12))
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def main() -> None:
    repo = Path.home() / "portfolio"
    in_path = repo / "data" / "processed" / "offshore" / "era5_1990_2025.parquet"
    out_dir = repo / "offshore" / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(in_path).sort_index()
    df["year"] = df.index.year
    df["month"] = df.index.month

    # 1. Monthly percentiles
    metrics = ["swh", "mwp", "wind_speed_10m"]
    pct_rows = []
    for m, g in df.groupby("month"):
        row = {"month": m}
        for col in metrics:
            row[f"{col}_p50"] = np.percentile(g[col], 50)
            row[f"{col}_p90"] = np.percentile(g[col], 90)
            row[f"{col}_p99"] = np.percentile(g[col], 99)
        pct_rows.append(row)
    pd.DataFrame(pct_rows).to_csv(out_dir / "monthly_percentiles.csv", index=False)

    # 2. Annual trends (mean and P99)
    trend_rows = []
    years = np.sort(df["year"].unique())
    for col in metrics:
        ann_mean = df.groupby("year")[col].mean().reindex(years).to_numpy()
        ann_p99 = df.groupby("year")[col].quantile(0.99).reindex(years).to_numpy()
        slope_mean, int_mean = np.polyfit(years, ann_mean, 1)
        slope_p99, int_p99 = np.polyfit(years, ann_p99, 1)
        trend_rows.append({
            "variable": col,
            "mean_slope_per_yr": slope_mean,
            "mean_slope_per_decade": slope_mean * 10.0,
            "p99_slope_per_yr": slope_p99,
            "p99_slope_per_decade": slope_p99 * 10.0,
        })
    pd.DataFrame(trend_rows).to_csv(out_dir / "annual_trends.csv", index=False)

    # 3. Wave rose
    plot_wave_rose(df, out_dir / "wave_rose_1990_2025.png")

    # 4. 72-hour weather windows & wait times
    wind_ok = (df["wind_speed_10m"] <= 12.9).to_numpy()
    no_gap = df[["swh", "mwp", "mwd", "wind_speed_10m"]].notna().all(axis=1).to_numpy()

    win_len = 72
    n = len(df)
    window_records = []
    wait_summary_records = []

    for h_lim in [1.0, 1.5, 2.0]:
        wave_ok = (df["swh"] <= h_lim).to_numpy() & wind_ok & no_gap
        # Rolling sum over [t, t+71] placed at start index t
        rolling_ok = pd.Series(wave_ok.astype(int)).rolling(win_len).sum().shift(-(win_len - 1))
        valid_start = (rolling_ok == win_len).to_numpy(dtype=bool, copy=True)
        valid_start[n - win_len + 1 :] = False  # incomplete tail window


        wait_h = compute_wait_times(valid_start)

        tmp = pd.DataFrame({
            "year": df["year"].to_numpy(),
            "month": df["month"].to_numpy(),
            "valid_start_72h": valid_start,
            "wait_hours": wait_h,
            "wave_limit_m": h_lim,
        })

        ym = (
            tmp.groupby(["wave_limit_m", "year", "month"], as_index=False)["valid_start_72h"]
            .mean()
            .rename(columns={"valid_start_72h": "share_valid_starts"})
        )
        window_records.append(ym)

        wm = (
            tmp.groupby(["wave_limit_m", "month"], as_index=False)["wait_hours"]
            .agg(
                wait_p50_h=lambda s: np.nanpercentile(s, 50),
                wait_p90_h=lambda s: np.nanpercentile(s, 90),
                wait_mean_h="mean",
            )
        )
        wait_summary_records.append(wm)

    pd.concat(window_records, ignore_index=True).to_csv(
        out_dir / "windows_72h_year_month.csv", index=False
    )
    pd.concat(wait_summary_records, ignore_index=True).to_csv(
        out_dir / "wait_times_72h_monthly.csv", index=False
    )
    print(f"Wrote climate & 72h window outputs to {out_dir}")


if __name__ == "__main__":
    main()
