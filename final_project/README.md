# Итоговый проект

Проект загружает parquet-файлы с данными о доставках, нормализует исходную таблицу, записывает данные в PostgreSQL и строит две витрины:

- `mart_orders`
- `mart_items`

Запуск и оркестрация выполняются через Docker и Airflow.

## Стек
- Docker
- PostgreSQL
- pgAdmin
- Airflow
- Python
- SQL

## Структура проекта
- `dags/` — DAG Airflow
- `scripts/` — скрипты загрузки и построения витрин
- `sql/` — DDL-скрипты
- `data/` — parquet-файлы

## Нормализованные таблицы
- `users`
- `stores`
- `drivers`
- `items`
- `orders`
- `order_items`
- `order_drivers`

## Витрины

### `mart_orders`
Основные поля:
- `year`, `month`, `day`, `date`
- `store_id`, `store_address`, `city`
- `created_orders`
- `delivered_orders`
- `canceled_orders`
- `canceled_after_delivery`
- `service_cancellations`
- `customers_cnt`
- `gross_turnover`
- `revenue`
- `profit`
- `average_check`
- `orders_per_customer`
- `revenue_per_customer`
- `driver_changes`
- `active_drivers_cnt`

### `mart_items`
Основные поля:
- `year`, `month`, `day`, `date`
- `week_start`, `month_start`
- `store_id`, `store_address`, `city`
- `item_id`, `item_title`, `item_category`
- `item_turnover`
- `ordered_units`
- `canceled_units`
- `orders_with_item`
- `orders_with_canceled_item`
- `popularity_rank_day`
- `unpopularity_rank_day`
- `popularity_rank_week`
- `unpopularity_rank_week`
- `popularity_rank_month`
- `unpopularity_rank_month`

## Запуск

Перейти в папку проекта:

cd ~/Desktop/final_project

Поднять контейнеры:

docker compose up --build -d

Создать таблицы:

cat ./sql/create_tables.sql | docker compose exec -T postgres psql -U i_nadrus -d project_db

Загрузить нормализованные данные:

docker compose exec airflow python /opt/airflow/scripts/load_to_postgres.py

Построить витрины:

docker compose exec airflow python /opt/airflow/scripts/build_orders_mart.py
docker compose exec airflow python /opt/airflow/scripts/build_items_mart.py

## Доступы
Airflow

http://localhost:8080

login: i_nadrus

password: i_nadrus_password

pgAdmin

http://localhost:5050

email: i_nadrus@maga.com

password: i_nadrus_password

PostgreSQL

database: project_db

user: i_nadrus

password: i_nadrus_password

Подключение PostgreSQL в pgAdmin

Host: postgres

Port: 5432

Maintenance database: project_db

Username: i_nadrus

Password: i_nadrus_password