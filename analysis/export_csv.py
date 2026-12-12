"""Export the article's download files from the marts. Usage: python -I analysis/export_csv.py <out dir>"""
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

EXPORTS = {
    "county_forest": """select county_code, county_name, round(county_area_ha) as county_area_ha, knbs_area_2019_ha, knbs_area_2024_ha,
        knbs_net_change_ha, knbs_afforestation_ha, knbs_deforestation_ha, knbs_cover_share_2024,
        round(tree_cover_2000_ha_15) as tree_cover_2000_ha_15, round(tree_cover_2000_ha_30) as tree_cover_2000_ha_30,
        round(loss_2020_2024_ha_15) as satellite_loss_2020_2024_ha_15, round(loss_2020_2024_ha_30) as satellite_loss_2020_2024_ha_30,
        round(loss_2001_2024_ha_15) as satellite_loss_2001_2024_ha_15,
        round(knbs_to_satellite_loss_ratio::numeric, 2) as knbs_to_satellite_loss_ratio, agreement, knbs_page
        from marts.mart_county_forest order by county_code""",
    "national_yearly": """select year, round(satellite_loss_ha_15) as satellite_loss_ha_15, round(satellite_loss_ha_30) as satellite_loss_ha_30,
        knbs_deforestation_ha, knbs_afforestation_ha, knbs_forest_area_ha, knbs_is_projection
        from marts.mart_national_yearly order by year""",
    "county_loss_yearly": """select county_code, county_name, canopy_threshold_pct, year, round(loss_ha) as loss_ha,
        round(extent_2000_ha) as tree_cover_2000_ha, round(loss_share_of_2000_cover::numeric, 5) as loss_share_of_2000_cover
        from marts.mart_loss_yearly order by county_code, canopy_threshold_pct, year""",
    "canopy_thresholds": """select canopy_threshold_pct, round(tree_cover_2000_ha) as tree_cover_2000_ha, round(loss_2020_2024_ha) as loss_2020_2024_ha,
        round(loss_2001_2024_ha) as loss_2001_2024_ha from marts.mart_canopy_thresholds order by 1""",
    "knbs_checks": """select check_name, table_no, page, subject, expected, printed, difference, passed, explanation
        from marts.mart_knbs_checks order by table_no, check_name, subject""",
    "knbs_repeated_values": "select * from marts.mart_knbs_repeated_values order by times_printed desc, hectares",
    "knbs_tables": """select table_no, page, line, label, label_context, position, printed_value, value, is_percent, county_code
        from staging.stg_knbs__table_rows order by table_no, line, position""",
}


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"], dbname=os.environ["WAREHOUSE_DB"],
                         user=os.environ["WAREHOUSE_USER"], password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        for name, sql in EXPORTS.items():
            with conn.cursor() as cur, open(out / f"{name}.csv", "wb") as f:
                with cur.copy(f"copy ({sql}) to stdout with csv header") as copy:
                    for chunk in copy:
                        f.write(chunk)
            print(name, sum(1 for _ in open(out / f"{name}.csv")) - 1, "rows", (out / f"{name}.csv").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
