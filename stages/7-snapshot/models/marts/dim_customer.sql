select
    md5(customers.customer_id) as customer_key,
    customers.customer_id,
    customers.customer_name,
    customers.area,
    zones.zone,
    cast(customers.signed_up_at as date) as signed_up_on
from {{ ref('stg_customers') }} as customers
left join {{ ref('area_zones') }} as zones
    on customers.area = zones.area

union all

select
    md5('unknown'),
    'unknown',
    'Unknown customer',
    'Unknown',
    'Unknown',
    null
