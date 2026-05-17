from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


MODEL_ROOTS = {
    Path("models/staging"),
    Path("models/intermediate"),
    Path("models/core"),
    Path("models/marts"),
    Path("semantic"),
}


def run_git(args: list[str], root: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def git_root(start: Path) -> Path:
    result = run_git(["rev-parse", "--show-toplevel"], start, check=False)
    if result.returncode != 0:
        raise SystemExit("This workspace is not inside a git repository.")
    return Path(result.stdout.strip()).resolve()


def changed_files(root: Path, base_ref: str) -> set[Path]:
    result = run_git(["diff", "--name-only", f"{base_ref}...HEAD"], root)
    return {Path(line.strip()) for line in result.stdout.splitlines() if line.strip()}


def is_under_allowed_model_root(path: Path) -> bool:
    return any(path == root or root in path.parents for root in MODEL_ROOTS)


def yaml_contains_model(root: Path, yaml_path: Path, model_name: str) -> bool:
    text = (root / yaml_path).read_text(encoding="utf-8")
    return (
        f"name: {model_name}" in text
        or f"name: '{model_name}'" in text
        or f'name: "{model_name}"' in text
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CI guard that allows only one dbt SQL model and its matching YAML change."
    )
    parser.add_argument("--base-ref", default="origin/main", help="Git base ref for changed-file detection.")
    parser.add_argument(
        "--sql",
        type=Path,
        default=None,
        help="Expected SQL path. If omitted, exactly one changed .sql file must be present.",
    )
    parser.add_argument(
        "--yaml",
        type=Path,
        default=None,
        help="Expected YAML path. If omitted, exactly one changed .yml/.yaml file must be present.",
    )
    args = parser.parse_args()

    root = git_root(Path.cwd())
    changed = changed_files(root, args.base_ref)
    if not changed:
        raise SystemExit("No changed files detected.")

    sql_files = {path for path in changed if path.suffix == ".sql"}
    yaml_files = {path for path in changed if path.suffix in {".yml", ".yaml"}}

    if args.sql:
        sql_files = {args.sql}
    if args.yaml:
        yaml_files = {args.yaml}

    allowed = sql_files | yaml_files
    unexpected = sorted(changed - allowed)
    if unexpected:
        print("Only the reviewed SQL model and its matching YAML file may change.")
        print("Unexpected changed files:")
        for path in unexpected:
            print(f"- {path.as_posix()}")
        return 1

    if len(sql_files) != 1:
        print(f"Expected exactly one changed SQL model file, found {len(sql_files)}.")
        return 1
    if len(yaml_files) != 1:
        print(f"Expected exactly one changed YAML file, found {len(yaml_files)}.")
        return 1

    sql_path = next(iter(sql_files))
    yaml_path = next(iter(yaml_files))
    model_name = sql_path.stem

    if not is_under_allowed_model_root(sql_path):
        print(f"SQL file must be under an allowed dbt model root: {sql_path.as_posix()}")
        return 1
    if not is_under_allowed_model_root(yaml_path):
        print(f"YAML file must be under an allowed dbt model root: {yaml_path.as_posix()}")
        return 1
    if sql_path.parent != yaml_path.parent:
        print("SQL and YAML must live in the same model folder.")
        return 1
    if not yaml_contains_model(root, yaml_path, model_name):
        print(f"YAML file does not document model `{model_name}`.")
        return 1

    print("Reviewed model change guard passed.")
    print(f"SQL: {sql_path.as_posix()}")
    print(f"YAML: {yaml_path.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

