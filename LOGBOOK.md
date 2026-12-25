# Project Logbook

## 2026-12-24
- **Ran:** Installed Miniforge (`conda 26.11.0`, `mamba 2.10.0`) in Ubuntu WSL; rebuilt `portfolio` (Python 3.11) with core + GIS (`geopandas`, `rasterio`) and API wrappers (`earthengine-api`, `cdsapi`, `geemap`, `pyextremes`).
- **Broke:** Initial `curl` download timed out at 85%; `libmamba` hit `Download error (7)` on `conda.anaconda.org`; incremental `conda install` hit locked `pyside6`/`qt6-main` (`libharfbuzz 15.0.0` vs `>=15.2.0`) and `libclang13`/`libpsl` conflicts.
- **Decided:** Keep conda environments in `~/`; rebuild `portfolio` cleanly without `jupyterlab` (deferring Jupyter to a separate env or `pip` check); use Chrome manually for GEE OAuth.

## 2026-12-25
- **Ran:** Completed `earthengine authenticate` via Chrome; created dedicated SSH key `~/.ssh/id_ed25519_meiguode` with `github-meiguode` alias and verified `Meiguode` auth.
- **Broke:** `ssh -T github-meiguode` initially hit `Permission denied (publickey)` before the key was active/matched; direct `-i` test succeeded.
- **Decided:** Keep `~/.ssh/id_ed25519` untouched for the other GitHub account; route `portfolio` through `github-meiguode`.

- 2026-12-25: Completed `05_stretch_engineering.py` (10,000-trial Monte Carlo rig moves, Morison storm-load proxy, clay penetration range, and sand-over-clay punch-through screen). Explicitly logged that the Morison and punch-through files are screening proxies—not certified ISO 19905-1 or Marine Warranty Surveyor (MWS) sign-offs—and that ERA5 lacks local buoy or altimeter validation.
