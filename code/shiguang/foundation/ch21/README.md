# ch21 SQL 与数据库参考实现

## 1. 这是什么

`code/shiguang/foundation/ch21/` 是第 21 章的参考实现：把第 20 章的订单/商品 CSV 装进一个 SQLite 教学库，用 SQL 回答“各品类成交额、每个品类的前几名、每行占多少”，并演示表、键、约束和事务。

- `orders.csv`：从 ch20 复制，60 行原始明细；同一份合成教学样本。
- `products.csv`：从 ch20 复制，8 行商品表；字段仍是 `item_id`、`title`、`price`、`condition`、`category`。
- `schema.sql`：`products`、`orders`、`order_items` 三张表、索引和 `v_order_lines` 视图。
- `make_db.py`：读 CSV、清洗入库、建库；默认写 `shiguang.db`。
- `main.py`：命令行查询入口；SQL 放在 `queries/`。
- `queries/`：基础查询、分组、连接、窗口函数、约束实验、join 计数；`main.py` 按语句加载。
- `practice.py`：5 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与 schema

数据与 `docs/case-shiguang.md` §6.3 同源；第 21 章的 SQLite 存储表示登记在 §6.4。

| 项 | 设定 |
|---|---|
| 名称 | 第 21 章 SQLite 教学库 |
| 来源 | 第 20 章 `orders.csv` / `products.csv`，同一组合成教学样本 |
| 规模 | `orders` 44 行、`order_items` 56 行、`products` 8 行；`v_order_lines` 56 行 |
| 明细状态 | 已完成 44、已取消 6、退款中 4、未知 2 |
| 订单状态 | 已完成 32、已取消 6、退款中 4、未知 2 |
| 金额 | 按状态 8060 / 970 / 1075 / 150；仅“已完成”8060 是成交额教学口径 |
| 未匹配 | 2 行 `SP099`，金额合计 150；商品表没有该商品 |
| 业务键 | `orders.order_id`；明细 `(order_id, item_id)` |
| 外键 | `order_items.order_id → orders.order_id`；`item_id` 不加外键 |
| 边界 | 合成数据，无真实个人信息；不是平台真实订单/规模；SQLite 不是生产多用户库 |

口径：

- `orders.csv` 仍是 §6.3 的 5 字段样本；拆表只发生在 SQLite。
- `products.price` 是原始文本（如 `300元`、`面议`）；`order_items.unit_price` 是清洗后的数值（元）。两者不是同一字段，不要求一致。
- `status='未知'` 是清洗标签，不是平台状态。
- 同一 `order_id` 的明细状态必须一致；`make_db.py` 会断言，冲突直接报错。
- `v_order_lines` 用 `LEFT JOIN products`，`SP099` 的 `category` 为 NULL；查询层用 `COALESCE(category, '未匹配')` 显示。`未匹配` 只是查询标签，不写进 `products`。
- 样本没有 `created_at`；累计按 `order_id`、`item_id` 排序，编号顺序不是业务时间；本章和第 22 章都不做时间趋势。
- 数据卡与边界以 `docs/case-shiguang.md` §6.3/§6.4 为准。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时只用标准库 `sqlite3`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI 未验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch21` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch21
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 建库与运行

```powershell
python make_db.py
python main.py status
python main.py category
python main.py top
python main.py share
python main.py running
python main.py join
python main.py schema
python main.py export
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

第一次建库用 `python make_db.py`；如果 `shiguang.db` 已存在，或改了 `schema.sql`/视图/约束，用 `python make_db.py --force` 重建。`--force` 会删除并重写 `shiguang.db`，不会动两份 CSV。

`main.py` 的 status/category/top/share/running/join 从 `queries/*.sql` 按语句加载；`basic` 执行 `01_basic.sql`。SQL 以 `queries/` 为唯一源，改 `.sql` 再重建库/重跑命令即可，不再在 `main.py` 里复制一份。

`make_db.py` 的关键输出：

```text
raw_rows = 60
clean_rows = 56
duplicate_rows = 4
missing_price_or_quantity = 5
unknown_status = 2
orders = 44
order_items = 56
products = 8
unmatched_item_rows = 2
```

`main.py status`：

