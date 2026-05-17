from __future__ import annotations

from datetime import timedelta


DEFAULT_DAG_ARGS = {
    "owner": "data-platform",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def dbt_command(command: str) -> list[str]:
    return ["dbt", *command.split()]

