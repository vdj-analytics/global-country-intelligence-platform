{{ config(materialized='view') }}

with source_data as (

    select * 
    from {{ source('raw', 'raw_countries')}}

),

source_final as (
    select 
        upper(trim(country_iso3)) as country_code,
        trim(country_name) as country_name,
        trim(region_code) as region_code, 
        trim(income_level_code) as income_level_code,
        trim(capital_city) as capital_city_name,
        cast(longitude as float) as longitude,
        cast(latitude as float) as latitude,
    from source_data
    where country_code is not null
)

select *
from source_final


