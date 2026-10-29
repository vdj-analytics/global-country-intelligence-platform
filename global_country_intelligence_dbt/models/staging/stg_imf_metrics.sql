{{ config(materialized='view') }}

with source_data as (
    select * from raw_imf_metrics
),

source_final as (

    select 
        -- Code ISO3 du pays (ex: FRA)
        split_part(SERIES_CODE, '.', 1) as country_code,
        
        -- Code de l'indicateur (ex: GGXWDG_NGDP)
        split_part(SERIES_CODE, '.', 2) as indicator_code,
        
        -- Libellé de la fréquence (ex: Annual)
        FREQUENCY as frequency_name,
        
        -- Libellé complet de l'indicateur
        INDICATOR as indicator_name,
        
        cast(metric_year as integer) as metric_year,
        
        -- Nettoyage des valeurs textuelles
        try_cast(
            case 
                when trim(cast(metric_value as varchar)) in ('--', 'NA', 'n.a.', '', 'n.a.') then null 
                else metric_value 
            end as double
        ) as metric_value

    from source_data
    unpivot (
        metric_value 
        for metric_year in (
            columns(* exclude (
                DATASET, SERIES_CODE, OBS_MEASURE, COUNTRY, INDICATOR, FREQUENCY, 
                SCALE, UNIT, COUNTRY_UPDATE_DATE, PUBLICATION_DATE, UPDATE_DATE, 
                METHODOLOGY, METHODOLOGY_NOTES, LATEST_ACTUAL_ANNUAL_DATA, 
                HISTORICAL_DATA_SOURCE, BASE_YEAR, START_END_MONTHS_OF_REPORTING_YEAR, 
                CHAIN_WEIGHTED, BASIS_OF_PROJECTIONS, VALUATION, 
                PRICES_SECTOR_HARMONIZED_PRICES, LABOR_SECTOR_EMPLOYMENT_TYPE, 
                FISCAL_SECTOR_GENERAL_GOVERNMENT_COMPOSITION, FISCAL_SECTOR_VALUATION_OF_DEBT, 
                FISCAL_SECTOR_INSTRUMENTS_INCLUDED_IN_GROSS_AND_NET_DEBT, 
                TRADE_SECTOR_OIL_COVERAGE, PRIMARY_DOMESTIC_CURRENCY
            ))
        )
    )
    where cast(metric_year as integer) >= 2000
    and metric_value is not null
)

select *
from source_final


