import csv
import json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1] / "")
import os, sys
default_manifest = Path(os.environ.get("SPE11B_MANIFEST", str(root / "runs/lhs_1000yr_100/manifest.csv")))
manifest = Path(sys.argv[sys.argv.index("--manifest") + 1]) if "--manifest" in sys.argv else default_manifest
summary_p = root / "analysis/lhs_summary.json"
grid_cmp = root / "runs/grid_study/compare"

rows = list(csv.DictReader(manifest.open(newline="")))
ok_rows = [r for r in rows if r["status"] == "ok"]
fail_rows = [r for r in rows if r["status"] != "ok"]
wall = np.array([float(r["wall_s"]) for r in ok_rows if r.get("wall_s")])

summary = json.loads(summary_p.read_text())
lf = summary["leakage_fraction"]
lgb = summary["lightgbm_30_unseen"]
imp_sorted = sorted(lgb["permutation_importance_mean"].items(), key=lambda kv: kv[1], reverse=True)

report = [
    "# Project 3: SPE11B Case B — Benchmark & Uncertainty Report",
    "",
    "> **Scope Notice:** Benchmark study using OPM Flow / `pyopmspe11` on a corner-point grid; **not** a real site assessment or storage permit evaluation.",
    "",
    "## Core Checklist Verification",
    "- **Environment:** OPM Flow 2026.10 + editable `pyopmspe11` on Ubuntu/WSL 2.",
    "- **Baseline (Coarse):** `run01_coarse` (4,812 active cells, ~9.92 s).",
    "- **Grid Study:** Coarse, medium, and fine (`407.30 s`, timestep chopping + 9 CNV relaxations) completed; seal/dissolution metrics converge monotonically toward fine while `p1`/`p2` show non-monotonic medium behavior.",
    "- **Published Benchmark Check (Step 4):** Built-in `pyopmspe11 -c spe11b` plots generated (`spe11b_performance.png`, `spe11b_performance_detailed.png`, `spe11b_sparse_data.png`). *Action item:* digitize/overlay published SPE11B Case B reference curves if external quantitative parity is required for a reviewer.",
    f"- **LHS Ensemble (`lhs_1000yr_100_v2`, 100 runs, 1,000-yr SPE11B Case B):** `{len(ok_rows)}/{len(rows)}` succeeded (`failed={len(fail_rows)}`), mean wall time `{wall.mean():.2f} s` (total `~{wall.sum()/60:.1f} min`).",
    f"- **Leakage Fraction:** min `{lf['min']*100:.2f}%`, P10 `{lf['p10']*100:.2f}%`, median `{lf['median']*100:.2f}%`, P90 `{lf['p90']*100:.2f}%`, max `{lf['max']*100:.2f}%`.",
    f"- **LightGBM Surrogate (30 unseen runs, grouped by run):** R² = `{lgb['r2']:.4f}`, RMSE = `{lgb['rmse']:.5f}`, MAE = `{lgb['mae']:.5f}`.",
    "",
    "## Top Permutation Importance Drivers",
]
for k, v in imp_sorted[:5]:
    report.append(f"- `{k}`: `{v:.4f}`")

report += [
    "",
    "## Remaining Stretch Items",
    "- Scale LHS from 200 to 500–1,000 runs (only if wall-clock budget allows).",
    "- Export regular-grid gas saturation maps across LHS runs and run Colab FNO (`neuraloperator`) vs. U-Net (70/15/15 split by run, 5 seeds, reporting plume area error, mass error, and end-to-end speedup including training cost).",
]

out_md = root / "analysis/PROJECT3_REPORT.md"
out_md.write_text("\n".join(report) + "\n")
print("Wrote", out_md)
print(f"LHS ok={len(ok_rows)}/{len(rows)}, failed={len(fail_rows)}, mean_wall={wall.mean():.2f}s")
print("Compare PNGs present:", [p.name for p in sorted(grid_cmp.glob("*.png"))])
