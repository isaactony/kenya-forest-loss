-- Satellite tree cover loss for every county and year from 2001, at both canopy thresholds.
select
    l.county_code,
    c.county_name,
    l.canopy_threshold_pct,
    l.year,
    l.loss_ha,
    l.extent_2000_ha,
    l.loss_ha / nullif(l.extent_2000_ha, 0) as loss_share_of_2000_cover
from {{ ref('int_satellite_county_loss') }} l
join {{ ref('counties') }} c using (county_code)
