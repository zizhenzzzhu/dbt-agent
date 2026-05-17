from __future__ import annotations

from pathlib import Path


PREFIXES = {
    "models/staging": "stg_",
    "models/intermediate": "int_",
    "models/core": "core_",
    "models/marts": "mart_",
}


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    failures: list[str] = []

    for folder, prefix in PREFIXES.items():
        for sql_file in (root / folder).glob("*.sql"):
            if not sql_file.name.startswith(prefix):
                failures.append(f"{sql_file.relative_to(root)} should start with {prefix}")

    if failures:
        print("Model naming check failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("Model naming check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

