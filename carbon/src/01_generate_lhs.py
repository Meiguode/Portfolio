import re
import argparse
import csv
import subprocess
import time
import tomllib
from pathlib import Path
import numpy as np
from scipy.stats.qmc import LatinHypercube


def _replace_array_key(text: str, key: str, replacement: str) -> str:
    marker = f"{key} = ["
    start = text.find(marker)
    if start == -1:
        raise ValueError(f"Could not find {marker!r} in base TOML")
    depth = 0
    in_comment = False
    i = start + len(key) + 1
    while i < len(text):
        ch = text[i]
        if ch == "\n":
            in_comment = False
        elif ch == "#" and not in_comment:
            in_comment = True
        elif not in_comment:
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return text[:start] + replacement + text[i + 1 :]
        i += 1
    raise ValueError(f"Unclosed array for {key!r} in base TOML")


DEFAULT_INJ_ROWS = [
    [25, 5, 1, 0.035, 10, 1, 0.0, 10],
    [25, 5, 1, 0.035, 10, 1, 0.035, 10],
    [950, 50, 1, 0.0, 10, 1, 0.0, 10],
]


def apply_spe11b_inj_schedule(toml_text: str, inj_rows=DEFAULT_INJ_ROWS) -> str:
    formatted_rows = ",\n".join(
        "  [" + ", ".join(str(x) for x in row) + "]" for row in inj_rows
    )
    replacement = f"inj = [\n{formatted_rows}\n]"
    pattern = re.compile(r"(?ms)^inj\s*=\s*\[.*?^\]")
    if pattern.search(toml_text):
        return pattern.sub(replacement, toml_text, count=1)
    return toml_text.rstrip() + "\n\n" + replacement + "\n"

def build_toml(base_text: str, rock_rows: list[list[float]], inj_rows: list[list[float]]) -> str:
    rock_str = "rock = [\n" + ",\n".join(
        f"        [{r[0]:.6g}, {r[1]:.6g}]" for r in rock_rows
    ) + "\n]"
    inj_str = "inj = [\n" + ",\n".join(
        "        [" + ", ".join(
            f"{int(x)}" if isinstance(x, float) and x.is_integer() and j in (0, 1, 2, 4, 5, 7)
            else (f"{x:.6g}" if isinstance(x, float) else str(x))
            for j, x in enumerate(row)
        ) + "]"
        for row in inj_rows
    ) + "\n]"
    out = _replace_array_key(base_text, "rock", rock_str)
    out = _replace_array_key(out, "inj", inj_str)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-toml", type=Path, default=Path(__file__).resolve().parents[1] / "/pyopmspe11/examples/spe11b.toml"))
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[1] / "/runs/lhs_200"))
    ap.add_argument("--n-samples", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261229)
    ap.add_argument("--run-sim", action="store_true")
    ap.add_argument("--start-idx", type=int, default=0)
    ap.add_argument("--max-runs", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    raw = args.base_toml.read_text()
    base = tomllib.loads(raw)
    base_rock = [list(map(float, r)) for r in base["rock"]]
    base_inj = [list(map(float, r)) for r in base["inj"]]
    n_facies = len(base_rock)

    dim = n_facies + 2
    sampler = LatinHypercube(d=dim, seed=args.seed)
    u = sampler.random(n=args.n_samples)

    perm_mults = 10 ** (np.log10(0.3) + u[:, :n_facies] * (np.log10(3.0) - np.log10(0.3)))
    poro_mults = 0.8 + u[:, n_facies] * (1.2 - 0.8)
    inj_mults = 0.8 + u[:, n_facies + 1] * (1.2 - 0.8)

    cfg_dir = args.out_dir / "configs"
    sim_dir = args.out_dir / "sims"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    sim_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = args.out_dir / "manifest.csv"
    fieldnames = (
        ["sample_id", "poro_mult", "inj_mult"]
        + [f"perm_mult_f{f+1}" for f in range(n_facies)]
        + ["toml_path", "out_path", "status", "returncode", "wall_s", "seal_tot_kg", "bound_tot_kg"]
    )

    existing = {}
    if args.resume and manifest_path.exists():
        with manifest_path.open(newline="") as f:
            for r in csv.DictReader(f):
                existing[r["sample_id"]] = r

    end_idx = args.n_samples if args.max_runs is None else min(args.n_samples, args.start_idx + args.max_runs)

    rows = []
    for idx in range(args.n_samples):
        sid = f"lhs_{idx:03d}"
        rock_mod = [
            [base_rock[f][0] * float(perm_mults[idx, f]), base_rock[f][1] * float(poro_mults[idx])]
            for f in range(n_facies)
        ]
        inj_mod = []
        for row in base_inj:
            r = list(row)
            if len(r) >= 4:
                r[3] = float(r[3]) * float(inj_mults[idx])
            if len(r) >= 7:
                r[6] = float(r[6]) * float(inj_mults[idx])
            inj_mod.append(r)

        toml_path = cfg_dir / f"{sid}.toml"
        toml_path.write_text(build_toml(raw, rock_mod, inj_mod))
        out_path = sim_dir / sid

        prev = existing.get(sid)
        if prev and prev.get("status") == "ok":
            rows.append(prev)
            continue

        rec = {
            "sample_id": sid,
            "poro_mult": round(float(poro_mults[idx]), 6),
            "inj_mult": round(float(inj_mults[idx]), 6),
            **{f"perm_mult_f{f+1}": round(float(perm_mults[idx, f]), 6) for f in range(n_facies)},
            "toml_path": str(toml_path),
            "out_path": str(out_path),
            "status": prev.get("status", "pending") if prev else "pending",
            "returncode": prev.get("returncode", "") if prev else "",
            "wall_s": prev.get("wall_s", "") if prev else "",
            "seal_tot_kg": prev.get("seal_tot_kg", "") if prev else "",
            "bound_tot_kg": prev.get("bound_tot_kg", "") if prev else "",
        }

        if args.run_sim and (args.start_idx <= idx < end_idx):
            out_path.mkdir(parents=True, exist_ok=True)
            t0 = time.perf_counter()
            cmd = [
                "pyopmspe11", "-i", str(toml_path), "-o", str(out_path),
                "-m", "deck_flow_data", "-g", "performance_sparse", "-w", "5.0",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            dt = time.perf_counter() - t0
            (out_path / "lhs_stdout.log").write_text(proc.stdout or "")
            (out_path / "lhs_stderr.log").write_text(proc.stderr or "")
            rec["returncode"] = proc.returncode
            rec["wall_s"] = round(dt, 2)
            ts_csv = out_path / "data/spe11b_time_series.csv"
            if proc.returncode == 0 and ts_csv.exists():
                rec["status"] = "ok"
                with ts_csv.open(newline="") as f:
                    last = list(csv.DictReader(f))[-1]
                rec["seal_tot_kg"] = last.get(" sealTot [kg]", last.get("sealTot [kg]", ""))
                rec["bound_tot_kg"] = last.get(" boundTot [kg]", last.get("boundTot [kg]", ""))
            else:
                rec["status"] = "failed"
        rows.append(rec)

    with manifest_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    ok_n = sum(1 for r in rows if r["status"] == "ok")
    fail_n = sum(1 for r in rows if r["status"] == "failed")
    print(f"Manifest updated: {manifest_path} (total={len(rows)}, ok={ok_n}, failed={fail_n})")


if __name__ == "__main__":
    main()
