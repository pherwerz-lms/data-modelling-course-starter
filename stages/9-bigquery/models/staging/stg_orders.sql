select
    id as order_id,
    nullif(cust_id, '') as customer_id,
    nullif(rider_id, '') as rider_id,
    cast(created as timestamp) as ordered_at,
    status as order_status,
    cast(fee as decimal(12, 2)) as delivery_fee
from {{ source('raw', 'orders') }}
