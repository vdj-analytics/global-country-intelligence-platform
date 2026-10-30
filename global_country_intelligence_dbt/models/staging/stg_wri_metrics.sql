{{ config(materialized='view') }}

with source_data as (
    select * from raw_wri_metrics
),

source_final as (

    select
        ref_area as country_code,
        indicator as indicator_code,
        indicator_label as indicator_name,
        cast(time_period as integer) as metric_year,
        cast(obs_value as double) as metric_value
    from source_data
    where ref_area is not null 
        and obs_value is not null
)

select *
from source_final


