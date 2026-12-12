-- My own county aggregation of the Hansen rasters against Global Forest Watch's published county figures for
-- the same data. They use different county boundaries (OCHA here, GADM 4.1 there), so they will not match to
-- the hectare. Large gaps would mean a bug in the raster pipeline.
with thresholds as (select unnest(array[0, 10, 15, 20, 25, 30, 50, 75]) as canopy_threshold_pct),
mine as (
    select t.canopy_threshold_pct, h.county_code,
           sum(h.hectares) as extent_2000_ha,
           sum(h.hectares) filter (where h.loss_year between 2001 and 2024) as loss_2001_2024_ha,
           sum(h.hectares) filter (where h.loss_year between {{ var('accounts_first_year') }} + 1 and {{ var('accounts_last_year') }}) as loss_2020_2024_ha
    from thresholds t
    join {{ ref('stg_hansen__county_tree_cover') }} h on h.canopy_class_pct >= t.canopy_threshold_pct
    group by 1, 2
),
gfw as (
    select canopy_threshold_pct, county_code, max(extent_2000_ha) as extent_2000_ha, max(county_area_ha) as county_area_ha,
           sum(loss_ha) as loss_2001_2024_ha,
           sum(loss_ha) filter (where year between {{ var('accounts_first_year') }} + 1 and {{ var('accounts_last_year') }}) as loss_2020_2024_ha
    from {{ ref('stg_gfw__county_loss') }}
    group by 1, 2
)
select
    g.canopy_threshold_pct,
    g.county_code,
    c.county_name,
    m.extent_2000_ha as my_extent_2000_ha,
    g.extent_2000_ha as gfw_extent_2000_ha,
    m.loss_2001_2024_ha as my_loss_2001_2024_ha,
    g.loss_2001_2024_ha as gfw_loss_2001_2024_ha,
    m.loss_2020_2024_ha as my_loss_2020_2024_ha,
    g.loss_2020_2024_ha as gfw_loss_2020_2024_ha,
    m.extent_2000_ha / nullif(g.extent_2000_ha, 0) - 1 as extent_difference,
    m.loss_2001_2024_ha / nullif(g.loss_2001_2024_ha, 0) - 1 as loss_difference
from gfw g
join {{ ref('counties') }} c using (county_code)
left join mine m using (canopy_threshold_pct, county_code)
