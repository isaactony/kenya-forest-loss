-- Satellite tree cover loss for each county and year from Global Forest Watch, at Kenya's 15% canopy
-- threshold and GFW's 30%, with the tree cover extent in 2000 at the same thresholds.
select
    county_code,
    canopy_threshold_pct,
    year,
    loss_ha,
    extent_2000_ha,
    county_area_ha
from {{ ref('stg_gfw__county_loss') }}
where canopy_threshold_pct in ({{ var('kenya_canopy_pct') }}, {{ var('gfw_canopy_pct') }})
