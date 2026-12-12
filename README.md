# Kenya's forest accounts against the satellite record

The county and national tables from KNBS's *Kenya Natural Capital Accounts for Forests* (October 2026), extracted
from the PDF, checked against each other and compared with Hansen/UMD satellite tree cover loss for 2020 to 2024.

Write-up: https://isaactony.github.io/projects/kenya-forest-loss/

## Sources

| Data | Source | Licence |
| --- | --- | --- |
| Kenya Natural Capital Accounts for Forests 2024, tables 4 to 9 (PDF, 78 pages) | KNBS | KNBS terms |
| Global Forest Change 2000 to 2024 v1.12, `treecover2000` and `lossyear`, Kenya's rows of four 10° tiles | Hansen et al., University of Maryland | CC BY 4.0 |
| Kenya country statistics, 2024 edition (tree cover and loss by county and canopy threshold) | Global Forest Watch | CC BY 4.0 |
| County boundaries | OCHA COD-AB via HDX | CC BY-IGO |
| Population by county, 2019 census | KNBS via OCHA COD-PS on HDX | CC BY-IGO |

The files are not in this repository. `data/raw/SHA256SUMS` lists the exact versions used.

## How it fits together

- `ingest/extract_knbs.py` runs `pdftotext -layout` on the report, finds tables 4 to 9 by their captions and writes
  every row with its page, line, label and printed values.
- `ingest/fetch_hansen.py` reads only Kenya's rows from the four global Hansen tiles over HTTP range requests and
  writes them as compressed GeoTIFFs.
- `ingest/aggregate_hansen.py` sums those rasters over OCHA's county polygons by canopy class and loss year, with
  each pixel weighted by its area on the ground. About 757 million pixels in 35 seconds.
- `ingest/load_raw.py` loads every source into a `raw` schema and records each file's SHA-256 so unchanged files
  are skipped.
- `dbt/` builds everything else in Postgres 16 with PostGIS 3.7:
  - staging models turn the PDF rows into typed values, reading `-` as zero and brackets as negatives, and unpivot
    the Global Forest Watch sheets
  - `mart_knbs_checks` has one row for each of 313 arithmetic checks between rows, columns and tables, with the
    page, the value worked out, the value printed and the reason for any known failure
  - `mart_knbs_repeated_values` lists figures printed for more than one county
  - `mart_county_forest`, `mart_national_yearly`, `mart_loss_yearly` and `mart_canopy_thresholds` put the KNBS
    figures beside the satellite record
  - `mart_hansen_vs_gfw` compares my raster sums with Global Forest Watch's published county figures
- Tests fail the build if a KNBS check fails without an explanation, if GFW's counties don't add up to its national
  figures, or if my raster sums drift more than 2% from GFW's.
- `metabase/` defines three dashboards as YAML and deploys them through the Metabase API.
- `analysis/charts.py` draws the article's charts and `analysis/export_csv.py` writes its download files.

## Running it

```bash
docker compose up -d
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -I ingest/extract_knbs.py data/raw/knbs/forest_accounts_2024.pdf data/raw/knbs/tables.csv
.venv/bin/python -I ingest/fetch_hansen.py data/raw/hansen
.venv/bin/python -I ingest/aggregate_hansen.py data/raw/hansen 'zip://data/raw/hdx/ken_admin_boundaries.geojson.zip!ken_admin1.geojson' data/raw/hansen/county_tree_cover.csv
.venv/bin/python -I ingest/load_raw.py data/raw
set -a && . ./.env && set +a && (cd dbt && ../.venv/bin/dbt build --profiles-dir .)
.venv/bin/python -I metabase/connect.py
.venv/bin/python -I metabase/deploy.py --prune
.venv/bin/python -I analysis/charts.py docs/charts
```

The source files go in `data/raw/` under the names in `SHA256SUMS`.
`.env` needs `WAREHOUSE_PASSWORD`, `METABASE_READER_PASSWORD`, `MB_URL` and `MB_API_KEY`.
