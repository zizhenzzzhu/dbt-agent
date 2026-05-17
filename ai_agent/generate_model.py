from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


DEFAULT_RAG_PATH = Path("ai_agent/rag/payment_data_dictionary.md")
LARGE_TABLE_ROW_THRESHOLD = 100_000_000

LAYER_DIRS = {
    "source": Path("models/sources"),
    "staging": Path("models/staging"),
    "intermediate": Path("models/intermediate"),
    "core": Path("models/core"),
    "mart": Path("models/marts"),
    "semantic": Path("semantic"),
}

LAYER_PREFIXES = {
    "staging": "stg_",
    "intermediate": "int_",
    "core": "core_",
    "mart": "mart_",
}

DEFAULT_EVENT_TIME_COLUMNS = {
    "card": "card_updated_at",
    "cards": "card_updated_at",
    "transaction": "transaction_at",
    "transactions": "transaction_at",
    "authorization": "transaction_at",
    "payment": "transaction_at",
    "dispute": "opened_at",
    "disputes": "opened_at",
    "user": "user_updated_at",
    "users": "user_updated_at",
}

DEFAULT_UNIQUE_KEYS = {
    "card": "card_id",
    "cards": "card_id",
    "transaction": "transaction_id",
    "transactions": "transaction_id",
    "authorization": "transaction_id",
    "payment": "transaction_id",
    "dispute": "dispute_id",
    "disputes": "dispute_id",
    "user": "user_id",
    "users": "user_id",
}

HIGH_VOLUME_DEPENDENCIES = {
    "stg_raw_payments__transaction_events",
    "core_transactions",
    "stg_raw_payments__dispute_events",
    "core_disputes",
}


def slug(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9_]+", "_", value)
    return re.sub(r"_+", "_", value).strip("_")


def load_rag_context(project_root: Path, rag_path: Path | None = None) -> tuple[str, Path]:
    path = rag_path or project_root / DEFAULT_RAG_PATH
    if not path.is_absolute():
        path = project_root / path
    if not path.exists():
        return "", path
    return path.read_text(encoding="utf-8"), path


def classify_layer(spec: dict[str, Any]) -> str:
    requested = spec.get("layer") or spec.get("model_layer")
    if requested:
        normalized = slug(str(requested))
        aliases = {
            "sources": "source",
            "source": "source",
            "stg": "staging",
            "staging": "staging",
            "int": "intermediate",
            "intermediate": "intermediate",
            "core": "core",
            "marts": "mart",
            "mart": "mart",
            "semantic": "semantic",
        }
        if normalized in aliases:
            return aliases[normalized]

    text = " ".join(
        str(spec.get(key, ""))
        for key in ["name", "description", "business_purpose", "target_consumers"]
    ).lower()

    if any(word in text for word in ["source", "freshness", "upstream", "raw"]):
        return "source"
    if any(word in text for word in ["clean", "cast", "rename", "dedupe", "stage"]):
        return "staging"
    if any(word in text for word in ["reusable", "aggregation", "join", "business logic"]):
        return "intermediate"
    if any(word in text for word in ["cross-domain", "entity", "shared"]):
        return "core"
    if any(word in text for word in ["metric", "semantic"]):
        return "semantic"
    return "mart"


def context_text(spec: dict[str, Any]) -> str:
    values: list[str] = []
    for key in [
        "name",
        "description",
        "business_purpose",
        "target_consumers",
        "grain",
        "volume",
        "size",
        "notes",
    ]:
        value = spec.get(key)
        if value is not None:
            values.append(str(value))
    values.extend(str(value) for value in spec.get("dependencies", []))
    return " ".join(values).lower()


def infer_domain_key(spec: dict[str, Any]) -> str:
    text = context_text(spec)
    for domain in DEFAULT_UNIQUE_KEYS:
        if domain in text:
            return domain
    return "transaction"


def estimated_rows(spec: dict[str, Any]) -> int:
    for key in ["estimated_rows", "row_count", "expected_rows"]:
        if key in spec:
            try:
                return int(str(spec[key]).replace(",", "").replace("_", ""))
            except ValueError:
                return 0
    return 0


def should_use_incremental(spec: dict[str, Any], rag_context: str) -> tuple[bool, list[str]]:
    reasons: list[str] = []

    if spec.get("incremental") is True:
        reasons.append("spec sets incremental=true")

    rows = estimated_rows(spec)
    if rows >= LARGE_TABLE_ROW_THRESHOLD:
        reasons.append(f"estimated_rows is {rows:,}, above {LARGE_TABLE_ROW_THRESHOLD:,}")

    text = context_text(spec)
    volume_words = ["huge", "large", "high-volume", "high volume", "append-only", "event-scale"]
    if any(word in text for word in volume_words):
        reasons.append("spec describes the model as large, high-volume, append-only, or event-scale")

    dependencies = {slug(str(dependency)) for dependency in spec.get("dependencies", [])}
    high_volume_dependencies = {
        dependency
        for dependency in dependencies
        if dependency in HIGH_VOLUME_DEPENDENCIES and dependency in rag_context
    }
    if high_volume_dependencies:
        reasons.append(
            "depends on high-volume payment event context: "
            + ", ".join(sorted(high_volume_dependencies))
        )

    return bool(reasons), reasons


