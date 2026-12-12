-- A KNBS check that fails without a recorded reason is either a new problem in the report or a bug here.
select * from {{ ref('mart_knbs_checks') }} where not passed and explanation is null
