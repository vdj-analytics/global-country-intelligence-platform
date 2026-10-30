{{ config(materialized='view') }}

with source_data as (
    select * from raw_qog_metrics
),

source_final as (

    select
        ccodealp as country_code,
        'GPI_SAFETY_SEC' as indicator_code,
        'societal_safety_security_score' as indicator_name,
        cast(year as integer) as metric_year,
        cast(replace(cast(gpi_ss as varchar), ',', '.') as double) as metric_value
    from source_data
    where ccodealp is not null and gpi_ss is not null
)

select *
from source_final


