-- County figures that appear more than once in table 9. Independent measurements almost never repeat to
-- the hectare. Sample-based estimates do, because each sample point stands for a fixed area.
with v as (
    select county_name, 'Area in 2019' as measure, area_2019_ha as hectares, page, line from {{ ref('stg_knbs__county_flows') }}
    union all select county_name, 'Afforestation', afforestation_ha, page, line from {{ ref('stg_knbs__county_flows') }}
    union all select county_name, 'Deforestation', deforestation_ha, page, line from {{ ref('stg_knbs__county_flows') }}
    -- A county whose area did not change prints the same number twice, which is not a repeat.
    union all select county_name, 'Area in 2024', area_2024_ha, page, line from {{ ref('stg_knbs__county_flows') }}
        where area_2024_ha <> area_2019_ha
)
select
    hectares,
    count(*) as times_printed,
    string_agg(county_name || ' (' || lower(measure) || ')', ', ' order by county_name) as printed_for,
    min(page) as first_page
from v
where hectares > 0
group by hectares
having count(*) > 1
