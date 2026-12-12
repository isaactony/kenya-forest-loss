"""Fetch the Kenya window of the Hansen Global Forest Change tiles.

Usage: python -I ingest/fetch_hansen.py data/raw/hansen

The tiles are 10 by 10 degrees at 0.00025 degrees (about 30 m) and stored one row per strip, so reading a
window over HTTP only fetches the rows that cross Kenya. Each layer is cropped to Kenya's bounding box and
written as a local GeoTIFF, which makes the run reproducible from the files listed in SHA256SUMS.
"""
import sys
import time
from pathlib import Path

import rasterio
from rasterio.windows import from_bounds

VERSION = "GFC-2024-v1.12"
BASE = f"https://storage.googleapis.com/earthenginepartners-hansen/{VERSION}/Hansen_{VERSION}"
LAYERS = ["treecover2000", "lossyear"]
TILES = ["10N_030E", "10N_040E", "00N_030E", "00N_040E"]
KENYA = (33.85, -4.75, 41.95, 5.05)  # west, south, east, north, with a small margin


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    env = rasterio.Env(GDAL_HTTP_MULTIRANGE="YES", CPL_VSIL_CURL_CHUNK_SIZE=4_000_000, GDAL_HTTP_MAX_RETRY=5,
                       GDAL_HTTP_RETRY_DELAY=3, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")
    with env:
        for tile in TILES:
            for layer in LAYERS:
                target = out / f"{VERSION}_{layer}_{tile}_kenya.tif"
                if target.exists():
                    print("have", target.name)
                    continue
                t0 = time.time()
                with rasterio.open(f"/vsicurl/{BASE}_{layer}_{tile}.tif") as src:
                    b = src.bounds
                    w, s, e, n = max(KENYA[0], b.left), max(KENYA[1], b.bottom), min(KENYA[2], b.right), min(KENYA[3], b.top)
                    win = from_bounds(w, s, e, n, src.transform).round_offsets().round_lengths()
                    data = src.read(1, window=win)
                    profile = src.profile | {"width": win.width, "height": win.height,
                                             "transform": src.window_transform(win), "compress": "deflate",
                                             "predictor": 2, "tiled": True, "blockxsize": 512, "blockysize": 512}
                tmp = target.with_suffix(".part")
                with rasterio.open(tmp, "w", **profile) as dst:
                    dst.write(data, 1)
                tmp.rename(target)
                print(f"{target.name}: {win.width} x {win.height} in {time.time() - t0:.0f}s, "
                      f"{target.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
