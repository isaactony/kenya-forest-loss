-- GFW publishes Kenya and its counties in separate sheets. After unpivoting, the counties should add up to the
-- country for every threshold and year, within 0.5% (GFW's county boundaries leave out a sliver of Kenya).
with counties as (
    select canopy_threshold_pct, year, sum(loss_ha) as loss_ha from {{ ref('stg_gfw__county_loss') }} group by 1, 2
),
country as (
    select c.threshold::int as canopy_threshold_pct, substr(kv.key, 12)::int as year, kv.value::numeric as loss_ha
    from {{ source('raw', 'gfw_country_loss') }} c
    cross join lateral jsonb_each_text(to_jsonb(c)) as kv(key, value)
    where kv.key like 'tc_loss_ha_%'
)
select * from counties join country k using (canopy_threshold_pct, year)
where abs(counties.loss_ha - k.loss_ha) > greatest(0.005 * k.loss_ha, 5)
