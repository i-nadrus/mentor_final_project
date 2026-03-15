import os
from sqlalchemy import create_engine, text

DB_HOST = "postgres"
DB_PORT = "5432"
DB_NAME = os.getenv("POSTGRES_DB", "project_db")
DB_USER = os.getenv("POSTGRES_USER", "i_nadrus")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "i_nadrus_password")

engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

sql = """
DROP TABLE IF EXISTS mart_orders;

CREATE TABLE mart_orders AS
WITH store_enriched AS (
    SELECT
        store_id,
        store_address,
        split_part(store_address, ',', 2) AS city_raw
    FROM stores
),
order_finance AS (
    SELECT
        oi.order_id,
        SUM(
            COALESCE(oi.item_quantity, 0) * COALESCE(oi.item_price, 0) *
            (1 - COALESCE(oi.item_discount, 0) / 100.0)
        ) AS gross_turnover,
        SUM(
            GREATEST(COALESCE(oi.item_quantity, 0) - COALESCE(oi.item_canceled_quantity, 0), 0) *
            COALESCE(oi.item_price, 0) *
            (1 - COALESCE(oi.item_discount, 0) / 100.0)
        ) AS revenue
    FROM order_items oi
    GROUP BY oi.order_id
),
driver_stats AS (
    SELECT
        od.order_id,
        COUNT(DISTINCT od.driver_id) AS driver_cnt
    FROM order_drivers od
    GROUP BY od.order_id
),
active_drivers AS (
    SELECT
        DATE(o.created_at) AS date,
        EXTRACT(YEAR FROM o.created_at) AS year,
        EXTRACT(MONTH FROM o.created_at) AS month,
        EXTRACT(DAY FROM o.created_at) AS day,
        o.store_id,
        COUNT(DISTINCT od.driver_id) AS active_drivers_cnt
    FROM orders o
    LEFT JOIN order_drivers od
        ON o.order_id = od.order_id
    GROUP BY
        DATE(o.created_at),
        EXTRACT(YEAR FROM o.created_at),
        EXTRACT(MONTH FROM o.created_at),
        EXTRACT(DAY FROM o.created_at),
        o.store_id
)
SELECT
    EXTRACT(YEAR FROM o.created_at) AS year,
    EXTRACT(MONTH FROM o.created_at) AS month,
    EXTRACT(DAY FROM o.created_at) AS day,
    DATE(o.created_at) AS date,
    o.store_id,
    se.store_address,
    TRIM(se.city_raw) AS city,

    COUNT(DISTINCT o.order_id) AS created_orders,
    COUNT(DISTINCT CASE WHEN o.delivered_at IS NOT NULL THEN o.order_id END) AS delivered_orders,
    COUNT(DISTINCT CASE WHEN o.canceled_at IS NOT NULL THEN o.order_id END) AS canceled_orders,
    COUNT(DISTINCT CASE
        WHEN o.delivered_at IS NOT NULL AND o.canceled_at IS NOT NULL THEN o.order_id
    END) AS canceled_after_delivery,
    COUNT(DISTINCT CASE
        WHEN o.order_cancellation_reason IN ('Ошибка приложения', 'Проблемы с оплатой')
        THEN o.order_id
    END) AS service_cancellations,

    COUNT(DISTINCT o.user_id) AS customers_cnt,

    SUM(COALESCE(ofn.gross_turnover, 0)) AS gross_turnover,
    SUM(COALESCE(ofn.revenue, 0)) AS revenue,
    SUM(COALESCE(ofn.revenue, 0) - COALESCE(o.delivery_cost, 0)) AS profit,

    CASE
        WHEN COUNT(DISTINCT o.order_id) = 0 THEN 0
        ELSE SUM(COALESCE(ofn.revenue, 0)) / COUNT(DISTINCT o.order_id)
    END AS average_check,

    CASE
        WHEN COUNT(DISTINCT o.user_id) = 0 THEN 0
        ELSE COUNT(DISTINCT o.order_id)::numeric / COUNT(DISTINCT o.user_id)
    END AS orders_per_customer,

    CASE
        WHEN COUNT(DISTINCT o.user_id) = 0 THEN 0
        ELSE SUM(COALESCE(ofn.revenue, 0)) / COUNT(DISTINCT o.user_id)
    END AS revenue_per_customer,

    COUNT(DISTINCT CASE
        WHEN COALESCE(ds.driver_cnt, 0) > 1 THEN o.order_id
    END) AS driver_changes,

    COALESCE(ad.active_drivers_cnt, 0) AS active_drivers_cnt

FROM orders o
LEFT JOIN store_enriched se
    ON o.store_id = se.store_id
LEFT JOIN order_finance ofn
    ON o.order_id = ofn.order_id
LEFT JOIN driver_stats ds
    ON o.order_id = ds.order_id
LEFT JOIN active_drivers ad
    ON DATE(o.created_at) = ad.date
   AND EXTRACT(YEAR FROM o.created_at) = ad.year
   AND EXTRACT(MONTH FROM o.created_at) = ad.month
   AND EXTRACT(DAY FROM o.created_at) = ad.day
   AND o.store_id = ad.store_id

GROUP BY
    EXTRACT(YEAR FROM o.created_at),
    EXTRACT(MONTH FROM o.created_at),
    EXTRACT(DAY FROM o.created_at),
    DATE(o.created_at),
    o.store_id,
    se.store_address,
    TRIM(se.city_raw),
    ad.active_drivers_cnt;
"""

with engine.begin() as conn:
    conn.execute(text(sql))

print("mart_orders created successfully")