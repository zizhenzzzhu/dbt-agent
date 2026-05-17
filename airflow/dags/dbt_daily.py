from __future__ import annotations

from datetime import datetime

from airflow import DAG
from operators.edwh_container_operator import EdwhContainerOperator
from utilities.defaults import DEFAULT_DAG_ARGS


with DAG(
    dag_id="edwh_dbt_daily",
    description="Daily dbt parse, run, and test workflow.",
    default_args=DEFAULT_DAG_ARGS,
    start_date=datetime(2026, 1, 1),
    schedule="0 6 * * *",
    catchup=False,
    tags=["edwh", "dbt"],
) as dag:
    dbt_parse = EdwhContainerOperator(
        task_id="dbt_parse",
        edwh_command="dbt parse",
    )

    dbt_run = EdwhContainerOperator(
        task_id="dbt_run_marts",
        edwh_command="dbt run --select models/marts/+",
    )

    dbt_test = EdwhContainerOperator(
        task_id="dbt_test_marts",
        edwh_command="dbt test --select models/marts/+",
    )

    dbt_parse >> dbt_run >> dbt_test

