-- Table 6: forest area in 2024, its rank, forest as a share of county area and that rank.
select
    county_code,
    county_name,
    max(page) as page,
    max(line) as line,
    max(value) filter (where position = 1) as area_2024_ha,
    max(value) filter (where position = 2)::int as rank_by_area,
    max(value) filter (where position = 3) / 100 as cover_share,
    max(value) filter (where position = 4)::int as rank_by_share
from {{ ref('stg_knbs__table_rows') }}
where table_no = '6' and county_code is not null
group by 1, 2
