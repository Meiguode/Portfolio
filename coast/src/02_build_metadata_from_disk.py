import argparse
import pickle
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

FNAME_RE = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2})_(?P<sat>[A-Z0-9]+)_(?P<tile>[^_]+)_.*_ms\.tif$"
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild CoastSat metadata.pkl from existing ms GeoTIFFs.")
    parser.add_argument(
        "--site-dir",
        type=Path,
        default=ROOT / "data/raw/coastal/IBENO_25KM",
    )
    parser.add_argument("--sats", nargs="+", default=["L5", "L7", "L8", "L9", "S2"])
    args = parser.parse_args()

    metadata = {}
    for sat in args.sats:
        ms_dir = args.site_dir / sat / "ms"
        if not ms_dir.exists():
            continue

        records = []
        for tif in sorted(ms_dir.glob("*_ms.tif")):
            m = FNAME_RE.match(tif.name)
            if not m:
                continue
            dt_str = m.group("date")
            iso_date = f"{dt_str[:10]}T{dt_str[11:].replace('-', ':')}+00:00"
            records.append((iso_date, tif.name, m.group("tile")))

        records.sort(key=lambda r: r[0])
        n = len(records)
        metadata[sat] = {
            "filenames": [r[1] for r in records],
            "dates": [r[0] for r in records],
            "tilename": [r[2] for r in records],
            "epsg": [32632] * n,
            "acc_georef": [0.0] * n,
            "im_quality": ["good"] * n,
        }
        print(f"{sat}: indexed {n} scenes (latest: {records[-1][0] if n else 'none'})")

    out_pkl = args.site_dir / f"{args.site_dir.name}_metadata.pkl"
    with out_pkl.open("wb") as f:
        pickle.dump(metadata, f)
    print("Wrote", out_pkl)


if __name__ == "__main__":
    main()
