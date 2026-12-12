-- Hansen Global Forest Change pixels summed by county, from my own aggregation of the rasters
-- (ingest/aggregate_hansen.py): canopy class in 2000 and the year the pixel lost tree cover, null if it never
-- did. A pixel in class 15 had more than 15% canopy and no more than the next class boundary.
select
    county_code::int as county_code,
    canopy_2000_over_pct::int as canopy_class_pct,
    nullif(loss_year, '')::int as loss_year,
    hectares::numeric as hectares,
    pixels::bigint as pixels
from {{ source('raw', 'hansen_county_tree_cover') }}
