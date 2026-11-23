with worldbank_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        case 
            when indicator_code in ('SP.POP.0014.TO.ZS', 'SP.POP.1564.TO.ZS', 'SP.POP.65UP.TO.ZS') then metric_value / 100.0
            else metric_value
        end as metric_value,
        'world_bank' as source_name,
        'baseline' as data_type
    from {{ ref('stg_worldbank_metrics')}} where indicator_code != 'GC.DOD.TOTL.GD.ZS'
),

ndgain_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        metric_value,
        'nd_gain' as source_name,
        'baseline' as data_type
    from {{ ref('stg_ndgain_metrics')}}
),

imf_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        case 
            when indicator_code in ('LUR', 'GGXWDG_NGDP', 'GGXCNL_NGDP', 'GGR_NGDP', 'NGDP_RPCH') then metric_value / 100.0
            else metric_value
        end as metric_value,
        'imf' as source_name,
        'baseline' as data_type
    from {{ ref('stg_imf_metrics')}}
    where indicator_code in ('GGXWDG_NGDP', 'LUR', 'GGXCNL_NGDP', 'GGR_NGDP', 'NGDP_RPCH')
        and country_code not like 'G%'
        and country_code not like 'GX%'
        and country_code not like 'TWN'
),

mapping_country as (
    select * 
    from {{ ref('seed_country_mapping') }}
),

imf_data_corrected as (
    select 
        coalesce(mc.standard_iso3, imd.country_code) as country_code,
        imd.indicator_code,
        imd.indicator_name,
        imd.metric_year,
        imd.metric_value,
        imd.source_name,
        'baseline' as data_type
    from imf_data imd 
    left join mapping_country mc on imd.country_code = mc.imf_country_code
),

qog_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        metric_value,
        'qog' as source_name,
        'baseline' as data_type
    from {{ ref('stg_qog_metrics')}} 
),

wri_data as (
    select 
        country_code,
        indicator_code,
        indicator_name,
        metric_year,
        CASE
            WHEN indicator_code = 'WRI_AQDT_BWS' and metric_value = -9999 THEN NULL
            ELSE metric_value 
        END AS metric_value,
        'wri' as source_name,
        data_type
    from {{ ref('stg_wri_metrics')}} 
),

join_data as (
    select * from worldbank_data
        union all
    select * from ndgain_data
        union all
    select * from imf_data_corrected
        union all
    select * from qog_data
        union all
    select * from wri_data
)

select * from join_data