def incremental_settings(spec: dict[str, Any]) -> dict[str, Any]:
    domain = infer_domain_key(spec)
    return {
        "unique_key": spec.get("unique_key") or DEFAULT_UNIQUE_KEYS[domain],
        "event_time_column": spec.get("event_time_column") or DEFAULT_EVENT_TIME_COLUMNS[domain],
        "lookback_days": int(spec.get("lookback_days", 3)),
    }


def model_name(spec: dict[str, Any], layer: str) -> str:
    raw_name = slug(str(spec["name"]))
    prefix = LAYER_PREFIXES.get(layer)
    if prefix and not raw_name.startswith(prefix):
        return f"{prefix}{raw_name}"
    return raw_name


def render_config(spec: dict[str, Any], incremental: bool) -> str:
    tags = list(spec.get("tags", []))
    meta = dict(spec.get("meta", {}))

    if spec.get("contains_pii") or "pii" in context_text(spec):
        for tag in ["pii", "restricted", "trust_safety"]:
            if tag not in tags:
                tags.append(tag)
        meta.setdefault("contains_pii", True)
        meta.setdefault("access", "restricted")
        meta.setdefault("trust_safety_review_required", True)

    config_items: list[str] = []
    if incremental:
        settings = incremental_settings(spec)
        config_items.extend(
            [
                "        materialized='incremental'",
                f"        unique_key='{settings['unique_key']}'",
                "        incremental_strategy='merge'",
                "        on_schema_change='sync_all_columns'",
            ]
        )

    if tags:
        rendered_tags = ", ".join(f"'{tag}'" for tag in tags)
        config_items.append(f"        tags=[{rendered_tags}]")

    if meta:
        rendered_meta = ", ".join(
            f"'{key}': {json.dumps(value)}" for key, value in sorted(meta.items())
        )
        config_items.append(f"        meta={{{rendered_meta}}}")

    if not config_items:
        return ""

    return "{{\n    config(\n" + ",\n".join(config_items) + "\n    )\n}}\n\n"


def column_yaml(columns: list[dict[str, Any]], indent: int = 6) -> str:
    spaces = " " * indent
    lines: list[str] = []
    for column in columns:
        name = slug(str(column["name"]))
        description = column.get("description", f"{name} column.")
        lines.append(f"{spaces}- name: {name}")
        lines.append(f"{spaces}  description: {description}")
        tests = column.get("tests", [])
        if tests:
            lines.append(f"{spaces}  tests:")
            for test in tests:
                lines.append(f"{spaces}    - {test}")
    return "\n".join(lines)


def render_select_list(spec: dict[str, Any], source_alias: str) -> str:
    select_expressions = spec.get("select_expressions")
    if select_expressions:
        return ",\n".join(f"        {expression}" for expression in select_expressions)

    columns = spec.get("columns", [])
    if columns:
        return ",\n".join(
            f"        {source_alias}.{slug(str(column['name']))}"
            for column in columns
        )

    return f"        {source_alias}.*"


def render_incremental_filter(event_time_column: str, lookback_days: int, indent: str = "    ") -> str:
    return (
        f"{indent}{{% if is_incremental() %}}\n"
        f"{indent}where {event_time_column} >= (\n"
        f"{indent}    select coalesce(max({event_time_column}), '1900-01-01'::timestamp) from {{{{ this }}}}\n"
        f"{indent}) - interval '{lookback_days} day'\n"
        f"{indent}{{% endif %}}\n"
    )


