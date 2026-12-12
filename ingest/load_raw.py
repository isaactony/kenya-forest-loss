"""Load the downloaded source files into the warehouse's raw schema, as delivered.

Usage: python -I ingest/load_raw.py data/raw

Every value is stored as text so a malformed value can never stop a load. The KNBS tables arrive as the rows
extract_knbs.py pulled from the report, and the satellite data as the per-county sums from aggregate_hansen.py.
Boundaries are stored as WKT. Each source's SHA-256 goes into raw._loads, and an unchanged source is skipped. For a folder the
hash covers every file in it, in name order.
"""
import csv
import hashlib
import io
import os
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import openpyxl
import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def connect():
    return psycopg.connect(
        host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
        dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
        password=os.environ["WAREHOUSE_PASSWORD"],
    )


def sha256(paths):
    h = hashlib.sha256()
    for path in paths:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def copy_rows(cur, table, columns, rows):
    """Replace a raw table's contents with rows of text values."""
    cols = ", ".join(f'"{c}"' for c in columns)
    cur.execute(f"drop table if exists raw.{table}")
    cur.execute(f"create table raw.{table} ({', '.join(f'{chr(34)}{c}{chr(34)} text' for c in columns)})")
    n = 0
    with cur.copy(f"copy raw.{table} ({cols}) from stdin") as cp:
        for r in rows:
            cp.write_row([None if v is None or v == "" else str(v) for v in r])
            n += 1
    return n


def csv_file(path):
    f = open(path, newline="", encoding="utf-8-sig")
    reader = csv.reader(f)
    header = [h.strip().lower().replace(" ", "_") or f"column_{i}" for i, h in enumerate(next(reader), 1)]
    return header, reader


def boundaries(path):
    with zipfile.ZipFile(path) as z:
        g = gpd.read_file(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("admin1.geojson")))))
    return ["pcode", "name", "source_code", "geometry_wkt"], (
        (r["adm1_pcode"], r["adm1_name"], r["adm1_srcid"], r.geometry.wkt) for _, r in g.iterrows())


def xlsx_sheet(sheet):
    """One sheet of an Excel file, header row as column names, every cell as text."""
    def reader(path):
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[sheet]
        rows = ws.iter_rows(values_only=True)
        header = [str(h).strip().lower().replace("-", "_") for h in next(rows)]
        return header, (r for r in rows if any(v is not None for v in r))
    return reader


SOURCES = [
    ("knbs/tables.csv", "knbs_forest_tables", csv_file, None),
    ("hansen/county_tree_cover.csv", "hansen_county_tree_cover", csv_file, None),
    ("gfw/KEN_country_stats_2024.xlsx", "gfw_country_loss", xlsx_sheet("Country tree cover loss"), None),
    ("gfw/KEN_country_stats_2024.xlsx", "gfw_county_loss", xlsx_sheet("Subnational 1 tree cover loss"), None),
    ("hdx/ken_admin_boundaries.geojson.zip", "admin_boundaries", boundaries, None),
    ("hdx/ken_admpop_adm1_2019.csv", "knbs_population", csv_file, None),
]


def main(raw_dir):
    raw_dir = Path(raw_dir)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("create table if not exists raw._loads (source text, table_name text, sha256 text, bytes bigint,"
                    " file_count int, row_count bigint, loaded_at timestamptz default now(), primary key (source, table_name))")
        for source, table, reader, lister in SOURCES:
            path = raw_dir / source
            files = lister(path) if lister else [path] if path.exists() else []
            if not files:
                print(f"skip  {source}: not downloaded")
                continue
            digest = sha256(files)
            cur.execute("select sha256 from raw._loads where source = %s and table_name = %s", (source, table))
            if (row := cur.fetchone()) and row[0] == digest:
                print(f"same  {source} -> raw.{table}")
                continue
            columns, rows = reader(path)
            n = copy_rows(cur, table, columns, rows)
            cur.execute("insert into raw._loads (source, table_name, sha256, bytes, file_count, row_count)"
                        " values (%s, %s, %s, %s, %s, %s) on conflict (source, table_name) do update set"
                        " sha256 = excluded.sha256, bytes = excluded.bytes, file_count = excluded.file_count,"
                        " row_count = excluded.row_count, loaded_at = now()",
                        (source, table, digest, sum(f.stat().st_size for f in files), len(files), n))
            conn.commit()
            print(f"load  {source} -> raw.{table}: {n:,} rows from {len(files)} file(s)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "raw")
