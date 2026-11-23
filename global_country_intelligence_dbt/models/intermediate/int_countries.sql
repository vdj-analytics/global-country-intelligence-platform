with countries_data as (
    select *
    from {{ ref('stg_countries')}}
)

select 
    country_code,
    country_name,
    capital_city_name,
    CASE 
        WHEN region_code = 'ECS' THEN 'Europe & Central Asia'
        WHEN region_code = 'SSF' THEN 'Sub-Saharan Africa'
        WHEN region_code = 'SAS' THEN 'South Asia'
        WHEN region_code = 'LCN' THEN 'Latin America & the Caribbean'
        WHEN region_code = 'NAC' THEN 'North America'
        WHEN region_code = 'MEA' THEN 'Middle East & North Africa'
        WHEN region_code = 'EAS' THEN 'East Asia & Pacific'
        ELSE 'Other'
    END AS region_name,
    longitude,
    latitude
from countries_data