from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="final_project_dag",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
) as dag:

    load_data = BashOperator(
        task_id="load_to_postgres",
        bash_command="python /opt/airflow/scripts/load_to_postgres.py"
    )

    build_orders_mart = BashOperator(
        task_id="build_orders_mart",
        bash_command="python /opt/airflow/scripts/build_orders_mart.py"
    )

    build_items_mart = BashOperator(
        task_id="build_items_mart",
        bash_command="python /opt/airflow/scripts/build_items_mart.py"
    )

    load_data >> build_orders_mart >> build_items_mart
