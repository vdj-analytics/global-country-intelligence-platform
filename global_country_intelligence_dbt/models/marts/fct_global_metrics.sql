with global_metrics as (
    select *
    from {{ ref('int_global_metrics')}}
)

select 
    country_code,
    metric_year,
    
    -- Pivot (World Bank indicator)
    max(case when indicator_code = 'NY.GDP.PCAP.PP.CD' then metric_value end) as gdp_per_capita_ppp,
    max(case when indicator_code = 'PA.NUS.PPP' then metric_value end) as ppp_conversion_factor,
    max(case when indicator_code = 'SP.DYN.TFRT.IN' then metric_value end) as fertility_rate,
    max(case when indicator_code = 'SM.POP.NETM' then metric_value end) as net_migration,
    max(case when indicator_code = 'GC.DOD.TOTL.GD.ZS' then metric_value end) as govt_debt_pct_gdp,
    max(case when indicator_code = 'EN.POP.DNST' then metric_value end) as population_density,

    -- Pivot (ND-Gain indicator)
    max(case when indicator_code = 'ndgain_readiness' then metric_value end) as ndgain_readiness,
    max(case when indicator_code = 'ndgain_gain' then metric_value end) as ndgain_score,

    -- Pivot (ND-Gain indicator)
    max(case when indicator_code = 'GGXWDG_NGDP' then metric_value end) as govt_debt_pct_gdp,
    max(case when indicator_code = 'LUR' then metric_value end) as unemployment_rate,
    max(case when indicator_code = 'GGXCNL_NGDP' then metric_value end) as govt_budget_balance_pct_gdp,
    max(case when indicator_code = 'GGR_NGDP' then metric_value end) as fiscal_pressure_pct_gdp,
    max(case when indicator_code = 'NGDP_RPCH' then metric_value end) as real_gdp_growth_rate 
    

from global_metrics
group by
    country_code,
    metric_year