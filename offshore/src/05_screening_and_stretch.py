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

    print("Saved screening scorecard and coverage heatmap.")


if __name__ == "__main__":
    main()