```text
status | lines | amount_lines | orders | amount_sum
-------+-------+--------------+--------+-----------
已完成 | 44 | 39 | 32 | 8060.0
已取消 | 6 | 6 | 6 | 970.0
退款中 | 4 | 4 | 4 | 1075.0
未知 | 2 | 2 | 2 | 150.0
```

`amount_sum` 是该状态的金额合计，不是都叫 GMV；只有已完成 8060 是成交额教学口径，970/1075/150 不是 GMV。

`main.py category`：

```text
category | lines | orders | gmv | line_share
---------+-------+--------+------+-----------
数码 | 20 | 19 | 5760.0 | 0.357
家具 | 13 | 13 | 1440.0 | 0.232
生活用品 | 14 | 14 | 610.0 | 0.25
未匹配 | 2 | 2 | 150.0 | 0.036
图书 | 7 | 7 | 100.0 | 0.125
```

`main.py top`（每组前 2，共 8 行）：

```text
category | item_id | gmv | rn
---------+---------+-----+---
数码 | SP003 | 3360.0 | 1
数码 | SP001 | 1680.0 | 2
家具 | SP007 | 1000.0 | 1
家具 | SP006 | 440.0 | 2
生活用品 | SP002 | 450.0 | 1
生活用品 | SP005 | 160.0 | 2
图书 | SP004 | 100.0 | 1
未匹配 | SP099 | 150.0 | 1
```

`main.py join` 的关键输出：

```text
inner_rows | left_rows | view_rows
-----------+-----------+----------
54 | 56 | 56
```

未匹配两行是 `O0031`、`O0032`，商品编号 `SP099`。`view_rows` 是 `v_order_lines` 当前行数；把视图从 `LEFT JOIN` 改成 `JOIN` 并重建后，它会从 56 变成 54。

`main.py schema` 打印 `PRAGMA table_info(products/orders/order_items)` 和 `PRAGMA foreign_key_list(order_items)`；`table_info` 的 `pk`/`notnull` 用来核对主键和非空，`foreign_key_list` 的 `table`/`from`/`to` 用来看外键方向。

`main.py export` 写 `exports/category_summary.csv` 与 `exports/top_items.csv`，`exports/` 不进 Git。

## 6. 测试与工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_practice.py` 的 5 条练习测试默认 skip；填完 `practice.py` 的一个 TODO，就去掉对应测试的 skip。

测试覆盖：

- 表行数、明细/订单状态计数、未匹配 2 行、成交额 8060；
- 状态聚合、`COUNT(*)` vs `COUNT(amount)`、条件聚合、品类汇总；
- inner 54 / left 56、`SP099`、三表连接；
- 每组前 N、占比、累计、`ROW_NUMBER`/`RANK`/`DENSE_RANK`；
- 主键 NULL、外键、`CHECK`、事务回滚；
- NULL 比较、JOIN 放大、整除、字符串尾部空格。

## 7. 文件与边界

```text
ch21/
├── orders.csv
├── products.csv
├── schema.sql
├── make_db.py
├── main.py
├── queries/
├── practice.py
├── tests/
├── requirements.txt
├── pyproject.toml
├── README.md
├── CHECKLIST.md
├── review-record.md
├── .gitignore
└── .github/workflows/ci.yml
```

目录内的 `.github/workflows/ci.yml` 是独立 workflow；本书仓库的入口是根 `.github/workflows/ch21.yml`。

- 本章不教 PostgreSQL/MySQL 专有语法、SQLAlchemy/ORM、数据库运维、分库分表、完整规范化理论；这些在方向册/后续章节。
- 索引只讲概念 + 一条 `CREATE INDEX`；`EXPLAIN QUERY PLAN`、复合索引、窗口帧是 L3 选做。
- SQLite 是单文件、单写者；不要把 `shiguang.db` 放网络共享盘当多人生产库。生产用 PostgreSQL/MySQL，SQL 语法大部分相通，差异在类型、并发、权限、扩展。
- 金额用 `REAL` 只适合教学；生产用整数分或数据库的 `DECIMAL/NUMERIC`。
- 本章数据只有 60 行，不写性能结论；L3 选做才做 10 万行生成与计划对照，不承诺倍率。
- `shiguang.db`、`exports/` 是运行产物，不进 Git。
