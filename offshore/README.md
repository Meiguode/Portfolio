# Offshore Jack-Up Rig Screening — Gulf of Guinea (4.0°N, 7.5°E)

Screening workflow built on ERA5 hourly hindcasts (1990–2025; 315,576 rows, 0 missing hours) for jack-up mobilization limits ($H_s \le 1.0, 1.5, 2.0\text{ m}$; $U_{10} \le 12.9\text{ m/s}$). Assumed site sits south of the Niger Delta in the Gulf of Guinea (confirm sea location in QGIS/Google Earth). Wave fields sit on a 0.5° grid and 10 m winds on a 0.25° grid; merge strictly on UTC timestamp.

## Key Findings
- **Wave-governed operations:** 10 m wind stays well below 12.9 m/s year-round; $H_s$ controls 72 h weather windows.
- **Seasonal schedule:** Nov–Apr offers >92% 72 h window availability at $H_s \le 1.5\text{ m}$; Jul–Aug drops to 44–47% with 10–18 h median wait times.
- **Extremes:** Gumbel annual maxima and `pyextremes` POT (`r="48h"`) agree closely through 50 yr (~2.67–2.82 m); POT `P98` gives a 100 yr $H_s$ of 2.95 m (95% CI: 2.80–3.10 m).
- **Forecasting & uncertainty:** LightGBM beats persistence across 6–72 h, but global split-conformal intervals under-cover in Jun–Aug (~71–82% at 48 h vs. 90% nominal); month-conditional (Mondrian) calibration sharpens dry-season coverage and lifts Jun–Jul, while April and August remain sensitive to 2019–2021 vs. 2022–2025 regime shifts.
- **Stretch engineering:** 10,000-trial Monte Carlo rig moves (`8 + 36 + 8 + 20 h`), Morison storm-load proxy (`0.52 MN` base shear, `11.44 MN·m` moment), clay penetration (`17.4–29.4 m` for $N_c \in [6, 9]$), and sand-over-clay punch-through screening.

## Reproducibility & Rerun
1. Place the processed ERA5 file at `data/processed/offshore/era5_1990_2025.parquet` (relative to the repo root `portfolio/`).
2. Ensure Python dependencies are installed (`numpy`, `pandas`, `lightgbm`, `matplotlib`, `pyarrow`, `pyextremes`).
3. Run from the repo root:
   ```bash
   python offshore/src/04_forecast_conformal.py
   python offshore/src/05_screening_and_stretch.py
   python offshore/src/05_stretch_engineering.py
