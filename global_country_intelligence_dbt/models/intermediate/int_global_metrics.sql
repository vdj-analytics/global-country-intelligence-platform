with worldbank_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        metric_value,
        'world_bank' as source_name
    from {{ ref('stg_worldbank_metrics')}}
),

ndgain_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        metric_value,
        'nd_gain' as source_name
    from {{ ref('stg_ndgain_metrics')}}
),

join_data as (
    select * from worldbank_data
        union all
    select * from ndgain_data
)

select * from join_data