#!/usr/bin/env bash
set -euo pipefail

if [[ "$#" -eq 0 ]]; then
  exec dbt --help
fi

case "${1:-}" in
  build|clean|compile|debug|deps|docs|init|list|parse|retry|run|seed|snapshot|source|test)
    exec dbt "$@"
    ;;
esac

exec "$@"
