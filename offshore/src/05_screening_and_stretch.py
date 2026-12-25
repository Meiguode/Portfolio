from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def main() -> None:
    repo = Path.home() / "portfolio"
    out = repo / "offshore" / "outputs"
    out.mkdir(parents=True, exist_ok=True)

    win = pd.read_csv(out / "windows_72h_year_month.csv")
    wait = pd.read_csv(out / "wait_times_72h_monthly.csv")
    cov = pd.read_csv(out / "conformal_coverage_monthly.csv")
    metrics = pd.read_csv(out / "forecast_metrics_test.csv")
    pot = pd.read_csv(out / "extremes_pot_pyextremes.csv")

    # 1. Monthly screening scorecard
    win_m = win.groupby(["wave_limit_m", "month"], as_index=False)["share_valid_starts"].mean()
    scorecard = win_m.merge(wait, on=["wave_limit_m", "month"], how="left")
    cov48 = cov[cov["horizon_h"] == 48][["month", "coverage_90"]].rename(
        columns={"coverage_90": "cov90_h48"}
    )
    scorecard = scorecard.merge(cov48, on="month", how="left")
    scorecard.to_csv(out / "screening_scorecard_monthly.csv", index=False)

    # 2. Conformal coverage heatmap (horizon x month)
    piv = cov.pivot(index="horizon_h", columns="month", values="coverage_90")
    fig, ax = plt.subplots(figsize=(10, 3.6))
    im = ax.imshow(piv.to_numpy(), aspect="auto", vmin=0.65, vmax=1.0, cmap="RdYlGn")
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels([f"{h}h" for h in piv.index])
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels([str(m) for m in piv.columns])
    ax.set_xlabel("Month")
    ax.set_title("Test Split-Conformal Coverage (Target = 0.90)")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            val = piv.to_numpy()[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8, color="black")
    fig.colorbar(im, ax=ax, label="Empirical Coverage")
    fig.tight_layout()
    fig.savefig(out / "conformal_coverage_heatmap.png", dpi=200)
    plt.close(fig)

    # 3. Stretch Morison drag + spudcan bearing proxy (illustrative screening)
    pot98_100 = pot[(pot["threshold_pct"] == 98) & (pot["return_period_yr"] == 100)]["swh_m"].iloc[0]
    rho = 1025.0
    g = 9.81
    cd = 1.0
    d_leg = 1.2
    depth = 60.0
    k = (2 * np.pi / 12.0) ** 2 / g
    u_max = np.pi * pot98_100 / 12.0 * np.cosh(k * depth) / np.sinh(k * depth)
    f_drag_per_m = 0.5 * rho * cd * d_leg * u_max * abs(u_max)
    base_shear_mn = (f_drag_per_m * depth) / 1e6

    spud_area_m2 = np.pi * (9.0 ** 2)
    v_leg_mn = 45.0
    bearing_kpa = (v_leg_mn * 1e3) / spud_area_m2

    stretch = pd.DataFrame([{
        "site": "4.0N_7.5E",
        "hs_100yr_pot98_m": float(pot98_100),
        "approx_u_max_ms": float(u_max),
        "proxy_drag_shear_MN": float(base_shear_mn),
        "spudcan_diameter_m": 18.0,
        "proxy_bearing_kPa": float(bearing_kpa),
        "h48_qhat90_m": float(metrics.loc[metrics["horizon_h"] == 48, "q_hat_90_m"].iloc[0]),
    }])
    stretch.to_csv(out / "stretch_morison_spudcan_proxy.csv", index=False)
    print("Saved screening scorecard, coverage heatmap, and stretch proxy CSV.")


if __name__ == "__main__":
    main()
