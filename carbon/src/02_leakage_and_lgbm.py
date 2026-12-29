import csv
import json
import tomllib
from pathlib import Path
import numpy as np

manifest_path = Path("/home/dollars/portfolio/carbon/runs/lhs_200/manifest.csv")
out_dir = Path("/home/dollars/portfolio/carbon/analysis")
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
    ts_csv = Path(r["out_path"]) / "data/spe11b_time_series.csv"
    with ts_csv.open(newline="") as f:
        ts_rows = list(csv.DictReader(f))
    last = ts_rows[-1]
    # Sum available CO2 mass columns if present, else fall back to inj_mult * baseline mass
    cols = {k.strip(): float(v) for k, v in last.items() if v not in ("", None)}
    seal = cols.get("sealTot [kg]", float(r["seal_tot_kg"]))
    inv_keys = [k for k in ("mobA [kg]", "immA [kg]", "dissA [kg]", "sealA [kg]", "mobB [kg]", "immB [kg]", "dissB [kg]", "sealB [kg]", "sealTot [kg]") if k in cols]
    # Avoid double-counting sealA/sealB if sealTot already covers seal; use total inventory if available
    total_mass = sum(cols.get(k, 0.0) for k in ("mobA [kg]", "immA [kg]", "dissA [kg]", "mobB [kg]", "immB [kg]", "dissB [kg]", "sealTot [kg]"))
    if total_mass <= 0:
        cfg = tomllib.loads(Path(r["toml_path"]).read_text())
        inj_rate_sum = sum(row[3] + row[6] for row in cfg["inj"])
        dur_s = sum(row[0] for row in cfg["inj"]) * 365.25 * 86400.0
        total_mass = max(inj_rate_sum * dur_s, 1.0)

    X.append([float(r[c]) for c in feature_cols])
    seal_kg.append(seal)
    inj_kg.append(total_mass)
    y.append(seal / total_mass)
    sids.append(r["sample_id"])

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
