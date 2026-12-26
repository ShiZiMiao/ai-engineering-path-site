"""B1 只读派生视图：运行时只读 §6.12 买家 90 天行为表。

派生视图，来源 §6.12，不改源；教学运行产物。
不落盘源数据、不发布、不写入 published.txt、不作为验收标准答案。
"""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path
from typing import Any

SEED = 2032
N_ROWS = 600
EXPECTED_COLUMNS = [
    "user_id",
    "orders_90d",
    "gmv_90d",
    "views_90d",
    "active_days_90d",
    "days_since_last_active",
    "return_rate",
    "category_count",
]
FEATURE_COLUMNS = EXPECTED_COLUMNS[1:]

ROOT = Path(__file__).resolve().parents[4]
CH32_DATA = ROOT / "code" / "shiguang" / "foundation" / "ch32" / "data.py"
ORDERS_CSV = ROOT / "code" / "shiguang" / "foundation" / "ch20" / "orders.csv"


def _load_ch32_module() -> Any:
    """按文件路径只读加载基础册第 32 章生成器；不复制、不改源。"""
    if not CH32_DATA.exists():
        raise FileNotFoundError(f"找不到基础册第 32 章生成器：{CH32_DATA}；请确认书中代码目录完整后再运行。")
    spec = importlib.util.spec_from_file_location("shiguang_ch32_data", CH32_DATA)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载生成器模块：{CH32_DATA}")
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("shiguang_ch32_data", module)
    try:
        spec.loader.exec_module(module)
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            f"加载基础册第 32 章生成器缺少依赖（{exc.name}）；"
            "请在 code/shiguang/track-b/b01 下执行 python -m pip install -r requirements.txt"
            "（含 numpy/pandas，与基础册第 32 章一致）。"
        ) from exc
    if not hasattr(module, "generate_users"):
        raise AttributeError(f"{CH32_DATA} 没有 generate_users；请勿改用其他实现。")
    return module


def load_view() -> Any:
    """只读派生 §6.12 视图：返回 600 行、user_id + 7 个行为列的副本。

    - 不接收、不返回隐藏标签（生成组/注入异常）；
    - 不新增字段/ID/seed/切分/标签；
    - 不写入任何数据文件。
    """
    module = _load_ch32_module()
    df, _truth = module.generate_users(seed=SEED)
    columns = list(df.columns)
    if columns != EXPECTED_COLUMNS:
        raise ValueError(f"§6.12 字段变化：期望 {EXPECTED_COLUMNS}，实际 {columns}")
    if len(df) != N_ROWS:
        raise ValueError(f"§6.12 行数变化：期望 {N_ROWS}，实际 {len(df)}")
    return df.copy()


def to_rows(df: Any) -> list[dict[str, str]]:
    """把只读视图转成检查函数可用的字符串行；不修改 df。"""

    def _cell(value: Any) -> str:
        if isinstance(value, bool):
            return str(value)
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    rows: list[dict[str, str]] = []
    for rec in df.to_dict(orient="records"):
        rows.append({k: _cell(v) for k, v in rec.items()})
    return rows


def load_orders_readonly() -> list[dict[str, str]]:
    """可选：只读 §6.3 订单表，仅作单表清洗对照；不 join、不对账、不合并。"""
    if not ORDERS_CSV.exists():
        raise FileNotFoundError(f"找不到 §6.3 订单样本：{ORDERS_CSV}")
    lines = ORDERS_CSV.read_text(encoding="utf-8").splitlines()
    lines = [line for line in lines if line.strip()]
    reader = csv.DictReader(lines)
    return [{k: (v if v is not None else "") for k, v in row.items()} for row in reader]


def has_date_column(columns: list[str]) -> bool:
    """§6.12 无日期列：检查列名中是否有日期/时间语义。"""
    lowered = {c.lower() for c in columns}
    return any(("date" in c) or ("time" in c) or c in {"ts", "day", "month"} for c in lowered)
