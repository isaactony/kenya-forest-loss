-- One row per printed value in the KNBS forest tables, cast to a number. "-" means nothing recorded and
-- brackets mean a negative, as in an accounting table. Counties are matched on their name with every
-- character that is not a letter removed, so "Elgeyo/Marakwet" and "Murang’a" find their county.
with rows as (
    select
        table_no,
        page::int as page,
        line::int as line,
        label,
        label_context,
        string_to_array("values", '|') as printed
    from {{ source('raw', 'knbs_forest_tables') }}
),
counties as (
    select county_code, county_name, regexp_replace(lower(county_name), '[^a-z]', '', 'g') as name_key
    from {{ ref('counties') }}
)
select
    r.table_no,
    r.page,
    r.line,
    r.label,
    r.label_context,
    c.county_code,
    c.county_name,
    v.position,
    v.printed_value,
    case
        when v.printed_value = '-' then 0
        else (case when v.printed_value like '(%' then -1 else 1 end)
             * replace(regexp_replace(v.printed_value, '[(),%]', '', 'g'), ' ', '')::numeric
    end as value,
    v.printed_value like '%\%' as is_percent
from rows r
cross join lateral unnest(r.printed) with ordinality as v(printed_value, position)
left join counties c on c.name_key = regexp_replace(lower(r.label), '[^a-z]', '', 'g')
