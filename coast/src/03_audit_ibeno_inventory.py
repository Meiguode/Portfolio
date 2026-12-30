import re
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
from osgeo import gdal

SITE_DIR = ROOT / "data/raw/coastal/IBENO_25KM"
META_RE = re.compile(r"^(filename|epsg|acc_georef|image_quality|im_quality)\s+(.+)$")


def parse_meta_txt(path: Path) -> dict:
    info = {}
    for line in path.read_text(errors="ignore").splitlines():
        m = META_RE.match(line.strip())
        if m:
            info[m.group(1)] = m.group(2).strip()
    return info


def main() -> None:
    gdal.UseExceptions()
    for sat in ["L5", "L7", "L8", "L9", "S2"]:
        sat_dir = SITE_DIR / sat
        ms_files = sorted((sat_dir / "ms").glob("*.tif")) if (sat_dir / "ms").exists() else []
        dup_files = [p.name for p in ms_files if "_dup" in p.stem]
        primary_files = [p for p in ms_files if "_dup" not in p.stem]

        meta_files = sorted((sat_dir / "meta").glob("*.txt")) if (sat_dir / "meta").exists() else []
        epsgs, quals, tiles = Counter(), Counter(), Counter()
        for mf in meta_files[:200]:
            info = parse_meta_txt(mf)
            if "epsg" in info:
                epsgs[info["epsg"]] += 1
            q = info.get("image_quality") or info.get("im_quality")
            if q:
                quals[q] += 1
            parts = mf.stem.split("_")
            if len(parts) >= 3:
                tiles[parts[2]] += 1

        dates = sorted(p.name[:19] for p in primary_files)
        dup_bases = {n.split("_ms_dup")[0] for n in dup_files}
        primary_bases = {p.name.split("_ms.tif")[0] for p in primary_files}
        orphan_dups = sorted(dup_bases - primary_bases)

        print(f"=== {sat} ===")
        print(f"  primary_ms: {len(primary_files)} | dup_ms: {len(dup_files)} | orphan_dups: {len(orphan_dups)}")
        print(f"  date_range: {dates[0] if dates else 'none'} -> {dates[-1] if dates else 'none'}")
        print(f"  meta_txt_sampled: {min(len(meta_files), 200)}/{len(meta_files)} | tiles: {dict(tiles)}")
        print(f"  epsg_sampled: {dict(epsgs)} | quality_sampled: {dict(quals)}")


if __name__ == "__main__":
    main()
