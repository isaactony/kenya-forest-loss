-- Table 7: the ten counties with the largest gains and the eight with losses, as printed.
select
    county_code,
    county_name,
    max(page) as page,
    max(line) as line,
    max(value) filter (where position = 1) as area_2019_ha,
    max(value) filter (where position = 2) as area_2024_ha,
    max(value) filter (where position = 3) as net_change_ha,
    max(value) filter (where position = 4)::int as rank_by_change
from {{ ref('stg_knbs__table_rows') }}
where table_no = '7' and county_code is not null
group by 1, 2
