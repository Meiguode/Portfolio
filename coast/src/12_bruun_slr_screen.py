import argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import pandas as pd

BASE_QC = ROOT / "data/processed/coastal/ibeno_25km_qc"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--active-width-m", type=float, default=500.0, help="Active profile width W (m)")
    ap.add_argument("--hc-m", type=float, default=10.0, help="Active profile height h_c (m)")
    ap.add_argument("--out-csv", type=Path, default=BASE_QC / "stretch/bruun_slr_2050_screen.csv")
    args = ap.parse_args()

    # Crude IPCC AR6-style 2050 SLR screening scenarios (m)
    scenarios = [
        {"scenario": "SSP1-2.6_low_2050_m", "slr_m": 0.15},
        {"scenario": "SSP2-4.5_med_2050_m", "slr_m": 0.22},
        {"scenario": "SSP5-8.5_high_2050_m", "slr_m": 0.30},
    ]
    rows = []
    for s in scenarios:
        retreat_m = s["slr_m"] * (args.active_width_m / args.hc_m)
        rows.append({
            **s,
            "active_width_m": args.active_width_m,
            "hc_m": args.hc_m,
            "bruun_retreat_m": round(retreat_m, 1),
            "label": "crude_screen_only",
        })
    out = pd.DataFrame(rows)
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out_csv, index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
