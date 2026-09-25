with countries_data as (
    select *
    from {{ ref('stg_countries')}}
)

select 
    country_code,
    country_name,
    capital_city_name,
    longitude,
    latitude
from countries_data