def render_sql(spec: dict[str, Any], name: str, rag_context: str) -> str:
    incremental, reasons = should_use_incremental(spec, rag_context)
    config = render_config(spec, incremental)
    reason_comment = ""
    if reasons:
        reason_comment = "\n".join(f"-- Incremental reason: {reason}" for reason in reasons) + "\n\n"

    if spec.get("sql"):
        return config + reason_comment + str(spec["sql"]).rstrip() + "\n"

    dependencies = spec.get("dependencies", [])
    source = spec.get("source")
    settings = incremental_settings(spec)

    if dependencies:
        ctes = []
        for dependency in dependencies:
            dep_name = slug(str(dependency))
            incremental_filter = ""
            if incremental and dep_name == slug(str(dependencies[0])):
                incremental_filter = "\n" + render_incremental_filter(
                    settings["event_time_column"],
                    settings["lookback_days"],
                ).rstrip()
            ctes.append(
                f"{dep_name} as (\n\n"
                f"    select * from {{{{ ref('{dep_name}') }}}}"
                f"{incremental_filter}\n\n"
                ")"
            )
        first = slug(str(dependencies[0]))
        select_list = render_select_list(spec, first)
        return (
            config
            + reason_comment
            + f"with {',\n\n'.join(ctes)},\n\n"
            + "final as (\n\n"
            + f"    select\n{select_list}\n"
            + f"    from {first}\n\n"
            + ")\n\n"
            + "select * from final\n"
        )

    if source:
        source_name = source.get("name", "raw_payments")
        table_name = source.get("table", slug(name))
        incremental_filter = ""
        if incremental:
            incremental_filter = "\n" + render_incremental_filter(
                settings["event_time_column"],
                settings["lookback_days"],
            ).rstrip()
        return (
            config
            + reason_comment
            + "with source as (\n\n"
            + f"    select * from {{{{ source('{source_name}', '{table_name}') }}}}"
            + f"{incremental_filter}\n\n"
            + ")\n\n"
            + "select * from source\n"
        )

    return config + reason_comment + "select 1 as placeholder_id\n"


def render_model_yaml(spec: dict[str, Any], name: str, rag_path: Path, rag_context: str) -> str:
    description = spec.get("description", f"Generated model for {name}.")
    columns = spec.get(
        "columns",
        [{"name": "placeholder_id", "description": "Placeholder identifier.", "tests": ["not_null"]}],
    )
    incremental, reasons = should_use_incremental(spec, rag_context)
    meta_lines = [
        "    meta:",
        f"      rag_context: {rag_path.as_posix()}",
    ]
    if incremental:
        settings = incremental_settings(spec)
        meta_lines.extend(
            [
                "      incremental_recommended: true",
                f"      incremental_unique_key: {settings['unique_key']}",
                f"      incremental_event_time_column: {settings['event_time_column']}",
                f"      incremental_lookback_days: {settings['lookback_days']}",
            ]
        )
        if reasons:
            meta_lines.append("      incremental_reasons:")
            meta_lines.extend(f"        - {reason}" for reason in reasons)

    return (
        "version: 2\n\n"
        "models:\n"
        f"  - name: {name}\n"
        f"    description: {description}\n"
        + "\n".join(meta_lines)
        + "\n"
        "    columns:\n"
        f"{column_yaml(columns)}\n"
    )


def render_source_yaml(spec: dict[str, Any]) -> tuple[str, str]:
    source_name = slug(str(spec.get("source_name", spec.get("name", "raw_source"))))
    table_name = slug(str(spec.get("table_name", spec.get("table", source_name))))
    columns = spec.get("columns", [])
    yaml = (
        "version: 2\n\n"
        "sources:\n"
        f"  - name: {source_name}\n"
        f"    description: {spec.get('description', 'Generated source declaration.')}\n"
        "    tables:\n"
        f"      - name: {table_name}\n"
        f"        description: {spec.get('table_description', 'Generated source table.')}\n"
        "        columns:\n"
        f"{column_yaml(columns, indent=10) if columns else '          []'}\n"
    )
    return f"{source_name}__{table_name}.yml", yaml


def write_model(
    spec: dict[str, Any],
    project_root: Path,
    rag_path: Path | None = None,
) -> tuple[list[Path], list[str], Path]:
    rag_context, resolved_rag_path = load_rag_context(project_root, rag_path)
    layer = classify_layer(spec)
    target_dir = project_root / LAYER_DIRS[layer]
    target_dir.mkdir(parents=True, exist_ok=True)
    _, reasons = should_use_incremental(spec, rag_context)

    if layer == "source":
        filename, content = render_source_yaml(spec)
        path = target_dir / filename
        path.write_text(content, encoding="utf-8")
        return [path], reasons, resolved_rag_path

    name = model_name(spec, layer)
    sql_path = target_dir / f"{name}.sql"
    yaml_path = target_dir / f"_{name}.yml"

    sql_path.write_text(render_sql(spec, name, rag_context), encoding="utf-8")
    yaml_path.write_text(render_model_yaml(spec, name, resolved_rag_path, rag_context), encoding="utf-8")
    return [sql_path, yaml_path], reasons, resolved_rag_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate dbt model files from a JSON specification.")
    parser.add_argument("spec", type=Path, help="Path to the JSON model specification.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="dbt project root.")
    parser.add_argument("--rag-path", type=Path, default=None, help="Optional RAG data dictionary path.")
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    written, incremental_reasons, rag_path = write_model(
        spec,
        args.project_root.resolve(),
        args.rag_path,
    )

    print(f"RAG context: {rag_path}")
    print("Generated dbt artifacts:")
    for path in written:
        print(f"- {path}")
    if incremental_reasons:
        print("Incremental materialization recommended/applied:")
        for reason in incremental_reasons:
            print(f"- {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
