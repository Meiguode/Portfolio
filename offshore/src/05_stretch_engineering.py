from pathlib import Path
import numpy as np
import pandas as pd


def solve_dispersion_k(T: float, d: float, g: float = 9.81, tol: float = 1e-10) -> float:
    """Solve omega^2 = g * k * tanh(k * d) for wavenumber k (rad/m)."""
    omega = 2.0 * np.pi / T
    k0 = (omega ** 2) / g
    k = k0 / np.sqrt(np.tanh(k0 * d)) if np.tanh(k0 * d) > 1e-6 else k0
    for _ in range(100):
        th = np.tanh(k * d)
        f = g * k * th - omega ** 2
        df = g * (th + k * d * (1.0 - th ** 2))
        step = f / df
        k -= step
        if abs(step) < tol:
            break
    return float(k)


def morison_cycle_loads(
    H_max: float,
    T: float | None = None,
    T_grid: tuple[float, ...] = tuple(float(t) for t in range(10, 17)),
    d: float = 40.0,
    D: float = 4.0,
    Cd: float = 1.0,
    Cm: float = 1.8,
    rho: float = 1025.0,
    g: float = 9.81,
    nz: int = 200,
    nt: int = 360,
) -> dict[str, float]:
    """Wheeler-stretched Airy wave + Morison loads swept over Tp in 10..16 s."""
    a = 0.5 * H_max
    area = np.pi * (D ** 2) / 4.0
    phases = np.linspace(0.0, 2.0 * np.pi, nt, endpoint=False)

    best = None
    for Tp in T_grid:
        k = solve_dispersion_k(Tp, d, g=g)
        omega = 2.0 * np.pi / Tp
        sinh_kd = np.sinh(k * d)

        shear_t = np.zeros(nt)
        moment_t = np.zeros(nt)
        for i, theta in enumerate(phases):
            eta = a * np.cos(theta)
            denom = d + eta
            if denom <= 1e-6:
                continue
            z = np.linspace(-d, eta, nz)
            zs = d * (z - eta) / denom
            profile = np.cosh(k * (zs + d)) / sinh_kd
            u = omega * a * profile * np.cos(theta)
            udot = (omega ** 2) * a * profile * np.sin(theta)
            arm = z + d

            f_drag = 0.5 * rho * Cd * D * u * np.abs(u)
            f_iner = rho * Cm * area * udot
            f_tot = f_drag + f_iner

            shear_t[i] = np.trapezoid(f_tot, z)
            moment_t[i] = np.trapezoid(f_tot * arm, z)

        peak_shear_mn = float(np.max(np.abs(shear_t)) / 1e6)
        peak_moment_mnm = float(np.max(np.abs(moment_t)) / 1e6)
        if best is None or peak_shear_mn > best["peak_base_shear_MN"]:
            best = {
                "water_depth_m": d,
                "equiv_cylinder_diam_m": D,
                "governing_Tp_s": float(Tp),
                "Tp_min_s": float(min(T_grid)),
                "Tp_max_s": float(max(T_grid)),
                "reference_mwp_s": float(T) if T is not None else np.nan,
                "wavelength_m": float(2.0 * np.pi / k),
                "H_max_m": float(H_max),
                "Cd": Cd,
                "Cm": Cm,
                "peak_base_shear_MN": peak_shear_mn,
                "peak_overturning_moment_MNm": peak_moment_mnm,
            }
    return best


def clay_penetration_depths(
    preload_MN: float = 50.0,
    diameter_m: float = 14.0,
    su0_kpa: float = 10.0,
    su_grad_kpa_m: float = 1.5,
    nc_values: tuple[float, ...] = (6.0, 7.0, 8.0, 9.0),
) -> pd.DataFrame:
    """Solve Nc * (su0 + k*z) * A = preload_MN * 1e3 (kN)."""
    area_m2 = np.pi * (diameter_m ** 2) / 4.0
    target_kn = preload_MN * 1e3
    rows = []
    for nc in nc_values:
        # target_kn / (nc * area_m2) = su0 + su_grad * z
        req_su = target_kn / (nc * area_m2)
        z_m = max(0.0, (req_su - su0_kpa) / su_grad_kpa_m)
        rows.append({
            "Nc": nc,
            "spudcan_area_m2": area_m2,
            "preload_MN": preload_MN,
            "required_su_kPa": req_su,
            "penetration_depth_m": z_m,
        })
    return pd.DataFrame(rows)


def sand_over_clay_punch_screen(
    diameter_m: float = 14.0,
    preload_MN: float = 50.0,
    sand_thickness_m: float = 4.0,
    gamma_sand_kn_m3: float = 19.0,
    kp_tan_delta: float = 1.2,
    su_clay_kpa: float = 15.0,
    nc_clay: float = 7.5,
) -> pd.DataFrame:
    """Simplified load-spread / punching-shear screening (strong sand over weak clay)."""
    area_m2 = np.pi * (diameter_m ** 2) / 4.0
    target_kn = preload_MN * 1e3
    # Punching shear resistance through sand plug + underlying clay bearing (screening approx)
    q_clay_kn = nc_clay * su_clay_kpa * area_m2
    perimeter_m = np.pi * diameter_m
    punch_sand_kn = 0.5 * gamma_sand_kn_m3 * (sand_thickness_m ** 2) * kp_tan_delta * perimeter_m
    # Load-spread diameter at clay interface (1:2 vertical:horizontal spread proxy)
    d_eff = diameter_m + sand_thickness_m
    area_eff = np.pi * (d_eff ** 2) / 4.0
    q_spread_clay_kn = nc_clay * su_clay_kpa * area_eff

    rows = []
    for h_sand in [2.0, 4.0, 6.0, 8.0]:
        d_eff_i = diameter_m + h_sand
        area_eff_i = np.pi * (d_eff_i ** 2) / 4.0
        q_clay_i = nc_clay * su_clay_kpa * area_eff_i
        punch_i = 0.5 * gamma_sand_kn_m3 * (h_sand ** 2) * kp_tan_delta * perimeter_m
        cap_mn = (q_clay_i + punch_i) / 1e3
        fos = cap_mn / preload_MN
        rows.append({
            "sand_thickness_m": h_sand,
            "est_capacity_MN": cap_mn,
            "preload_MN": preload_MN,
            "fos_proxy": fos,
            "punch_through_flag": "HIGH_RISK" if fos < 1.25 else ("WATCH" if fos < 1.6 else "OK"),
        })
    _ = (target_kn, q_clay_kn, punch_sand_kn, q_spread_clay_kn)
    return pd.DataFrame(rows)


