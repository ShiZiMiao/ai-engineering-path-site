"""A13 A2 专项迁移映射校验：离线核对迁移映射清单与 A2 实际 schema。

只读两处 A2 源：
- `code/shiguang/track-a/a02/store.py`：`chunks`（chunk_id/doc_id/doc_type/strategy/text/start/end/vector）、
  `index_meta`（key/value）、`chunks_fts`（chunk_id UNINDEXED, tokens）与 `_pack_vector`（`array('d')` BLOB）；
- `code/shiguang/track-a/a02/config.json`：`embed_dim`（256）。

再核对本目录 `fixtures/a2_migration_map.json`：源表→目标表（`a2_chunks`/`a2_index_meta`/`a2_chunk_tokens`）、
`embedding vector(<dim>)`、索引（`embedding` hnsw、`doc_id` btree）、扩展（`vector`、`pgcrypto`）、
迁移 up/down 与版本表、备份、验证查询、回滚与 `verified_on_real_instance=false`。

不连接真实数据库、不安装 PostgreSQL、不引入数据库驱动、不执行迁移、不声称切换完成；
不重跑 A2 评测、不改 A2 数据与读数。夹具是构造示例/测试夹具，不是数据集。
退出码：0 映射与 A2 源码一致且字段齐全；1 不一致或缺失；2 参数/输入错误（文件缺失、非法 JSON）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
A02 = BASE.parent / "a02"
DEFAULT_MAP = BASE / "fixtures" / "a2_migration_map.json"
DEFAULT_OUT = BASE / "out" / "migration_map_check.json"
FIXTURE_NOTICE = "构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经"

# 从 A2 store.py 读到的真实列（动态解析，不硬编码答案）
CHUNKS_COLUMNS_RE = re.compile(r"CREATE TABLE IF NOT EXISTS chunks\s*\((.*?)\);", re.DOTALL)
META_COLUMNS_RE = re.compile(r"CREATE TABLE IF NOT EXISTS index_meta\s*\((.*?)\);", re.DOTALL)
FTS_RE = re.compile(r"CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts\s*USING fts5\((.*?)\)", re.DOTALL)
PACK_RE = re.compile(r"array\.array\(\s*[\"']d[\"']")
REQUIRED_UP = ["create_extension_vector", "create_tables", "backfill_rows_from_sqlite", "create_indexes"]
REQUIRED_DOWN = ["drop_indexes", "drop_tables"]
REQUIRED_VERIFY = ["row_count", "dimension_check", "nearest_neighbor_sample"]
REQUIRED_EXTENSIONS = {"vector", "pgcrypto"}


def parse_a2_schema(store_path: Path, config_path: Path) -> dict[str, Any]:
    """只读解析 A2 的 store.py 与 config.json，返回实际表/列/维度/FTS/向量编码。"""
    store_text = store_path.read_text(encoding="utf-8")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    def cols(pattern: re.Pattern[str]) -> list[str]:
        match = pattern.search(store_text)
        if not match:
            raise ValueError(f"store.py 中找不到期望的建表语句：{pattern.pattern[:60]}")
        names: list[str] = []
        for raw in match.group(1).splitlines():
            line = raw.strip().rstrip(",")
            if not line:
                continue
            names.append(line.split()[0])
        return names

    fts_match = FTS_RE.search(store_text)
    if not fts_match:
        raise ValueError("store.py 中找不到 chunks_fts 虚拟表")
    fts_cols = [part.strip().split()[0] for part in fts_match.group(1).split(",") if part.strip()]
    return {
        "chunks": cols(CHUNKS_COLUMNS_RE),
        "index_meta": cols(META_COLUMNS_RE),
        "chunks_fts": fts_cols,
        "embed_dim": int(config.get("embed_dim", 0)),
        "vector_pack": "array('d')" if PACK_RE.search(store_text) else "",
        "fts5": "fts5" in store_text.lower(),
    }


def check_map(mapping: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    if mapping.get("verified_on_real_instance") is not False:
        problems.append("verified_on_real_instance 必须为 false（离线检查单，未在真实实例验证）")
    source = mapping.get("source_schema")
    if not isinstance(source, dict):
        return problems + ["缺少 source_schema"]
    source_chunks = [str(item).split()[0] for item in source.get("chunks", [])]
    if source_chunks != schema["chunks"]:
        problems.append(f"source_schema.chunks 列名 {source_chunks} 与 A2 实际 {schema['chunks']} 不一致")
    meta_names = [str(item).split()[0] for item in source.get("index_meta", [])]
    if meta_names != schema["index_meta"]:
        problems.append(f"source_schema.index_meta 列名 {meta_names} 与 A2 实际 {schema['index_meta']} 不一致")
    fts_flat = " ".join(str(item) for item in source.get("chunks_fts", []))
    for col in schema["chunks_fts"]:
        if col not in fts_flat:
            problems.append(f"source_schema.chunks_fts 缺少列 {col}")
    if schema["vector_pack"] and schema["vector_pack"] not in str(source.get("vector_encoding", "")):
        problems.append("source_schema.vector_encoding 未写明 array('d') BLOB")
    if str(schema["embed_dim"]) not in str(source.get("vector_encoding", "")):
        problems.append(f"source_schema.vector_encoding 未写明 embed_dim={schema['embed_dim']}")
    if source.get("meta_key") != "chunk_count":
        problems.append("source_schema.meta_key 应为 chunk_count")

    target = mapping.get("target_schema")
    if not isinstance(target, dict):
        return problems + ["缺少 target_schema"]
    for expected_source, target_name in (
        ("chunks", "a2_chunks"),
        ("index_meta", "a2_index_meta"),
        ("chunks_fts", "a2_chunk_tokens"),
    ):
        item = target.get(target_name)
        if not isinstance(item, dict) or item.get("source") != expected_source:
            problems.append(f"target_schema.{target_name}.source 应为 {expected_source}")
    chunks_cols = " ".join(str(c) for c in (target.get("a2_chunks") or {}).get("columns", []))
    if f"embedding vector({schema['embed_dim']})" not in chunks_cols:
        problems.append(f"target_schema.a2_chunks 缺少 embedding vector({schema['embed_dim']})")
    for col in schema["chunks"]:
        if col == "vector":
            continue
        if col not in chunks_cols:
            problems.append(f"target_schema.a2_chunks 缺少源列 {col}")

    if mapping.get("target_engine") != "postgresql+pgvector":
        problems.append("target_engine 应为 postgresql+pgvector")
    connection = mapping.get("connection") or {}
    for ref in ("dsn_ref", "password_ref"):
        value = str(connection.get(ref, ""))
        if not value.startswith("env:"):
            problems.append(f"connection.{ref} 必须使用 env: 引用名")

    migration = mapping.get("migration") or {}
    if set(REQUIRED_UP) - set(migration.get("up_steps", [])):
        problems.append("migration.up_steps 缺少步骤")
    if set(REQUIRED_DOWN) - set(migration.get("down_steps", [])):
        problems.append("migration.down_steps 缺少步骤")
    if not migration.get("version_table"):
        problems.append("migration.version_table 为空")

    extensions = {str(e).lower() for e in mapping.get("extensions", [])}
    if {e.lower() for e in REQUIRED_EXTENSIONS} - extensions:
        problems.append("extensions 缺少 vector 或 pgcrypto")
    index_cols = {str(item.get("column", "")).lower() for item in mapping.get("indexes", []) if isinstance(item, dict)}
    if not {"embedding", "doc_id"} <= index_cols:
        problems.append("indexes 未覆盖 embedding 与 doc_id")
    backup = mapping.get("backup") or {}
    if (
        backup.get("before_migration") is not True
        or not backup.get("restore_command_ref")
        or backup.get("verified") is not True
    ):
        problems.append("backup 需声明迁移前备份、恢复步骤引用与已验证")
    if set(REQUIRED_VERIFY) - set(mapping.get("verify", [])):
        problems.append("verify 缺少 row_count / dimension_check / nearest_neighbor_sample")
    rollback = mapping.get("rollback") or {}
    for key in ("trigger", "keep_old_store", "switch_back_ref", "data_reconcile"):
        if not rollback.get(key):
            problems.append(f"rollback 缺少 {key}")
    if rollback.get("keep_old_store") is not True:
        problems.append("rollback.keep_old_store 应为 true")
    return problems


def run_check(map_path: str | Path = DEFAULT_MAP, a02_dir: str | Path = A02) -> dict[str, Any]:
    map_file = Path(map_path)
    a02 = Path(a02_dir)
    if not map_file.exists():
        raise FileNotFoundError(f"迁移映射清单不存在：{map_file}")
    store_path = a02 / "store.py"
    config_path = a02 / "config.json"
    if not store_path.exists() or not config_path.exists():
        raise FileNotFoundError(f"未找到 A2 源文件：{store_path} 或 {config_path}")
    mapping = json.loads(map_file.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict):
        raise ValueError("迁移映射清单顶层必须是 JSON 对象")
    schema = parse_a2_schema(store_path, config_path)
    problems = check_map(mapping, schema)
    return {
        "command": "migration_map_check",
        "status": "fail" if problems else "pass",
        "problems": problems,
        "a02_schema": schema,
        "mapping_file": str(map_file),
        "note": "只核对离线映射与 A2 源码一致；不连接真实数据库、不安装 PostgreSQL、不执行迁移、不声称切换完成",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A13 A2 专项迁移映射校验（离线，不连接真实数据库）")
    parser.add_argument("--map", default=str(DEFAULT_MAP), help="迁移映射清单 JSON（构造示例）")
    parser.add_argument("--a02-dir", default=str(A02), help="A2 源目录（只读）")
    parser.add_argument("--out", default=None, help="可选：结果 JSON 写到该路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_check(args.map, args.a02_dir)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
