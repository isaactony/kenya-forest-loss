-- Tables 4, 5 and 8, the national series, in long form: one row per measure and year. Table 5 is printed
-- in thousands of hectares. Table 8 prints each year's flows and closing stock under the year the period
-- starts (the 56,035 ha of afforestation under 2019 happened between 2019 and 2020), so here they take the
-- year the period ends. Its opening stock row is printed one column to the right, under the year the next
-- period starts, so the opening stock of the period ending in year y sits at y + 1 and is checked against
-- the closing stock of y.
with t as (select * from {{ ref('stg_knbs__table_rows') }} where table_no in ('4', '5', '8'))
select
    table_no,
    page,
    line,
    case
        when table_no = '4' and label = '% Forest Cover' then 'Forest cover share'
        when table_no = '4' then label
        when table_no = '5' then label
        when label like 'Opening%' then 'Opening stock'
        when label like 'Closing%' then 'Closing stock'
        when label like '%Afforestation%' then 'Afforestation'
        when label like '%Deforestation%' then 'Deforestation'
    end as measure,
    case when table_no = '5' then 'Stratum' when table_no = '4' then 'Canopy density' else 'Stock account' end as breakdown,
    case
        when table_no = '8' and label like 'Opening%' then {{ var('accounts_first_year') }} + position + 1
        when table_no = '8' then {{ var('accounts_first_year') }} + position
        else {{ var('accounts_first_year') }} - 1 + position
    end::int as year,
    case
        when table_no = '5' then value * 1000
        when is_percent then value / 100
        else value
    end as value,
    case when table_no = '5' then 'ha, rounded to thousands' when is_percent then 'share' else 'ha' end as unit
from t
where label <> 'Land Category'
