from __future__ import annotations

import argparse
import subprocess
import sys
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


def relative_to_root(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    try:
        return resolved.relative_to(root)
    except ValueError as exc:
        raise SystemExit(f"{path} is outside git root {root}") from exc


def is_under_allowed_model_root(path: Path) -> bool:
    return any(path == root or root in path.parents for root in MODEL_ROOTS)


def model_name_from_sql(sql_path: Path) -> str:
    if sql_path.suffix != ".sql":
        raise SystemExit(f"Expected a .sql model file, got {sql_path}")
    return sql_path.stem


def find_yaml_for_model(sql_path: Path, model_name: str) -> Path:
    folder = sql_path.parent
    direct = folder / f"_{model_name}.yml"
    if direct.exists():
        return direct

    for candidate in sorted(folder.glob("*.yml")):
        text = candidate.read_text(encoding="utf-8")
        if f"name: {model_name}" in text or f"name: '{model_name}'" in text or f'name: "{model_name}"' in text:
            return candidate

    raise SystemExit(
        f"No YAML documentation file found for model {model_name}. "
        f"Expected {direct} or a .yml file in {folder} containing `name: {model_name}`."
    )


def ensure_only_expected_paths_are_staged(root: Path, allowed: set[Path]) -> None:
    result = run_git(["diff", "--cached", "--name-only"], root)
    staged = {Path(line.strip()) for line in result.stdout.splitlines() if line.strip()}
    unexpected = sorted(staged - allowed)
    if unexpected:
        formatted = "\n".join(f"- {path.as_posix()}" for path in unexpected)
        raise SystemExit(
            "Unexpected files are already staged. Unstage them before promoting this model:\n"
            f"{formatted}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stage only a human-reviewed dbt SQL model and its matching YAML file. "
            "This script does not commit or push."
        )
    )
    parser.add_argument("--sql", required=True, type=Path, help="Reviewed dbt model SQL path.")
    parser.add_argument(
        "--yaml",
        type=Path,
        default=None,
        help="Optional matching YAML path. If omitted, the script finds it from the SQL model name.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the paths that would be staged without running git add.",
    )
    args = parser.parse_args()

    root = git_root(Path.cwd())
    sql_path = (Path.cwd() / args.sql).resolve() if not args.sql.is_absolute() else args.sql.resolve()
    sql_rel = relative_to_root(sql_path, root)
    model_name = model_name_from_sql(sql_rel)

    if not sql_path.exists():
        raise SystemExit(f"SQL model does not exist: {sql_path}")
    if not is_under_allowed_model_root(sql_rel):
        raise SystemExit(f"SQL path must be under a dbt model root, got {sql_rel}")

    if args.yaml:
        yaml_path = (Path.cwd() / args.yaml).resolve() if not args.yaml.is_absolute() else args.yaml.resolve()
        yaml_rel = relative_to_root(yaml_path, root)
    else:
        yaml_rel = find_yaml_for_model(root / sql_rel, model_name).relative_to(root)
        yaml_path = root / yaml_rel

    if not yaml_path.exists():
        raise SystemExit(f"YAML file does not exist: {yaml_path}")
    if yaml_rel.suffix not in {".yml", ".yaml"}:
        raise SystemExit(f"Expected a YAML file, got {yaml_rel}")
    if yaml_rel.parent != sql_rel.parent:
        raise SystemExit("YAML file must live in the same folder as the reviewed SQL model.")
    if not is_under_allowed_model_root(yaml_rel):
        raise SystemExit(f"YAML path must be under a dbt model root, got {yaml_rel}")

    allowed = {sql_rel, yaml_rel}
    ensure_only_expected_paths_are_staged(root, allowed)

    print("Reviewed model promotion target:")
    for path in sorted(allowed):
        print(f"- {path.as_posix()}")

    if args.dry_run:
        print("Dry run only. No files staged.")
        return 0

    run_git(["add", "--", sql_rel.as_posix(), yaml_rel.as_posix()], root)
    ensure_only_expected_paths_are_staged(root, allowed)
    print("Staged reviewed SQL model and matching YAML only. No commit or push was created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

