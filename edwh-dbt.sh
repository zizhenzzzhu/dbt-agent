#!/usr/bin/env bash
set -euo pipefail

command="${1:-help}"
shift || true

case "$command" in
  validate)
    python scripts/ci_checks/run_ci_checks.py
    docker compose run --rm dbt parse "$@"
    ;;
  build)
    docker compose build "$@"
    ;;
  start)
    docker compose up airflow "$@"
    ;;
  reset)
    docker compose down --volumes --remove-orphans
    docker compose up --build airflow
    ;;
  shell)
    docker compose run --rm dbt bash
    ;;
  dbt)
    docker compose run --rm dbt "$@"
    ;;
  help|*)
    echo "Usage: ./edwh-dbt.sh {validate|build|start|reset|shell|dbt}"
    ;;
esac

