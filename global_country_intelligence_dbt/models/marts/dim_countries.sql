with countries_data as (
    select *
    from {{ ref('int_countries')}}
)

select 
    country_code,
    country_name,
    capital_city_name,
    region_name,
    longitude,
    latitude
from countries_data