## 2026-12-25 — IBENO_SMOKE Retrieval
- Project: `ee-dollars`
- AOI: `data/processed/coastal/ibeno_aoi.geojson` (`[7.99, 4.53, 8.22, 4.59]`, ~25.52 km W-E, ~6.66 km S-N in EPSG:32632)
- Window: `2024-01-01` to `2025-01-01`, satellites `['L8', 'L9', 'S2']`
- Downloaded: L8=23, L9=27, S2=89 (139 total; 28 L8 Tier 2 excluded from time-series)
- Output: `data/raw/coastal/IBENO_SMOKE` (`IBENO_SMOKE_metadata.pkl` + L8/L9/S2 dirs)
- Note: GDAL `ms_bands.tif` mixed-dtype warning observed during S2 export.





## Niger Delta Coastal Vulnerability Screening — Ibeno Corridor (1986–2050)

Screening-level shoreline trend, hindcast, and 2050 exposure assessment across **262 shore-normal transects** (~26.2 km of open sandy beach at Ibeno, Akwa Ibom; `EPSG:32632`; 73,486 QC-kept intersections across 487 dates from Landsat 5/7/8/9 and Sentinel-2). On the `≤2012 → 2013–2025` hindcast, **Theil-Sen** regression (median rate **-0.53 m/yr**, range **-4.53 to +2.97 m/yr**, median 95% CI width **2.01 m/yr**) outperformed OLS (**24.11 m** vs **21.91 m** median RMSE) and gradient boosting (**28.36 m**, 43/262 wins), anchoring a **50.1 m** median 2050 uncertainty band (`ibeno_2050_band.gpkg`). Same-sensor GEE Sentinel-2 MNDWI/Otsu cross-check (not independent validation) yielded **r = 0.604**, bias **+17.62 m**, MAE **26.19 m**, and RMSE **34.19 m** (*n* = 36), while OpenStreetMap screening showed **0 direct intersections** (nearest road **813.4 m**, nearest mapped place **1,836.5 m**). Stretch wave/transport modules (1990–2025 ERA5; CERC median *Q* = **7.35×10⁵ m³/yr** (hourly CERC, `tp_s` mean-period fallback), Bruun 2050 crude screen **7.5–15.0 m** for 0.15–0.30 m SLR) reinforce keeping Theil-Sen as the primary projection. **Limitations & disclaimer:** Current v1.0 baseline is **untided** (`dry_run_zero_tide`, pending AVISO+ FES2022 NetCDF grids), omits 1986–1989 in the ERA5 stretch, reflects sparse OSM building coverage (*n* = 23), and flags **`T049–T052` and `T168`** (plus flank checks `T000–T001`, `T262–T263`) as too uncertain for siting. *Screening-level assessment only; not a coastal engineering or design assessment.*
