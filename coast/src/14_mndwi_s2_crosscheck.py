import argparse
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import pandas as pd


def compute_metrics(ref: np.ndarray, test: np.ndarray) -> dict:
    mask = np.isfinite(ref) & np.isfinite(test)
    r = ref[mask]
    t = test[mask]
    err = t - r
    pearson_r = float(np.corrcoef(r, t)[0, 1]) if len(r) > 1 else float("nan")
    return {
        "n": int(len(r)),
        "pearson_r": pearson_r,
        "bias_m": float(np.mean(err)),
        "mae_m": float(np.mean(np.abs(err))),
        "rmse_m": float(np.sqrt(np.mean(err**2))),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gee-s2-csv", type=Path, required=True)
    ap.add_argument("--ref-col", type=str, default="baseline_pos_m")
    ap.add_argument("--test-col", type=str, default="s2_mndwi_pos_m")
    ap.add_argument(
        "--out-json",
        type=Path,
        default=Path(
            str(ROOT / "data/processed/coastal/ibeno_25km_qc/deliverable_untided/external_validation_metrics.json")
        ),
    )
    args = ap.parse_args()

    df = pd.read_csv(args.gee_s2_csv)
    metrics = compute_metrics(
        df[args.ref_col].to_numpy(dtype=float),
        df[args.test_col].to_numpy(dtype=float),
    )
    payload = {
        "validation_status": "same_sensor_crosscheck_not_independent",
        "disclaimer": (
            "Uses Sentinel-2 MNDWI/Otsu; NOT independent validation because Sentinel-2 is "
            "already in the main series. Digitize high-resolution imagery (>=3 dates) for true validation."
        ),
        "reference_col": args.ref_col,
        "candidate_col": args.test_col,
        **metrics,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
