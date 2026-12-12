-- Table 9: each county's forest area in 2019, the afforestation and deforestation over 2019-2024 and the
-- area in 2024.
select
    county_code,
    county_name,
    max(page) as page,
    max(line) as line,
    max(value) filter (where position = 1) as area_2019_ha,
    max(value) filter (where position = 2) as afforestation_ha,
    max(value) filter (where position = 3) as deforestation_ha,
    max(value) filter (where position = 4) as area_2024_ha
from {{ ref('stg_knbs__table_rows') }}
where table_no = '9' and county_code is not null
group by 1, 2
