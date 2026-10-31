{{ config(materialized='view') }}

with baseline_data as (
    select
        gid_0 as country_code,
        'WRI_AQDT_BWS' as indicator_code,
        'Water stress score' as indicator_name,
        cast(2023 as integer) as metric_year,
        cast(score as double) as metric_value,
        'baseline' as data_type
    from raw_wri_country_baseline
    where weight = 'Tot' 
        and score is not null
),

future_data as (

    select
        gid_0 as country_code,
        'WRI_AQDT_BWS' as indicator_code,
        'Water stress score' as indicator_name,
        cast(year as integer) as metric_year,
        cast(score as double) as metric_value,
        'projection' as data_type
    from raw_wri_country_future
    where weight = 'Tot' 
        and scenario = 'pes'
        and score is not null
),

source_final as (
    select * from baseline_data

    union all

    select * from future_data
)

select * from source_final


