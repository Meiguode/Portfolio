import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--deliverable-dir",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/deliverable_untided"),
    )
    ap.add_argument(
        "--out-png",
        type=Path,
        default=Path("/home/dollars/portfolio/data/processed/coastal/ibeno_25km_qc/deliverable_untided/ibeno_2050_screening.png"),
    )
    args = ap.parse_args()

    d = args.deliverable_dir
    rates = pd.read_csv(d / "ibeno_transect_rates.csv")
    hc = pd.read_csv(d / "ibeno_hindcast_skill.csv")
    cerc = pd.read_csv(d / "cerc_transport_annual.csv")
    bruun = pd.read_csv(d / "bruun_slr_2050_screen.csv")
    oneline = json.loads((d / "oneline_hindcast_summary.json").read_text())
    proj = json.loads((d / "projection_2050_summary.json").read_text())
    val = json.loads((d / "external_validation_metrics.json").read_text())

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), dpi=200)
    fig.patch.set_facecolor("white")

    # (a) Alongshore Theil-Sen rates + uncertainty callouts
    ax = axes[0, 0]
    x = np.arange(len(rates))
    y = rates["theil_sen_slope_m_yr"].to_numpy(dtype=float)
    ax.axhline(0, color="#666666", lw=0.8, ls="--")
    ax.plot(x, y, color="#1f5a7a", lw=1.2, label="Theil-Sen rate")
    med_rate = float(np.median(y))
    ax.axhline(med_rate, color="#c05621", lw=1.0, ls=":", label=f"Median ({med_rate:.2f} m/yr)")
    for tid, lbl in [(49, "T049–T052"), (168, "T168")]:
        if tid < len(y):
            ax.scatter([tid], [y[tid]], color="#b83227", zorder=5, s=24)
            ax.annotate(lbl, (tid, y[tid]), xytext=(0, 10), textcoords="offset points",
                        ha="center", fontsize=8, color="#b83227")
    ax.set_title("(a) Alongshore Trend Rates (262 transects)")
    ax.set_xlabel("Transect index (EPSG:32632)")
    ax.set_ylabel("Rate (m/yr)")
    ax.legend(loc="lower left", frameon=False, fontsize=8)

    # (b) Hindcast skill (<=2012 -> 2013-2025)
    ax = axes[0, 1]
    models = ["Theil-Sen\n(kept)", "1-line CERC\n(stretch)", "OLS", "GBM\n(dropped)"]
    rmses = [
        float(hc["rmse_theil_sen_m"].median()),
        float(oneline["corridor_mean_hindcast_rmse_m"]),
        float(hc["rmse_ols_m"].median()),
        float(hc["rmse_gbm_m"].median()),
    ]
    colors = ["#1f5a7a", "#4a7c59", "#8c96a5", "#c28b86"]
    bars = ax.bar(models, rmses, color=colors, width=0.58)
    for b, v in zip(bars, rmses):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.2f} m", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, max(rmses) * 1.18)
    ax.set_title("(b) Hindcast RMSE (≤2012 → 2013–2025)")
    ax.set_ylabel("RMSE (m)")

    # (c) ERA5 CERC longshore transport (1990-2025)
    ax = axes[1, 0]
    yr = cerc["year"].to_numpy()
    q_m = cerc["q_m3_yr"].to_numpy() / 1e5
    ax.fill_between(yr, q_m / 3.0, q_m * 3.0, color="#90cdf4", alpha=0.35, label="Factor-of-3x screen")
    ax.plot(yr, q_m, color="#1f5a7a", lw=1.4, label="CERC Q (K=0.39)")
    ax.set_title("(c) CERC Transport (median 3.41×10⁵ m³/yr)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Q (×10⁵ m³/yr)")
    ax.legend(loc="upper left", frameon=False, fontsize=8)

    # (d) 2050 screening widths: Theil-Sen band vs Bruun SLR crude screen
    ax = axes[1, 1]
    labels = ["Theil-Sen band\n(median)"] + [
        s.replace("_2050_m", "").replace("_", " ") for s in bruun["scenario"]
    ]
    vals = [float(proj["median_2050_band_width_m"])] + bruun["bruun_retreat_m"].astype(float).tolist()
    b_colors = ["#1f5a7a", "#d69e2e", "#dd6b20", "#c53030"]
    bars = ax.bar(labels, vals, color=b_colors, width=0.58)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.1f} m", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, max(vals) * 1.2)
    ax.set_title("(d) 2050 Widths (OSM road clearance: 813.4 m)")
    ax.set_ylabel("Meters")
    ax.tick_params(axis="x", labelsize=7.5)

    fig.suptitle(
        f"Ibeno Screening v1.0 (Untided Baseline) — GEE S2 CV: r={val['pearson_r']}, RMSE={val['rmse_m']} m | Not for engineering design",
        fontsize=11,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    args.out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_png)
    print("Wrote:", args.out_png)


if __name__ == "__main__":
    main()
