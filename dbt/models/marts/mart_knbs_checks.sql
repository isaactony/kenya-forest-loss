-- Every arithmetic check that can be made inside the KNBS report, one row per check and county or year,
-- with the page and line of the printed value. A check passes when the difference is within rounding.
with flows as (select * from {{ ref('stg_knbs__county_flows') }}),
cover as (select * from {{ ref('stg_knbs__county_cover_2024') }}),
change as (select * from {{ ref('stg_knbs__county_change') }}),
nat as (select * from {{ ref('stg_knbs__national') }}),
areas as (select county_code, area_ha from {{ ref('stg_boundaries__counties') }}),
totals as (
    select max(value) filter (where position = 1) as area_2019, max(value) filter (where position = 2) as afforestation,
           max(value) filter (where position = 3) as deforestation, max(value) filter (where position = 4) as area_2024,
           max(page) as page, max(line) as line
    from {{ ref('stg_knbs__table_rows') }} where table_no = '9' and label like 'Total%'
),
checks as (
    select 'Table 9: 2019 area + afforestation - deforestation = 2024 area' as check_name, '9' as table_no, page, line,
           county_name as subject, area_2019_ha + afforestation_ha - deforestation_ha as expected, area_2024_ha as printed, 2 as tolerance
    from flows
    union all
    select 'Table 6 and table 9 give the same 2024 area', '6', c.page, c.line, c.county_name, f.area_2024_ha, c.area_2024_ha, 1
    from cover c join flows f using (county_code)
    union all
    select 'Table 7 and table 9 give the same 2019 area', '7', c.page, c.line, c.county_name, f.area_2019_ha, c.area_2019_ha, 1
    from change c join flows f using (county_code)
    union all
    select 'Table 7 net change = 2024 area - 2019 area', '7', page, line, county_name, area_2024_ha - area_2019_ha, net_change_ha, 2
    from change
    union all
    select 'Table 9 counties add up to its total: ' || m.measure, '9', t.page, t.line, 'Kenya', m.summed, m.total, 5
    from totals t cross join lateral (values
        ('2019 area', (select sum(area_2019_ha) from flows), t.area_2019),
        ('afforestation', (select sum(afforestation_ha) from flows), t.afforestation),
        ('deforestation', (select sum(deforestation_ha) from flows), t.deforestation),
        ('2024 area', (select sum(area_2024_ha) from flows), t.area_2024)) as m(measure, summed, total)
    union all
    select 'Table 9 total matches table 4 total forest area in ' || n.year, '4', n.page, n.line, 'Kenya',
           case n.year when 2019 then t.area_2019 else t.area_2024 end, n.value, 1
    from nat n cross join totals t
    where n.table_no = '4' and n.measure = 'Total Forest' and n.year in (2019, 2024)
    union all
    select 'Table 4 canopy classes add up to the total in ' || year, '4', max(page), max(line), 'Kenya',
           sum(value) filter (where measure <> 'Total Forest'), max(value) filter (where measure = 'Total Forest'), 2
    from nat where table_no = '4' and measure in ('Dense Forest', 'Moderate Forest', 'Open Forest', 'Total Forest') group by year
    union all
    select 'Table 5 strata add up to the total in ' || year, '5', max(page), max(line), 'Kenya',
           sum(value) filter (where measure <> 'Grand Total'), max(value) filter (where measure = 'Grand Total'), 3000
    from nat where table_no = '5' group by year
    union all
    select 'Table 5 total matches table 4 in ' || s.year, '5', s.page, s.line, 'Kenya', t.value, s.value, 500
    from nat s join nat t on t.table_no = '4' and t.measure = 'Total Forest' and t.year = s.year
    where s.table_no = '5' and s.measure = 'Grand Total'
    union all
    select 'Table 8 closing stock = table 4 total in ' || c.year, '8', c.page, c.line, 'Kenya', t.value, c.value, 1
    from nat c join nat t on t.table_no = '4' and t.measure = 'Total Forest' and t.year = c.year
    where c.table_no = '8' and c.measure = 'Closing stock'
    union all
    select 'Table 8 previous stock + afforestation - deforestation = closing stock in ' || c.year, '8', c.page, c.line, 'Kenya',
           p.value + a.value - d.value, c.value, 2
    from nat c
    join nat a on a.table_no = '8' and a.measure = 'Afforestation' and a.year = c.year
    join nat d on d.table_no = '8' and d.measure = 'Deforestation' and d.year = c.year
    join nat p on p.table_no = '4' and p.measure = 'Total Forest' and p.year = c.year - 1
    where c.table_no = '8' and c.measure = 'Closing stock'
    union all
    select 'Table 8 flows add up to table 9 totals: ' || lower(a.measure), '8', max(a.page), max(a.line), 'Kenya',
           max(case a.measure when 'Afforestation' then t.afforestation else t.deforestation end), sum(a.value), 2
    from nat a cross join totals t where a.table_no = '8' and a.measure in ('Afforestation', 'Deforestation') group by a.measure
    union all
    select 'Table 4 forest share = total forest / 59,203,788 ha in ' || s.year, '4', s.page, s.line, 'Kenya',
           round(t.value / 59203788, 4), s.value, 0.00006
    from nat s join nat t on t.table_no = '4' and t.measure = 'Total Forest' and t.year = s.year
    where s.table_no = '4' and s.measure = 'Forest cover share'
    union all
    select 'Table 6 forest share = 2024 area / OCHA county area (within 5%)', '6', c.page, c.line, c.county_name,
           round((c.area_2024_ha / a.area_ha)::numeric, 4), c.cover_share, 0.05 * c.cover_share + 0.0001
    from cover c join areas a using (county_code)
    union all
    select 'Table 6 rank by area matches the 2024 areas', '6', c.page, c.line, c.county_name,
           rank() over (order by c.area_2024_ha desc), c.rank_by_area, 0
    from cover c
    union all
    -- Ties share a rank, so a printed rank anywhere inside the tied block passes.
    select 'Table 6 rank by share matches the shares', '6', c.page, c.line, c.county_name,
           case when c.rank_by_share between rank() over w and rank() over w + count(*) over (partition by c.cover_share) - 1
                then c.rank_by_share else rank() over w end,
           c.rank_by_share, 0
    from cover c window w as (order by c.cover_share desc)
)
select
    check_name,
    table_no,
    page,
    line,
    subject,
    expected,
    printed,
    printed - expected as difference,
    abs(printed - expected) <= tolerance as passed,
    case
        when abs(printed - expected) <= tolerance then null
        when check_name like 'Table 6 forest share%' and subject in ('Homa Bay', 'Siaya', 'Kisumu', 'Migori')
            then 'Lake Victoria is inside OCHA''s county area, not KNBS''s'
        when check_name like 'Table 6 forest share%' and subject = 'Turkana'
            then 'KNBS''s Turkana is about 13% larger than OCHA''s polygon'
        when check_name like 'Table 6 forest share%' then 'KNBS county boundaries differ from OCHA''s'
        when check_name = 'Table 5 strata add up to the total in 2019'
            then 'The 2019 strata add up to within 1,000 ha of the 2021 total'
    end as explanation
from checks
