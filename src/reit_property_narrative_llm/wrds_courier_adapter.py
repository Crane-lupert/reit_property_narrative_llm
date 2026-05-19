"""WRDS courier adapter — 5-schema read-only DuckDB wrapper for REIT property research.

Schemas (CLAUDE.md §3):
- crsp_a_stock: dsf + msf + dsenames (REIT equity returns + SIC mapping)
- comp_na_daily_all: company + names + funda (GICS REIT subsector 60101010-60101040)
- comp_segments_hist_daily: wrds_segmerged (property-type segment exposure cross-check)
- wrdsapps_subsidiary: REIT subsidiary property-holding LLC mapping
- tr_ibes: det_epsus + statsumu (analyst FFO/NAV consensus + revision)

USAGE 5-step check per schema (epa_enforcement_llm lesson):
1. SHOW TABLES — table exists
2. DESCRIBE — columns expected
3. SELECT 1 LIMIT — row access
4. count check — non-empty
5. sample row — schema sane

P0-K3 mechanical kill on any USAGE failure.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_COURIER_SRC = Path("e:/wrds-data-courier/src")
if str(_COURIER_SRC) not in sys.path:
    sys.path.insert(0, str(_COURIER_SRC))


def _import_courier():
    from wrds_courier_client import (
        describe_table,
        list_schemas,
        open_db,
        query,
        schema_info,
    )
    return describe_table, list_schemas, open_db, query, schema_info


REIT_SIC_CODE = 6798

REQUIRED_SCHEMAS: dict[str, list[str]] = {
    "crsp_a_stock": ["dsf", "msf", "dsenames"],
    "comp_na_daily_all": ["company", "names", "funda"],
    "comp_segments_hist_daily": ["wrds_segmerged"],
    "wrdsapps_subsidiary": ["wrds_subsidiary"],
    "tr_ibes": ["det_epsus", "statsumu"],
}


def resolve(schema: str, table: str) -> str:
    return f"{schema}.{table}"


def usage_check(schema: str, table: str) -> dict[str, Any]:
    """5-step USAGE check on (schema, table). Returns diagnostic dict.

    On any failure, `ok=False` and `error` carries the first failure string.
    Caller raises P0-K3 if any required table returns ok=False.
    """
    fq = resolve(schema, table)
    result: dict[str, Any] = {"fq": fq, "ok": False, "error": None}
    try:
        describe_table, _list_schemas, _open_db, query, _schema_info = _import_courier()
        meta = query(
            f"SELECT table_name FROM information_schema.tables "
            f"WHERE table_schema = '{schema}' AND table_name = '{table}'"
        )
        if meta is None or len(meta) == 0:
            result["error"] = f"table {fq} not visible in information_schema"
            return result
        cols = describe_table(fq)
        if cols is None or len(cols) == 0:
            result["error"] = f"DESCRIBE {fq} returned empty"
            return result
        sample = query(f"SELECT * FROM {fq} LIMIT 1")
        if sample is None or len(sample) == 0:
            result["error"] = f"SELECT 1 from {fq} empty"
            return result
        cnt = query(f"SELECT COUNT(*) AS n FROM {fq}")["n"].iloc[0]
        if int(cnt) == 0:
            result["error"] = f"{fq} row count 0"
            return result
        result.update({"ok": True, "n_rows": int(cnt), "n_cols": len(cols)})
        return result
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result


def usage_check_all() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for schema, tables in REQUIRED_SCHEMAS.items():
        for table in tables:
            out[f"{schema}.{table}"] = usage_check(schema, table)
    return out


def all_ok(usage_map: dict[str, dict[str, Any]]) -> bool:
    return all(v.get("ok") for v in usage_map.values())


def query_courier(sql: str):
    _, _, _, query, _ = _import_courier()
    return query(sql)


__all__ = [
    "REIT_SIC_CODE",
    "REQUIRED_SCHEMAS",
    "all_ok",
    "query_courier",
    "resolve",
    "usage_check",
    "usage_check_all",
]