def monte_carlo_rig_move(
    df: pd.DataFrame,
    hs_limit: float = 1.5,
    wind_limit: float = 12.9,
    n_trials: int = 10_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Monte Carlo rig move: jack-down 8h, tow 36h, position 8h, preload/jack-up 20h."""
    rng = np.random.default_rng(seed)
    tasks = [
        ("jack_down", 8),
        ("tow", 36),
        ("position", 8),
        ("preload_jack_up", 20),
    ]
    total_task_h = sum(h for _, h in tasks)

    hs = df["swh"].to_numpy(dtype=np.float64)
    wind = df["wind_speed_10m"].to_numpy(dtype=np.float64)
    months = df.index.month.to_numpy()
    n = len(df)

    # Precompute valid start flags for each task duration over [t, t+dur)
    valid_mats = {}
    ok = (hs <= hs_limit) & (wind <= wind_limit)
    csum = np.concatenate([[0], np.cumsum(ok.astype(np.int32))])
    for name, dur in tasks:
        n_valid = n - dur + 1
        valid_mats[name] = (csum[dur : dur + n_valid] - csum[:n_valid]) == dur

    max_start = n - total_task_h - 720  # 30-day search cap for wait time
    rows = []

    for m in range(1, 13):
        candidate_starts = np.where(months[:max_start] == m)[0]
        starts = rng.choice(candidate_starts, size=n_trials, replace=True)
        durations_h = np.empty(n_trials, dtype=np.float64)

        for i, t0 in enumerate(starts):
            t = int(t0)
            wait_h = 0
            for name, dur in tasks:
                ok_arr = valid_mats[name]
                task_wait = 0
                while t < len(ok_arr) and not ok_arr[t] and task_wait < 720:
                    t += 1
                    wait_h += 1
                    task_wait += 1
                t += dur
            durations_h[i] = total_task_h + wait_h

        rows.append({
            "month": m,
            "n_trials": n_trials,
            "task_hours_base": total_task_h,
            "p50_duration_h": float(np.percentile(durations_h, 50)),
            "p90_duration_h": float(np.percentile(durations_h, 90)),
            "p90_wait_h": float(np.percentile(durations_h - total_task_h, 90)),
        })

    return pd.DataFrame(rows)


def main() -> None:
    repo = Path.home() / "portfolio"
    in_path = repo / "data" / "processed" / "offshore" / "era5_1990_2025.parquet"
    pot_path = repo / "offshore" / "outputs" / "extremes_pot_pyextremes.csv"
    out_dir = repo / "offshore" / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(in_path).sort_index()
    df.index = pd.to_datetime(df.index, utc=True).tz_localize(None)

    # 1. Monte Carlo rig move
    mc_df = monte_carlo_rig_move(df, hs_limit=1.5, wind_limit=12.9, n_trials=10_000, seed=42)
    mc_df.to_csv(out_dir / "stretch_montecarlo_rig_move.csv", index=False)

    # 2. Storm loads (40 m depth, 4 m cylinder, H_max = 1.86 * Hs_100, Cd=1.0, Cm=1.8)
    pot = pd.read_csv(pot_path)
    hs_100 = float(
        pot[(pot["threshold_pct"] == 98) & (pot["return_period_yr"] == 100)]["swh_m"].iloc[0]
    )
    h_max = 1.86 * hs_100
    mwp_ref = float(np.percentile(df["mwp"].to_numpy(), 99))
    loads = morison_cycle_loads(
        H_max=h_max, T=mwp_ref, T_grid=tuple(float(t) for t in range(10, 17)),
        d=40.0, D=4.0, Cd=1.0, Cm=1.8
    )
    loads["hs_100yr_pot98_m"] = hs_100
    pd.DataFrame([loads]).to_csv(out_dir / "stretch_storm_loads_proxy.csv", index=False)

    # 3. Clay penetration (14 m spudcan, 50 MN preload, su = 10 + 1.5z kPa, Nc in 6..9)
    clay_df = clay_penetration_depths(preload_MN=50.0, diameter_m=14.0)
    clay_df.to_csv(out_dir / "stretch_clay_penetration.csv", index=False)

    # 4. Sand-over-clay punch-through screen
    punch_df = sand_over_clay_punch_screen(diameter_m=14.0, preload_MN=50.0)
    punch_df.to_csv(out_dir / "stretch_punch_through_screen.csv", index=False)

    print("Wrote all 4 stretch engineering outputs to", out_dir)


if __name__ == "__main__":
    main()
