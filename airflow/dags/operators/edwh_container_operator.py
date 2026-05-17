from __future__ import annotations

import os
from collections.abc import Sequence

from airflow.operators.bash import BashOperator


class EdwhContainerOperator(BashOperator):
    """Run dbt commands in local Docker or hand off to the production container runtime."""

    template_fields: Sequence[str] = (*BashOperator.template_fields, "edwh_command")

    def __init__(
        self,
        *,
        edwh_command: str,
        runtime_mode: str | None = None,
        project_dir: str = "/opt/airflow/edwh-dbt",
        **kwargs,
    ) -> None:
        self.edwh_command = edwh_command
        self.runtime_mode = runtime_mode or os.getenv("EDWH_RUNTIME_MODE", "local")
        self.project_dir = project_dir
        super().__init__(bash_command=self._build_bash_command(), **kwargs)

    def _build_bash_command(self) -> str:
        if self.runtime_mode == "ecs":
            return (
                "echo 'Submit this command to ECS task runtime:' && "
                f"echo {self.edwh_command!r}"
            )

        return (
            f"cd {self.project_dir} && "
            f"docker compose run --rm dbt {self.edwh_command}"
        )

