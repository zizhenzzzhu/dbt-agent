from __future__ import annotations

from datetime import datetime

from airflow import DAG
from operators.edwh_container_operator import EdwhContainerOperator
from utilities.defaults import DEFAULT_DAG_ARGS


with DAG(
    dag_id="edwh_dbt_manual",
    description="Manual dbt command runner for targeted development operations.",
    default_args=DEFAULT_DAG_ARGS,
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    params={"dbt_command": "dbt build --select mart_card_payment_risk+"},
    tags=["edwh", "dbt", "manual"],
) as dag:
    EdwhContainerOperator(
        task_id="dbt_manual_command",
        edwh_command="{{ params.dbt_command }}",
    )
