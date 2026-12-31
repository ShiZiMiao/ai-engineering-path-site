# ch21 交付检查清单

> 运行后把剩余 `[ ]` 勾上；未跑的命令不勾、不写“通过”。`[x]` 中包含试读在内存库的实测项。

## 数据与 schema

- [x] `orders.csv`、`products.csv` 与 ch20 逐字节一致（`cmp` 已过）。
- [ ] `orders` 44 行、`order_items` 56 行、`products` 8 行、`v_order_lines` 56 行。
- [ ] 明细状态 44/6/4/2；订单状态 32/6/4/2；按状态金额 8060/970/1075/150（仅 8060 为成交额）。
- [x] `products` 列名是 `price`；`price` 与 `unit_price` 分开。
- [x] `SP099` 两行保留；inner 54 / left 56；未匹配金额 150。
- [x] 没有 `created_at`；累计说明“编号不是时间”。
- [x] `未知` 只是清洗标签；同一 `order_id` 状态一致由入库断言保证。
- [x] 主 schema 没有 `status_codes`。
- [x] `orders.order_id`、`products.item_id` 是 `PRIMARY KEY NOT NULL`；`test_primary_key_rejects_null` 覆盖 NULL。

## 代码与测试

- [x] 第二次建库用 `python make_db.py --force` 能删除旧库并重建（试读实测）。
- [x] `python main.py status` 输出 44/39/32/8060，列名是 `amount_sum`（试读实测）。
- [ ] `python main.py category` 输出 5760/1440/610/150/100。
- [ ] `python main.py top` 输出 8 行；`share`、`running` 可跑。
- [x] `python main.py join` 输出 inner 54 / left 56 / view_rows 56；视图改 JOIN 后 view_rows=54（试读实测）。
- [x] `python main.py schema` 输出 `PRAGMA table_info`/`foreign_key_list`（试读实测）。
- [ ] `python main.py export` 写两份 CSV；`exports/` 不在 Git。
- [ ] `python -m pytest -q` 通过；`test_practice.py` 默认 5 条 skip。
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .` 通过。
- [ ] `shiguang.db`、`exports/`、`.venv/`、`__pycache__/` 未进 Git。

## 文档与边界

- [x] README 写实际命令、预期输出、数据卡引用 §6.3/§6.4；`--force` 重建步骤已补。
- [x] README 写 SQLite 单写者、SQL 方言、金额 `REAL`、性能不承诺。
- [x] SQL 以 `queries/*.sql` 为唯一源；`main.py` 按语句加载。
- [ ] 图 21.1 Mermaid ER 已做视觉检查；失败时有静态替代。
- [x] `_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、`docs/case-shiguang.md` §6.4 已同步。
- [x] `published.txt`/`_quarto-publish.yml` 未改。
- [x] review record 写清已验证/未验证；未跑的命令不写“通过”。
