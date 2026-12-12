"""Sum the Hansen tree cover and loss pixels for each county.

Usage: python -I ingest/aggregate_hansen.py data/raw/hansen data/raw/hdx/ken_admin_boundaries.geojson.zip data/raw/hansen/county_tree_cover.csv

For every 30 m pixel in Kenya this works out which county it is in, how dense its tree canopy was in 2000
and the year it lost tree cover (0 if it never did), and adds up hectares for each combination. Pixel
area comes from the ellipsoid at the pixel's latitude, since a 0.00025 degree cell shrinks away from the
equator. The output is about 4,000 rows, small enough to load and model in Postgres.
"""
import csv
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window

VERSION = "GFC-2024-v1.12"
TILES = ["10N_030E", "10N_040E", "00N_030E", "00N_040E"]
# Canopy density in 2000, as lower bounds in percent. 10 and 15 matter because Kenya's forest
# definition uses 15% canopy and FAO's uses 10%, while Global Forest Watch's default is 30%.
# Canopy classes match Global Forest Watch's thresholds, which mean "more than": class 15 holds pixels with
# 16% to 20% canopy. Class 0 holds 0% to 10%.
CANOPY_BINS = [0, 10, 15, 20, 25, 30, 50, 75]
AUTHALIC_RADIUS_M = 6_371_007.2
CHUNK_ROWS = 1024
YEARS = 25  # lossyear 0 (no loss) and 1..24 for 2001..2024


def row_areas_ha(transform, row_start, n_rows):
    """Area in hectares of one pixel in each row, from the band of latitude it covers."""
    deg = np.pi / 180
    tops = transform.f + transform.e * np.arange(row_start, row_start + n_rows)
    bottoms = tops + transform.e
    area_m2 = AUTHALIC_RADIUS_M ** 2 * (transform.a * deg) * np.abs(np.sin(tops * deg) - np.sin(bottoms * deg))
    return area_m2 / 10_000


def main(hansen_dir, boundaries, out):
    counties = gpd.read_file(boundaries)
    # OCHA's file also has the Ilemi Triangle (pcode XIT), which is not a county.
    counties = counties[counties["adm1_pcode"].str.match(r"^KEN\.\d{3}$")].copy()
    counties["county_code"] = counties["adm1_pcode"].str[-3:].astype(int)
    counties = counties.to_crs(4326)
    shapes = list(zip(counties.geometry, counties.county_code))

    n_bins = len(CANOPY_BINS)
    totals = np.zeros((48, n_bins, YEARS), dtype=np.float64)
    pixels = np.zeros((48, n_bins, YEARS), dtype=np.int64)
    for tile in TILES:
        cover_path = Path(hansen_dir) / f"{VERSION}_treecover2000_{tile}_kenya.tif"
        loss_path = Path(hansen_dir) / f"{VERSION}_lossyear_{tile}_kenya.tif"
        with rasterio.open(cover_path) as cover, rasterio.open(loss_path) as loss:
            assert cover.transform == loss.transform and cover.shape == loss.shape
            for row in range(0, cover.height, CHUNK_ROWS):
                win = Window(0, row, cover.width, min(CHUNK_ROWS, cover.height - row))
                county = rasterize(shapes, out_shape=(int(win.height), int(win.width)),
                                   transform=cover.window_transform(win), fill=0, dtype="uint8")
                if not county.any():
                    continue
                canopy = np.digitize(cover.read(1, window=win), CANOPY_BINS[1:], right=True).astype(np.int32)
                year = loss.read(1, window=win).astype(np.int32)
                key = (county.astype(np.int32) * n_bins + canopy) * YEARS + year
                weights = np.repeat(row_areas_ha(cover.transform, row, int(win.height))[:, None], int(win.width), axis=1)
                inside = county > 0
                totals += np.bincount(key[inside], weights=weights[inside], minlength=totals.size).reshape(totals.shape)
                pixels += np.bincount(key[inside], minlength=pixels.size).reshape(pixels.shape)
        print("done", tile)

    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["county_code", "canopy_2000_over_pct", "loss_year", "hectares", "pixels"])
        for c in range(1, 48):
            for b in range(n_bins):
                for y in range(YEARS):
                    if pixels[c, b, y]:
                        w.writerow([c, CANOPY_BINS[b], 2000 + y if y else "", f"{totals[c, b, y]:.4f}", pixels[c, b, y]])
    print("total hectares", round(totals.sum()), "in", int(pixels.sum()), "pixels")


if __name__ == "__main__":
    main(*sys.argv[1:4])
