# Project 3: SPE11B Case B — Benchmark & Uncertainty Report

> **Scope Notice:** Benchmark study using OPM Flow / `pyopmspe11` on a corner-point grid; **not** a real site assessment or storage permit evaluation.

## Core Checklist Verification
- **Environment:** OPM Flow 2026.10 + editable `pyopmspe11` on Ubuntu/WSL 2.
- **Baseline (Coarse):** `run01_coarse` (4,812 active cells, ~9.92 s).
- **Grid Study:** Coarse, medium, and fine (`407.30 s`, timestep chopping + 9 CNV relaxations) completed; seal/dissolution metrics converge monotonically toward fine while `p1`/`p2` show non-monotonic medium behavior.
- **Published Benchmark Check (Step 4):** Built-in `pyopmspe11 -c spe11b` plots generated (`spe11b_performance.png`, `spe11b_performance_detailed.png`, `spe11b_sparse_data.png`). *Action item:* digitize/overlay published SPE11B Case B reference curves if external quantitative parity is required for a reviewer.
- **LHS Ensemble (200 runs):** `200/200` succeeded (`failed=0`), mean wall time `14.89 s` (total `~49.6 min`).
- **Leakage Fraction:** min `2.26%`, P10 `2.95%`, median `4.57%`, P90 `7.03%`, max `9.42%`.
- **LightGBM Surrogate (30 unseen runs, grouped by run):** R² = `0.9265`, RMSE = `0.00375`, MAE = `0.00232`.

## Top Permutation Importance Drivers
- `perm_mult_f5`: `1.0952`
- `perm_mult_f1`: `0.9784`
- `poro_mult`: `0.0633`
- `inj_mult`: `0.0510`
- `perm_mult_f7`: `0.0126`

## Remaining Stretch Items
- Scale LHS from 200 to 500–1,000 runs (only if wall-clock budget allows).
- Export regular-grid gas saturation maps across LHS runs and run Colab FNO (`neuraloperator`) vs. U-Net (70/15/15 split by run, 5 seeds, reporting plume area error, mass error, and end-to-end speedup including training cost).
