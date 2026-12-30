# Offshore Screening

Question: Do 72 h storm windows and simplified Morison loads give a reliable screen?
Answer: At 72 h the model is only about 2% better than monthly climatology, overall coverage is about 88% (not 90%, and monthly climatology does not raise it), and Wheeler Morison peak base shear is 0.59 MN (14.11 MN·m moment) across Tp 10–16 s.
Method: Conformal/window screening on metocean series plus `offshore/src/05_stretch_engineering.py` writing `stretch_storm_loads_proxy.csv`.
Limits: Screening only; the spudcan proxy is removed, and structural siting needs full FEA and soil borings.
