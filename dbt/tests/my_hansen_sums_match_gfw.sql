-- My own aggregation of the Hansen rasters should match Global Forest Watch's county figures for the same
-- data. Boundaries differ (OCHA here, GADM 4.1 there), so the test is on Kenya as a whole, within 2%.
select canopy_threshold_pct,
       sum(my_extent_2000_ha) / sum(gfw_extent_2000_ha) - 1 as extent_difference,
       sum(my_loss_2001_2024_ha) / sum(gfw_loss_2001_2024_ha) - 1 as loss_difference
from {{ ref('mart_hansen_vs_gfw') }}
where canopy_threshold_pct > 0
group by 1
having abs(sum(my_extent_2000_ha) / sum(gfw_extent_2000_ha) - 1) > 0.02
    or abs(sum(my_loss_2001_2024_ha) / sum(gfw_loss_2001_2024_ha) - 1) > 0.02
