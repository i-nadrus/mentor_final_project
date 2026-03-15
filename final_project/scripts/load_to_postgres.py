from pathlib import Path
import os
import pandas as pd
from sqlalchemy import create_engine, text

DB_HOST = "postgres"
DB_PORT = "5432"
DB_NAME = os.getenv("POSTGRES_DB", "project_db")
DB_USER = os.getenv("POSTGRES_USER", "i_nadrus")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "i_nadrus_password")

engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

data_path = Path("/opt/airflow/data")
files = list(data_path.glob("*.parquet"))

if not files:
    raise FileNotFoundError("В папке /opt/airflow/data не найдено parquet-файлов")

print(f"Found parquet files: {len(files)}")

df = pd.concat([pd.read_parquet(file) for file in files], ignore_index=True)
print(f"Source rows: {len(df)}")
print("Columns:", list(df.columns))

datetime_cols = [
    "created_at", "paid_at", "delivery_started_at", "delivered_at", "canceled_at"
]
for col in datetime_cols:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

users = df[["user_id", "user_phone"]].drop_duplicates(subset=["user_id"])
stores = df[["store_id", "store_address"]].drop_duplicates(subset=["store_id"])
drivers = (
    df[["driver_id", "driver_phone"]]
    .dropna(subset=["driver_id"])
    .drop_duplicates(subset=["driver_id"])
)
items = df[["item_id", "item_title", "item_category"]].drop_duplicates(subset=["item_id"])

orders = df[
    [
        "order_id", "user_id", "store_id", "address_text", "created_at", "paid_at",
        "delivery_started_at", "delivered_at", "canceled_at", "payment_type",
        "order_discount", "order_cancellation_reason", "delivery_cost"
    ]
].drop_duplicates(subset=["order_id"])

order_items = df[
    [
        "order_id", "item_id", "item_quantity", "item_price",
        "item_canceled_quantity", "item_replaced_id", "item_discount"
    ]
].copy()

order_drivers = (
    df[["order_id", "driver_id"]]
    .dropna(subset=["driver_id"])
    .drop_duplicates()
)

print(f"users: {len(users)}")
print(f"stores: {len(stores)}")
print(f"drivers: {len(drivers)}")
print(f"items: {len(items)}")
print(f"orders: {len(orders)}")
print(f"order_items: {len(order_items)}")
print(f"order_drivers: {len(order_drivers)}")

with engine.begin() as conn:
    conn.execute(text("""
        TRUNCATE TABLE order_drivers, order_items, orders, items, drivers, stores, users
        RESTART IDENTITY CASCADE;
    """))

print("Truncate done")

users.to_sql("users", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("users loaded")

stores.to_sql("stores", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("stores loaded")

drivers.to_sql("drivers", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("drivers loaded")

items.to_sql("items", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("items loaded")

orders.to_sql("orders", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("orders loaded")

order_items.to_sql("order_items", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("order_items loaded")

order_drivers.to_sql("order_drivers", engine, if_exists="append", index=False, chunksize=10000, method="multi")
print("order_drivers loaded")

print("Data loaded successfully")