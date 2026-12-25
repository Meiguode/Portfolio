from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import gumbel_r
from pyextremes import EVA


def main() -> None:
    repo = Path.home() / "portfolio"
    in_path = repo / "data" / "processed" / "offshore" / "era5_1990_2025.parquet"
    out_dir = repo / "offshore" / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(in_path).sort_index()
    swh = df["swh"].astype(float)
    swh.index = pd.to_datetime(swh.index, utc=True).tz_localize(None)

    return_periods = [1, 10, 50, 100]

    # 1. Annual maxima -> Gumbel (MLE)
    annual_max = swh.resample("YE").max().dropna()
    loc, scale = gumbel_r.fit(annual_max.to_numpy())
    gumbel_rows = []
    for rp in [10, 50, 100]:
        val = float(gumbel_r.ppf(1.0 - 1.0 / rp, loc=loc, scale=scale))
        gumbel_rows.append({
            "model": "gumbel_annual_max",
            "n_years": len(annual_max),
            "loc": float(loc),
            "scale": float(scale),
            "return_period_yr": rp,
            "swh_m": val,
        })
    gumbel_rows.append({
        "model": "gumbel_annual_max_mean",
        "n_years": len(annual_max),
        "loc": float(loc),
        "scale": float(scale),
        "return_period_yr": 1,
        "swh_m": float(gumbel_r.mean(loc=loc, scale=scale)),
    })

    pd.DataFrame(gumbel_rows).to_csv(out_dir / "extremes_gumbel.csv", index=False)

    # 2. POT with pyextremes across 3 thresholds (P97, P98, P99)
    pot_rows = []
    for pct in [97, 98, 99]:
        thresh = float(np.percentile(swh.to_numpy(), pct))
        model = EVA(swh)
        model.get_extremes(method="POT", threshold=thresh, r="48h")
        model.fit_model()

        summary = model.get_summary(
            return_period=return_periods,
            alpha=0.95,
            n_samples=500,
        )
        for rp in return_periods:
            row = summary.loc[rp] if rp in summary.index else summary.loc[float(rp)]
            lower_col = next((c for c in summary.columns if "lower" in str(c).lower()), None)
            upper_col = next((c for c in summary.columns if "upper" in str(c).lower()), None)
            est_col = "univariate" if "univariate" in summary.columns else summary.columns[0]
            pot_rows.append({
                "threshold_pct": pct,
                "threshold_m": thresh,
                "n_peaks": len(model.extremes),
                "return_period_yr": rp,
                "swh_m": float(row[est_col]),
                "ci_lower": float(row[lower_col]) if lower_col else np.nan,
                "ci_upper": float(row[upper_col]) if upper_col else np.nan,
            })

    pd.DataFrame(pot_rows).to_csv(out_dir / "extremes_pot_pyextremes.csv", index=False)
    print(f"Saved extremes tables to {out_dir}")


if __name__ == "__main__":
    main()
