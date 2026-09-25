{{ config(materialized='view') }}

with source_data as (

    select * 
    from {{ source('raw', 'raw_worldbank_metrics')}}

),

source_final as (
    select 
        upper(trim(country_iso3)) as country_code,
        trim(indicator_code) as indicator_code,
        trim(indicator_alias) as indicator_name,
        cast(year as integer) as metric_year,
        cast(value as float) as metric_value
    from source_data
    where country_code is not null and value is not null
)

select *
from source_final


