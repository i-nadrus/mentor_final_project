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
DROP TABLE IF EXISTS mart_items;

CREATE TABLE mart_items AS
WITH store_enriched AS (
    SELECT
        store_id,
        store_address,
        split_part(store_address, ',', 2) AS city_raw
    FROM stores
),
base AS (
    SELECT
        EXTRACT(YEAR FROM o.created_at) AS year,
        EXTRACT(MONTH FROM o.created_at) AS month,
        EXTRACT(DAY FROM o.created_at) AS day,
        DATE(o.created_at) AS date,
        DATE_TRUNC('week', o.created_at)::date AS week_start,
        DATE_TRUNC('month', o.created_at)::date AS month_start,
        o.store_id,
        se.store_address,
        TRIM(se.city_raw) AS city,
        oi.item_id,
        i.item_title,
        i.item_category,

        SUM(
            COALESCE(oi.item_quantity, 0) * COALESCE(oi.item_price, 0) *
            (1 - COALESCE(oi.item_discount, 0) / 100.0)
        ) AS item_turnover,

        SUM(COALESCE(oi.item_quantity, 0)) AS ordered_units,
        SUM(COALESCE(oi.item_canceled_quantity, 0)) AS canceled_units,
        COUNT(DISTINCT oi.order_id) AS orders_with_item,
        COUNT(DISTINCT CASE
            WHEN COALESCE(oi.item_canceled_quantity, 0) > 0 THEN oi.order_id
        END) AS orders_with_canceled_item
    FROM order_items oi
    JOIN orders o
        ON oi.order_id = o.order_id
    LEFT JOIN items i
        ON oi.item_id = i.item_id
    LEFT JOIN store_enriched se
        ON o.store_id = se.store_id
    GROUP BY
        EXTRACT(YEAR FROM o.created_at),
        EXTRACT(MONTH FROM o.created_at),
        EXTRACT(DAY FROM o.created_at),
        DATE(o.created_at),
        DATE_TRUNC('week', o.created_at)::date,
        DATE_TRUNC('month', o.created_at)::date,
        o.store_id,
        se.store_address,
        TRIM(se.city_raw),
        oi.item_id,
        i.item_title,
        i.item_category
),
day_rank AS (
    SELECT
        date,
        store_id,
        item_id,
        ROW_NUMBER() OVER (
            PARTITION BY date, store_id
            ORDER BY ordered_units DESC, item_id
        ) AS popularity_rank_day,
        ROW_NUMBER() OVER (
            PARTITION BY date, store_id
            ORDER BY ordered_units ASC, item_id
        ) AS unpopularity_rank_day
    FROM base
),
week_agg AS (
    SELECT
        week_start,
        store_id,
        item_id,
        SUM(ordered_units) AS week_units
    FROM base
    GROUP BY week_start, store_id, item_id
),
week_rank AS (
    SELECT
        week_start,
        store_id,
        item_id,
        ROW_NUMBER() OVER (
            PARTITION BY week_start, store_id
            ORDER BY week_units DESC, item_id
        ) AS popularity_rank_week,
        ROW_NUMBER() OVER (
            PARTITION BY week_start, store_id
            ORDER BY week_units ASC, item_id
        ) AS unpopularity_rank_week
    FROM week_agg
),
month_agg AS (
    SELECT
        month_start,
        store_id,
        item_id,
        SUM(ordered_units) AS month_units
    FROM base
    GROUP BY month_start, store_id, item_id
),
month_rank AS (
    SELECT
        month_start,
        store_id,
        item_id,
        ROW_NUMBER() OVER (
            PARTITION BY month_start, store_id
            ORDER BY month_units DESC, item_id
        ) AS popularity_rank_month,
        ROW_NUMBER() OVER (
            PARTITION BY month_start, store_id
            ORDER BY month_units ASC, item_id
        ) AS unpopularity_rank_month
    FROM month_agg
)
SELECT
    b.year,
    b.month,
    b.day,
    b.date,
    b.week_start,
    b.month_start,
    b.store_id,
    b.store_address,
    b.city,
    b.item_id,
    b.item_title,
    b.item_category,
    b.item_turnover,
    b.ordered_units,
    b.canceled_units,
    b.orders_with_item,
    b.orders_with_canceled_item,
    dr.popularity_rank_day,
    dr.unpopularity_rank_day,
    wr.popularity_rank_week,
    wr.unpopularity_rank_week,
    mr.popularity_rank_month,
    mr.unpopularity_rank_month
FROM base b
LEFT JOIN day_rank dr
    ON b.date = dr.date
   AND b.store_id = dr.store_id
   AND b.item_id = dr.item_id
LEFT JOIN week_rank wr
    ON b.week_start = wr.week_start
   AND b.store_id = wr.store_id
   AND b.item_id = wr.item_id
LEFT JOIN month_rank mr
    ON b.month_start = mr.month_start
   AND b.store_id = mr.store_id
   AND b.item_id = mr.item_id;
"""

with engine.begin() as conn:
    conn.execute(text(sql))

print("mart_items created successfully")