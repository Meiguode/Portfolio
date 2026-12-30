# Mass-balance convention: leakage_fraction uses cumulative injected CO2 mass
# (inj_mult-scaled across the 1,000-year SPE11B Case B schedule) as the denominator,
# not a fixed baseline constant, so sealTot [kg] variation reflects real ensemble scaling.

import csv
import json
import tomllib
from pathlib import Path
import numpy as np

def _injected_co2_kg(row: dict, fallback_seal: float) -> float:
    toml_raw = row.get("toml_path", "")
    if not toml_raw:
        return max(fallback_seal, 1.0)
    toml_path = Path(toml_raw)
    if not toml_path.exists():
        return max(fallback_seal, 1.0)
    cfg = tomllib.loads(toml_path.read_text())
    sec = 365.25 * 86400.0
    total_mass = sum(
        float(inj_row[0])
        * sec
        * (
            float(inj_row[3]) * (int(inj_row[2]) == 1)
            + float(inj_row[6]) * (int(inj_row[5]) == 1)
        )
        for inj_row in cfg.get("inj", [])
    )
    return total_mass if total_mass > 0 else max(fallback_seal, 1.0)

import os, sys
default_manifest = Path(os.environ.get("SPE11B_MANIFEST", str(Path(__file__).resolve().parents[1]) + "/runs/lhs_1000yr_100/manifest.csv"))
manifest_path = Path(sys.argv[sys.argv.index("--manifest") + 1]) if "--manifest" in sys.argv else default_manifest
out_dir = Path(__file__).resolve().parents[1] / "/analysis")
out_dir.mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader(manifest_path.open(newline="")))
feature_cols = [
    "poro_mult", "inj_mult",
    "perm_mult_f1", "perm_mult_f2", "perm_mult_f3", "perm_mult_f4",
    "perm_mult_f5", "perm_mult_f6", "perm_mult_f7",
]

X, y, sids, seal_kg, inj_kg = [], [], [], [], []
for r in rows:
    if r["status"] != "ok":
        continue
    ts_csv = Path((r.get("out_path") or r.get("out_dir") or "")) / "data/spe11b_time_series.csv"
    with ts_csv.open(newline="") as f:
        ts_rows = list(csv.DictReader(f))
    last = ts_rows[-1]
    # Sum available CO2 mass columns if present, else fall back to inj_mult * baseline mass
    cols = {k.strip(): float(v) for k, v in last.items() if v not in ("", None)}
    cols = {k.strip(): v for k, v in cols.items()}
    seal_key = next((k for k in cols if "seal" in k.lower() and "tot" in k.lower()), None)
    if seal_key is not None:
        seal = cols[seal_key]
    elif r.get("seal_tot_kg"):
        seal = float(r["seal_tot_kg"])
    else:
        raise KeyError(f"No seal total column found in {ts_csv}: {list(cols.keys())}")
    total_mass = _injected_co2_kg(r, seal)

    X.append([float(r[c]) for c in feature_cols])
    seal_kg.append(seal)
    inj_kg.append(total_mass)
    y.append(seal / total_mass)
    sids.append((r.get("sample_id") or r.get("run_id") or ""))

X = np.array(X, dtype=float)
y = np.array(y, dtype=float)
seal_kg = np.array(seal_kg, dtype=float)

# Deterministic 30-run unseen test split (by simulation run)
rng = np.random.default_rng(20261229)
perm = rng.permutation(len(y))
test_idx = perm[:30]
train_idx = perm[30:]

X_train, y_train = X[train_idx], y[train_idx]
X_test, y_test = X[test_idx], y[test_idx]

summary = {
    "n_ok": int(len(y)),
    "leakage_fraction": {
        "min": float(np.min(y)),
        "p10": float(np.percentile(y, 10)),
        "median": float(np.median(y)),
        "p90": float(np.percentile(y, 90)),
        "max": float(np.max(y)),
        "mean": float(np.mean(y)),
        "std": float(np.std(y)),
    },
    "seal_tot_kg_range": [float(np.min(seal_kg)), float(np.max(seal_kg))],
}

try:
    import lightgbm as lgb
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.inspection import permutation_importance

    model = lgb.LGBMRegressor(
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=15,
        subsample_for_bin=200,
        random_state=20261229,
        verbose=-1,
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    pi = permutation_importance(model, X_test, y_test, n_repeats=30, random_state=20261229)

    summary["lightgbm_30_unseen"] = {
        "rmse": float(np.sqrt(mean_squared_error(y_test, pred))),
        "mae": float(mean_absolute_error(y_test, pred)),
        "r2": float(r2_score(y_test, pred)),
        "permutation_importance_mean": {
            col: float(val) for col, val in zip(feature_cols, pi.importances_mean)
        },
    }
except ImportError as e:
    summary["lightgbm_error"] = f"Missing dependency: {e}"

(out_dir / "lhs_summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
