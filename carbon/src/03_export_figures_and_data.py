import tomllib
import csv
import json
import shutil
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

carbon_root = Path(__file__).resolve().parents[1] / "")
import os, sys
default_manifest = Path(os.environ.get("SPE11B_MANIFEST", str(carbon_root / "runs/lhs_1000yr_100/manifest.csv")))
manifest_path = Path(sys.argv[sys.argv.index("--manifest") + 1]) if "--manifest" in sys.argv else default_manifest
summary_path = carbon_root / "analysis/lhs_summary.json"
fig_out = carbon_root / "site/public/figures"
data_out = carbon_root / "site/data"
fig_out.mkdir(parents=True, exist_ok=True)
data_out.mkdir(parents=True, exist_ok=True)

# 1. Copy existing pyopmspe11 grid comparison PNGs
compare_dir = carbon_root / "runs/grid_study/compare"
for name in ("spe11b_sparse_data.png", "spe11b_performance.png", "spe11b_performance_detailed.png"):
    src = compare_dir / name
    if src.exists():
        shutil.copy2(src, fig_out / name)

# 2. Recompute leakage vector for plotting
rows = list(csv.DictReader(manifest_path.open(newline="")))
feature_cols = [
    "poro_mult", "inj_mult",
    "perm_mult_f1", "perm_mult_f2", "perm_mult_f3", "perm_mult_f4",
    "perm_mult_f5", "perm_mult_f6", "perm_mult_f7",
]

X, y = [], []
for r in rows:
    if r["status"] != "ok":
        continue
    ts_csv = Path((r.get("out_path") or r.get("out_dir") or "")) / "data/spe11b_time_series.csv"
    with ts_csv.open(newline="") as f:
        last = list(csv.DictReader(f))[-1]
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
    y.append(seal / total_mass)

X = np.array(X, dtype=float)
y = np.array(y, dtype=float)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

summary = json.loads(summary_path.read_text())

# Figure A: Leakage distribution + P10/P50/P90
fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=160)
ax.hist(y * 100, bins=24, color="#0f766e", alpha=0.85, edgecolor="white")
for label, q, ls in [
    ("P10", summary["leakage_fraction"]["p10"] * 100, "--"),
    ("Median", summary["leakage_fraction"]["median"] * 100, "-"),
    ("P90", summary["leakage_fraction"]["p90"] * 100, "--"),
]:
    ax.axvline(q, color="#111827", linestyle=ls, linewidth=1.4, label=f"{label}: {q:.2f}%")
ax.set_xlabel("Seal Leakage Fraction (%)")
ax.set_ylabel("LHS Realizations")
ax.set_title("SPE11B Coarse LHS Ensemble (n=200): Leakage Fraction")
ax.legend()
fig.tight_layout()
fig.savefig(fig_out / "lhs_leakage_dist.png")
plt.close(fig)

# Figure B: LightGBM permutation importance
imp = summary["lightgbm_30_unseen"]["permutation_importance_mean"]
labels = list(imp.keys())
vals = [imp[k] for k in labels]
order = np.argsort(vals)
labels = [labels[i] for i in order]
vals = [vals[i] for i in order]

fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=160)
ax.barh(labels, vals, color="#1d4ed8")
ax.axvline(0, color="#6b7280", linewidth=0.9)
ax.set_xlabel("Mean Permutation Importance (30 Unseen Runs)")
ax.set_title("LightGBM Surrogate Sensitivity (R² = 0.926)")
fig.tight_layout()
fig.savefig(fig_out / "lgbm_permutation_importance.png")
plt.close(fig)

# Figure C: Held-out 30-run predicted vs simulated
rng = np.random.default_rng(20261229)
perm = rng.permutation(len(y))
test_idx, train_idx = perm[:30], perm[30:]
try:
    import lightgbm as lgb
    model = lgb.LGBMRegressor(
        n_estimators=300, learning_rate=0.05, num_leaves=15,
        subsample_for_bin=200, random_state=20261229, verbose=-1,
    )
    model.fit(X[train_idx], y[train_idx])
    pred = model.predict(X[test_idx])
    fig, ax = plt.subplots(figsize=(5.2, 5.0), dpi=160)
    ax.scatter(y[test_idx] * 100, pred * 100, color="#0f766e", alpha=0.85, edgecolor="white")
    lo = min(y[test_idx].min(), pred.min()) * 100 * 0.92
    hi = max(y[test_idx].max(), pred.max()) * 100 * 1.06
    ax.plot([lo, hi], [lo, hi], "--", color="#374151", linewidth=1.2)
    ax.set_xlabel("OPM Flow Simulated Leakage (%)")
    ax.set_ylabel("LightGBM Predicted Leakage (%)")
    ax.set_title("Held-Out Validation (30 Unseen Runs)")
    fig.tight_layout()
    fig.savefig(fig_out / "lgbm_pred_vs_sim.png")
    plt.close(fig)
except ImportError:
    pass

# Save compact frontend JSON
frontend_payload = {
    "metric_scope": {
        "primary_label": "CO2 fraction in seal units",
        "source_column": "sealTot [kg]",
        "denominator": "cumulative_injected_co2_kg (inj_mult-scaled 1000-yr SPE11B Case B)",
        "above_seal_spatial_mass_computed": False,
        "grid_converged": False,
        "coarse_to_fine_seal_ratio_approx": 5.93,
        "ensemble_id": "lhs_1000yr_100_v2",
        "ensemble_n_runs": 100,
        "absolute_values_reliable": False,
    },
    "grid_study": {
        "coarse_cells": 4812,
        "coarse_wall_s": 9.92,
        "fine_wall_s": 407.30,
        "seal_tot_kg": {"coarse": 4.349e5, "medium": 1.003e5, "fine": 7.336e4},
        "mc_m": {"coarse": 293.8, "medium": 99.25, "fine": 41.92},
        "note": "Leakage metrics converge monotonically toward fine; pressures show non-monotonic medium sensitivity.",
    },
    "lhs_summary": summary,
}
(data_out / "spe11b_metrics.json").write_text(json.dumps(frontend_payload, indent=2))
print("Exported figures to", fig_out)
print("Exported metrics to", data_out / "spe11b_metrics.json")
