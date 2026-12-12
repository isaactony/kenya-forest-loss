{{ config(materialized='table', indexes=[{'columns': ['geom'], 'type': 'gist'}]) }}

-- County boundaries, with area measured on the spheroid. OCHA's file also has the Ilemi Triangle (XIT),
-- which is not a county and is left out here and in the satellite sums.
select
    c.county_code,
    c.county_name,
    b.pcode,
    st_makevalid(st_geomfromtext(b.geometry_wkt, 4326)) as geom,
    (st_area(st_makevalid(st_geomfromtext(b.geometry_wkt, 4326))::geography) / 10000)::numeric as area_ha
from {{ source('raw', 'admin_boundaries') }} b
join {{ ref('counties') }} c on b.pcode ~ '^KEN\.\d{3}$' and c.county_code = right(b.pcode, 3)::int
