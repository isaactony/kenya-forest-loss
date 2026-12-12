-- One row per county: what KNBS reports for 2019-2024 next to what the satellite record shows for the
-- same five years (loss in 2020 to 2024), at Kenya's 15% canopy definition and GFW's 30%.
with sat as (
    select
        county_code,
        max(extent_2000_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }}) as tree_cover_2000_ha_15,
        max(extent_2000_ha) filter (where canopy_threshold_pct = {{ var('gfw_canopy_pct') }}) as tree_cover_2000_ha_30,
        sum(loss_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }}
                             and year between {{ var('accounts_first_year') }} + 1 and {{ var('accounts_last_year') }}) as loss_2020_2024_ha_15,
        sum(loss_ha) filter (where canopy_threshold_pct = {{ var('gfw_canopy_pct') }}
                             and year between {{ var('accounts_first_year') }} + 1 and {{ var('accounts_last_year') }}) as loss_2020_2024_ha_30,
        sum(loss_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }}) as loss_2001_2024_ha_15,
        sum(loss_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }} and year between 2001 and 2012) as loss_2001_2012_ha_15,
        sum(loss_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }} and year between 2013 and 2024) as loss_2013_2024_ha_15
    from {{ ref('int_satellite_county_loss') }}
    group by 1
)
select
    f.county_code,
    f.county_name,
    b.area_ha as county_area_ha,
    p.population_2019,
    f.area_2019_ha as knbs_area_2019_ha,
    f.area_2024_ha as knbs_area_2024_ha,
    f.area_2024_ha - f.area_2019_ha as knbs_net_change_ha,
    f.afforestation_ha as knbs_afforestation_ha,
    f.deforestation_ha as knbs_deforestation_ha,
    c.cover_share as knbs_cover_share_2024,
    s.tree_cover_2000_ha_15,
    s.tree_cover_2000_ha_30,
    s.loss_2020_2024_ha_15,
    s.loss_2020_2024_ha_30,
    s.loss_2001_2024_ha_15,
    s.loss_2001_2012_ha_15,
    s.loss_2013_2024_ha_15,
    f.deforestation_ha / nullif(s.loss_2020_2024_ha_15, 0) as knbs_to_satellite_loss_ratio,
    s.loss_2020_2024_ha_15 / nullif(s.tree_cover_2000_ha_15, 0) as satellite_loss_share_2020_2024,
    case
        when f.deforestation_ha = 0 and s.loss_2020_2024_ha_15 >= 100 then 'KNBS records none, satellites see loss'
        when f.deforestation_ha >= 2 * s.loss_2020_2024_ha_15 then 'KNBS at least twice the satellite loss'
        when s.loss_2020_2024_ha_15 >= 2 * f.deforestation_ha then 'Satellite loss at least twice KNBS'
        else 'Within a factor of two'
    end as agreement,
    f.page as knbs_page,
    f.line as knbs_line
from {{ ref('stg_knbs__county_flows') }} f
join {{ ref('stg_knbs__county_cover_2024') }} c using (county_code)
join {{ ref('stg_boundaries__counties') }} b using (county_code)
left join {{ ref('stg_knbs__population') }} p using (county_code)
left join sat s using (county_code)
