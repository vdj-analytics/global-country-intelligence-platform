with date_period as (
    select range as metric_year
    --from range(2000, year(current_date) + 6)
    from range(2000, 2081)
)

select
    metric_year,
    concat('Année ', metric_year) as year_label,
    case when metric_year = year(current_date) then true else false end as is_current_year,
    case when metric_year <= year(current_date) then true else false end as is_past_or_current
from date_period


