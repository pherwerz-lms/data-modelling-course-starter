select
    md5(product_id) as product_key,
    product_id,
    product_name,
    upper(substr(category_name, 1, 1)) || lower(substr(category_name, 2)) as category_name,
    list_price
from {{ ref('stg_products') }}

union all

select
    md5('unknown'),
    'unknown',
    'Unknown product',
    'Unknown',
    null
