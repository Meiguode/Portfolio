# Offshore Jack-Up Screening (4.0°N, 7.5°E)

Assumed site south of the Niger Delta in the Gulf of Guinea (confirm sea location in QGIS/Google Earth).
Wave fields sit on a 0.5° grid and 10 m winds on a 0.25° grid; merge strictly on UTC timestamp.

## Caveats
- ERA5 is coarse near shore and smooths local squalls.
- Treat outputs as a screening study, not an operational or marine warranty decision.
- No buoy validation yet; satellite altimeter comparisons are a recommended stretch check.
# Offshore Jack-Up Rig Screening — Gulf of Guinea (4.0°N, 7.5°E)

Screening workflow built on ERA5 hourly hindcasts (1990–2025; 315,576 rows, 0 missing hours) for jack-up mobilization limits ($H_s \le 1.0, 1.5, 2.0\text{ m}$; $U_{10} \le 12.9\text{ m/s}$).

## Key Findings
- **Wave-governed operations:** 10 m wind stays well below 12.9 m/s year-round; $H_s$ controls 72 h weather windows.
- **Seasonal schedule:** Nov–Apr offers >92% 72 h window availability at $H_s \le 1.5\text{ m}$; Jul–Aug drops to 44–47% with 10–18 h median wait times.
- **Extremes:** Gumbel annual maxima and `pyextremes` POT (`r="48h"`) agree closely through 50 yr (~2.67–2.82 m); POT `P98` gives a 100 yr $H_s$ of 2.95 m (95% CI: 2.80–3.10 m).
- **Forecasting & uncertainty:** LightGBM beats persistence across 6–72 h, but global split-conformal intervals under-cover in Jun–Aug (~71–82% at 48 h vs. 90% nominal), motivating month-conditional calibration in future iterations.

## Scope & Limitations
- Screening study only: not an operational forecast or a certified ISO 19905-1 assessment or Marine Warranty Surveyor (MWS) sign-off.
- `stretch_storm_loads_iso_proxy.csv` and `stretch_punch_through_screen.csv` are simplified screening proxies (single-cylinder Airy/Morison wave load, assumed `40 m` depth, `4 m` cylinder, `Cd = 1.0`, `Cm = 1.8`, `H_max = 1.86 * Hs_100`; simplified clay bearing and sand-over-clay punch-through checks without multi-leg wake shielding, dynamic amplification, marine growth, or site-specific CPT/borehole logs).
- ERA5 is coarse near shore, smooths local squalls, and lacks local buoy or satellite altimeter validation in this repository.

