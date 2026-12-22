select
    {{ make_key(['customer_id']) }} as customer_key,
    customer_id,
    customer_name,
    area,
    cast(signed_up_at as date) as signed_up_on
from {{ ref('stg_customers') }}

union all

select
    {{ make_key(["'unknown'"]) }} as customer_key,
    'unknown' as customer_id,
    'Unknown customer' as customer_name,
    'Unknown' as area,
    cast(null as date) as signed_up_on
