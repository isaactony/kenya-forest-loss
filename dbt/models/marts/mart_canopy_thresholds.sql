-- How much tree cover and loss there is depending on the canopy density that counts as forest, for
-- Kenya as a whole, next to KNBS's forest area and deforestation for comparison.
select
    g.canopy_threshold_pct,
    sum(g.extent_2000_ha) / count(distinct g.year) as tree_cover_2000_ha,
    sum(g.loss_ha) filter (where g.year between {{ var('accounts_first_year') }} + 1 and {{ var('accounts_last_year') }}) as loss_2020_2024_ha,
    sum(g.loss_ha) as loss_2001_2024_ha,
    (select sum(area_2019_ha) from {{ ref('stg_knbs__county_flows') }}) as knbs_forest_2019_ha,
    (select sum(deforestation_ha) from {{ ref('stg_knbs__county_flows') }}) as knbs_deforestation_2019_2024_ha
from {{ ref('stg_gfw__county_loss') }} g
group by 1
