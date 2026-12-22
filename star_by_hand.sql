-- The star schema of modules 4 and 5, made by hand from the raw tables.
--
--     duckdb delivery.duckdb -f star_by_hand.sql
--
-- It can be run again. In module 7 you build the same tables with dbt, and then
-- this file is no longer needed.

CREATE SCHEMA IF NOT EXISTS star;

CREATE OR REPLACE TABLE star.dim_customer AS
SELECT
    md5(id) AS customer_key,
    id AS customer_id,
    full_name AS customer_name,
    area,
    CASE WHEN area IN ('Ajah', 'Lekki', 'Victoria Island') THEN 'Island' ELSE 'Mainland' END AS zone,
    CAST(CAST(created AS TIMESTAMP) AS DATE) AS signed_up_on
FROM raw.customers
UNION ALL
SELECT md5('unknown'), 'unknown', 'Unknown customer', 'Unknown', 'Unknown', NULL;

CREATE OR REPLACE TABLE star.dim_product AS
SELECT
    md5(id) AS product_key,
    id AS product_id,
    trim(name) AS product_name,
    upper(substr(trim(cat), 1, 1)) || lower(substr(trim(cat), 2)) AS category_name,
    CAST(price AS DECIMAL(12, 2)) AS list_price
FROM raw.products
UNION ALL
SELECT md5('unknown'), 'unknown', 'Unknown product', 'Unknown', NULL;

CREATE OR REPLACE TABLE star.dim_rider AS
SELECT
    md5(id) AS rider_key,
    id AS rider_id,
    full_name AS rider_name,
    vehicle AS vehicle_type,
    CAST(started AS DATE) AS started_on
FROM raw.riders;

CREATE OR REPLACE TABLE star.dim_date AS
WITH holidays (holiday_date, holiday_name) AS (
    VALUES
        (DATE '2026-01-01', 'New Year''s Day'),
        (DATE '2026-04-03', 'Good Friday'),
        (DATE '2026-04-06', 'Easter Monday'),
        (DATE '2026-05-01', 'Workers'' Day'),
        (DATE '2026-06-12', 'Democracy Day'),
        (DATE '2026-10-01', 'Independence Day'),
        (DATE '2026-12-25', 'Christmas Day'),
        (DATE '2026-12-26', 'Boxing Day')
)
SELECT
    CAST(day AS DATE) AS date_day,
    extract(year FROM day) AS year_number,
    extract(quarter FROM day) AS quarter_number,
    extract(month FROM day) AS month_number,
    extract(isodow FROM day) AS day_of_week,
    extract(isodow FROM day) >= 6 AS is_weekend,
    holiday_name IS NOT NULL AS is_public_holiday,
    holiday_name
FROM range(DATE '2026-01-01', DATE '2027-01-01', INTERVAL 1 DAY) AS days(day)
LEFT JOIN holidays ON holiday_date = CAST(day AS DATE);

CREATE OR REPLACE TABLE star.fct_order_lines AS
WITH numbered AS (
    SELECT *, row_number() OVER (PARTITION BY id ORDER BY created) AS copy_number
    FROM raw.orders
),
orders AS (
    SELECT * REPLACE (CASE lower(status) WHEN 'canceled' THEN 'cancelled' ELSE lower(status) END AS status)
    FROM numbered
    WHERE copy_number = 1
)
SELECT
    md5(lines.order_id || '|' || lines.line) AS order_line_key,
    md5(coalesce(orders.cust_id, 'unknown')) AS customer_key,
    md5(coalesce(products.id, 'unknown')) AS product_key,
    md5(orders.rider_id) AS rider_key,
    CAST(CAST(orders.created AS TIMESTAMP) AS DATE) AS order_date,
    lines.order_id,
    CAST(lines.line AS INTEGER) AS line_number,
    orders.status AS order_status,
    CAST(orders.created AS TIMESTAMP) AS ordered_at,
    CAST(lines.qty AS INTEGER) AS quantity,
    CAST(lines.unit_price AS DECIMAL(12, 2)) AS unit_price,
    CAST(lines.discount AS DECIMAL(12, 2)) AS discount_amount,
    CAST(CAST(lines.qty AS INTEGER) * CAST(lines.unit_price AS DECIMAL(12, 2)) - CAST(lines.discount AS DECIMAL(12, 2)) AS DECIMAL(12, 2)) AS net_amount
FROM raw.order_lines AS lines
JOIN orders ON orders.id = lines.order_id
LEFT JOIN raw.products AS products ON products.id = lines.product_id
WHERE CAST(lines.qty AS INTEGER) > 0;

SELECT table_name, estimated_size AS row_count
FROM duckdb_tables()
WHERE schema_name = 'star'
ORDER BY table_name;
