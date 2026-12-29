import argparse
from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from osgeo import gdal
from shapely.geometry import LineString

AOI_PATH = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_aoi.geojson")
SITE_DIR = Path("/home/dollars/portfolio/data/raw/coastal/IBENO_25KM")
OUT_GEOJSON = Path("/home/dollars/portfolio/data/processed/coastal/ibeno_ref_shoreline.geojson")


def read_stretched(tif_path: Path, false_color: bool = False):
    ds = gdal.Open(str(tif_path))
    if ds is None:
        return None
    gt = ds.GetGeoTransform()
    n_bands = ds.RasterCount
    if false_color and n_bands >= 5:
        idxs = [5, 4, 3]  # SWIR1 / NIR / Red-ish contrast if present
    else:
        idxs = [1, 2, 3] if n_bands >= 3 else [1] * 3

    bands = [ds.GetRasterBand(min(i, n_bands)).ReadAsArray().astype(np.float32) for i in idxs]
    stack = np.dstack(bands)
    valid = np.any(stack > 0, axis=-1)
    if not np.any(valid):
        return None

    out = np.zeros_like(stack, dtype=np.float32)
    for c in range(3):
        vals = stack[:, :, c][valid]
        lo, hi = np.percentile(vals, (2, 98))
        out[:, :, c] = np.clip((stack[:, :, c] - lo) / max(hi - lo, 1e-6), 0, 1)

    extent = [
        gt[0],
        gt[0] + gt[1] * ds.RasterXSize,
        gt[3] + gt[5] * ds.RasterYSize,
        gt[3],
    ]
    return out, valid, extent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sat", default="S2", choices=["L5", "L7", "L8", "L9", "S2"])
    parser.add_argument("--date", help="YYYY-MM-DD prefix to mosaic matching tiles (e.g. 2024-01-15)")
    parser.add_argument("--tif", type=Path, help="Explicit GeoTIFF path")
    parser.add_argument("--false-color", action="store_true")
    parser.add_argument("--preview-only", action="store_true", help="Save PNG instead of ginput")
    args = parser.parse_args()

    gdal.UseExceptions()
    if args.tif:
        tifs = [args.tif]
    elif args.date:
        tifs = sorted((SITE_DIR / args.sat / "ms").glob(f"{args.date}*_ms.tif"))
    else:
        raise SystemExit("Pass --tif or --date (e.g. --sat S2 --date 2024-01-15)")

    if not tifs:
        raise SystemExit("No matching GeoTIFFs found.")

    aoi = gpd.read_file(AOI_PATH).to_crs(32632)
    fig, ax = plt.subplots(figsize=(14, 6))

    plotted = 0
    for tif in tifs:
        res = read_stretched(tif, false_color=args.false_color)
        if res is None:
            continue
        rgb, valid, extent = res
        rgba = np.dstack([rgb, valid.astype(np.float32)])
        ax.imshow(rgba, extent=extent, origin="upper")
        plotted += 1

    if plotted == 0:
        raise SystemExit("All candidate tiles were empty.")

    aoi.boundary.plot(ax=ax, color="yellow", linewidth=1.5)
    minx, miny, maxx, maxy = aoi.total_bounds
    ax.set_xlim(minx - 1000, maxx + 1000)
    ax.set_ylim(miny - 1000, maxy + 1000)
    ax.set_xlabel("Easting (m, EPSG:32632)")
    ax.set_ylabel("Northing (m, EPSG:32632)")
    ax.set_title("Left-click shoreline W->E | Right-click undo | Middle-click/Enter finish")

    if args.preview_only:
        preview_path = OUT_GEOJSON.with_suffix(".preview.png")
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(preview_path, dpi=180, bbox_inches="tight")
        print("Saved preview:", preview_path)
        return

    pts = plt.ginput(n=-1, timeout=0, mouse_add=1, mouse_pop=3, mouse_stop=2)
    plt.close(fig)
    if len(pts) < 2:
        raise RuntimeError("Need at least 2 points.")

    gdf = gpd.GeoDataFrame(
        [{"id": "ibeno_ref_shoreline", "geometry": LineString(pts)}],
        crs="EPSG:32632",
    ).to_crs("EPSG:4326")
    OUT_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(OUT_GEOJSON, driver="GeoJSON")
    print(f"Saved {len(pts)} vertices -> {OUT_GEOJSON}")


if __name__ == "__main__":
    main()
