from __future__ import annotations

from pathlib import Path


REQUIRED_PATHS = [
    "dbt_project.yml",
    "profiles.yml",
    "models/sources",
    "models/staging",
    "models/intermediate",
    "models/core",
    "models/marts",
    "semantic",
    "macros",
    "seeds",
    "snapshots",
    "airflow/dags",
    "airflow/dags/operators/edwh_container_operator.py",
    "Dockerfileairflow",
    "Dockerfiledbt",
    "docker-compose.yml",
    "entrypoint.sh",
]


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    missing = [path for path in REQUIRED_PATHS if not (root / path).exists()]
    if missing:
        print("Missing required paths:")
        for path in missing:
            print(f"- {path}")
        return 1

    print("Project structure check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

