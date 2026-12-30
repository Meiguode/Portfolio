# Project 3: SPE11B Case B — Benchmark & Uncertainty Report

> **Scope Notice:** Benchmark study using OPM Flow / `pyopmspe11` on a corner-point grid; **not** a real site assessment or storage permit evaluation.

## Core Checklist Verification
- **Environment:** OPM Flow 2026.10 + editable `pyopmspe11` on Ubuntu/WSL 2.
- **Baseline (Coarse):** `run01_coarse` (4,812 active cells, ~9.92 s).
- **Grid Study:** Coarse, medium, and fine (`407.30 s`, timestep chopping + 9 CNV relaxations) completed; seal/dissolution metrics converge monotonically toward fine while `p1`/`p2` show non-monotonic medium behavior.
- **Published Benchmark Check (Step 4):** Built-in `pyopmspe11 -c spe11b` plots generated (`spe11b_performance.png`, `spe11b_performance_detailed.png`, `spe11b_sparse_data.png`). *Action item:* digitize/overlay published SPE11B Case B reference curves if external quantitative parity is required for a reviewer.
- **LHS Ensemble (`lhs_1000yr_100_v2`, 100 runs, 1,000-yr SPE11B Case B):** `100/100` succeeded (`failed=0`), mean wall time `81.81 s` (total `~136.3 min`).
- **Leakage Fraction:** min `3.33%`, P10 `4.28%`, median `5.98%`, P90 `7.18%`, max `9.03%`.
- **LightGBM Surrogate (30 unseen runs, grouped by run):** R² = `0.8314`, RMSE = `0.00486`, MAE = `0.00373`.

## Top Permutation Importance Drivers
- `perm_mult_f1`: `0.9505`
- `perm_mult_f5`: `0.3435`
- `inj_mult`: `0.0962`
- `poro_mult`: `0.0731`
- `perm_mult_f4`: `0.0251`

## Remaining Stretch Items
- Scale LHS from 200 to 500–1,000 runs (only if wall-clock budget allows).
- Export regular-grid gas saturation maps across LHS runs and run Colab FNO (`neuraloperator`) vs. U-Net (70/15/15 split by run, 5 seeds, reporting plume area error, mass error, and end-to-end speedup including training cost).

## Audit Caveats (Terminology & Grid Convergence)
- **Seal-unit metric scope:** `sealTot` measures CO2 held in the sealing units, not proven escape above the main seal. Spatial above-seal mass was not computed for the `lhs_1000yr_100_v2` ensemble; report this metric as **CO2 fraction in seal units**.
- **Grid-convergence warning:** The grid study is **not converged** (coarse `sealTot` is ~5.9x the fine value). Because `lhs_1000yr_100_v2` (100 runs) uses the coarse grid, absolute mass and fraction values are unreliable; treat ensemble outputs as coarse-grid relative sensitivity/ranking signals unless paired with a medium-grid subset comparison.
