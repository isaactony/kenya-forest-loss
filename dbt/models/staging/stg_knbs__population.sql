select
    right(adm1_pcode, 3)::int as county_code,
    t_tl::numeric::bigint as population_2019
from {{ source('raw', 'knbs_population') }}
where adm1_pcode is not null
