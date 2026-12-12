-- Kenya as a whole, one row per year from 2001: satellite loss at 15% and 30% canopy and, for the years
-- the accounts cover, KNBS's deforestation, afforestation and forest area.
with sat as (
    select year,
           sum(loss_ha) filter (where canopy_threshold_pct = {{ var('kenya_canopy_pct') }}) as satellite_loss_ha_15,
           sum(loss_ha) filter (where canopy_threshold_pct = {{ var('gfw_canopy_pct') }}) as satellite_loss_ha_30
    from {{ ref('int_satellite_county_loss') }}
    group by 1
),
knbs as (
    select year,
           max(value) filter (where table_no = '8' and measure = 'Deforestation') as knbs_deforestation_ha,
           max(value) filter (where table_no = '8' and measure = 'Afforestation') as knbs_afforestation_ha,
           max(value) filter (where table_no = '4' and measure = 'Total Forest') as knbs_forest_area_ha
    from {{ ref('stg_knbs__national') }}
    group by 1
)
select
    coalesce(s.year, k.year) as year,
    s.satellite_loss_ha_15,
    s.satellite_loss_ha_30,
    k.knbs_deforestation_ha,
    k.knbs_afforestation_ha,
    k.knbs_forest_area_ha,
    -- KNBS projected 2024 with a linear forecast from the 2015-2023 survey years.
    coalesce(s.year, k.year) = {{ var('accounts_last_year') }} as knbs_is_projection
from sat s
full join knbs k using (year)
-- The opening stock row of table 8 reaches one year past the accounts, which is not a year of its own.
where coalesce(s.year, k.year) <= {{ var('accounts_last_year') }}
