-- Global Forest Watch's own county figures, unpivoted: extent in 2000 and 2010 and loss in each year,
-- for each canopy threshold. GFW's thresholds are "greater than", so 15 means canopy above 15%.
with counties as (
    select county_code, regexp_replace(lower(county_name), '[^a-z]', '', 'g') as name_key from {{ ref('counties') }}
),
src as (
    select g.*, c.county_code
    from {{ source('raw', 'gfw_county_loss') }} g
    left join counties c on c.name_key = regexp_replace(lower(g.subnational1), '[^a-z]', '', 'g')
)
select
    county_code,
    subnational1 as gfw_name,
    threshold::int as canopy_threshold_pct,
    area_ha::numeric as county_area_ha,
    extent_2000_ha::numeric as extent_2000_ha,
    extent_2010_ha::numeric as extent_2010_ha,
    y.year,
    y.loss_ha
from src
cross join lateral (
    select substr(key, 12)::int as year, value::numeric as loss_ha
    from jsonb_each_text(to_jsonb(src)) as kv(key, value)
    where key like 'tc_loss_ha_%'
) y
