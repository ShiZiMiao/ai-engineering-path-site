# ch21 代码 review record

- 日期：2026-12-11
- 范围：`code/shiguang/foundation/ch21/` 的 schema、入库脚本、查询 CLI、测试、README/CHECKLIST
- 结论：评审通过（试读确认 6 项）；目标 SQL 已在内存库实测，完整 `pytest`/`ruff`/`compileall` 仍以复核环境为准。

## 1. 意图

把第 20 章的 60 行订单样本装进 SQLite，保留 56 条明细、44 个订单、2 行 `SP099` 未匹配；用 SQL 复现第 20 章的清洗/分组/连接结果，并演示主键、外键、约束、事务、窗口函数。

## 2. 我改了什么

- 新增 `orders.csv`、`products.csv`（从 ch20 复制；商品表列名 `price`）。
- 新增 `schema.sql`：`products`、`orders`、`order_items`、`v_order_lines`、`idx_order_items_item_id`；`item_id`/`order_id` 显式 `PRIMARY KEY NOT NULL`。
- 新增 `make_db.py`：清洗、去重、拆表、入库、完整性检查；加 logging；建库报告仍走 stdout。
- 新增 `main.py`：status/category/top/share/running/join/basic/schema/export/check/schema-lab/rollback/query/explain；SQL 从 `queries/*.sql` 加载，不再复制大段 SQL 常量。
- 新增 `queries/01_basic.sql`–`06_join_counts.sql`；`06` 提供 inner/left/view 行数。
- 新增 `practice.py` 与 `tests/`；新增 `test_primary_key_rejects_null`。
- 新增 README、CHECKLIST、本记录、CI。
- `requirements.txt` 锁定 `pytest==9.0.3`、`ruff==0.14.0`，与 ch20 一致。

## 3. 我跑了什么

本机命令（待运行）：

```powershell
python make_db.py
python main.py status
python main.py category
python main.py top
python main.py join
python main.py schema
python main.py export
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

静态检查（已做）：

- `cmp`：`orders.csv`、`products.csv` 与 ch20 逐字节一致。
- 代码栅栏成对；Python 行宽不超过 100；无 `price_text`。
- 人工核对计数：`orders` 44、`order_items` 56、`products` 8；明细状态 44/6/4/2；订单状态 32/6/4/2；按状态金额 8060/970/1075/150（仅 8060 为成交额）。
- 人工核对：`products.price` 与 `order_items.unit_price` 分开；`SP099` 保留；`item_id` 不加外键；`v_order_lines` 用 `LEFT JOIN products`；没有 `created_at`；PK 列有 `NOT NULL`。

## 4. 我查了什么

- 试读确认：主键 NULL 两条插入均报 `NOT NULL constraint failed`；状态表输出 `amount_sum`；`--force` 重建可用；`view_rows` 56→54；`main.py schema` 输出 `table_info`/`foreign_key_list`；§2 `LIKE` 与 §4 JOIN 放大例子可运行。
- 静态核对：主键 NULL 问题；SQLite 非 `INTEGER` 主键需显式 `NOT NULL`；`test_primary_key_rejects_null` 覆盖 `orders.order_id` 与 `products.item_id`。
- 静态核对：状态表列名改为 `amount_sum`，避免把取消/退款/未知的金额叫 GMV。
- 静态核对：`main.py` 从 `queries/*.sql` 加载 SQL；`join` 增加 `view_rows`；`schema` 打印 `PRAGMA table_info`/`foreign_key_list`。
- 静态核对：`PRAGMA foreign_keys` 必须在事务外设置，正文已写明。
- 待核对：SQLite 窗口函数版本、`CHECK` 遇 NULL、Python `sqlite3` 事务语义；以本机与官方文档为准。

## 5. 发现与残余风险

- 未运行完整 pytest/ruff/compileall；不能签 G2/G6。
- macOS/Linux/CI 未验证；Windows 优先。
- `top` 每组前 2 共 8 行（数码 3 个商品只取 2，图书/未匹配各 1）。
- `main.py rollback` 使用固定 `O9997`；在干净库上运行；若重复运行需先 `python make_db.py --force`。
- 金额 `REAL` 只适合教学；生产用整数分或 `DECIMAL/NUMERIC`。
- 图 21.1 未做 Mermaid 视觉检查。

## 6. 结论

代码结构、数据口径和查询结果已按任务书与第 1 轮审核落地；运行验证待完成。未跑的命令不写成“通过”。
