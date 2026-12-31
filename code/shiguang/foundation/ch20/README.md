# ch20 Pandas 参考实现

## 1. 这是什么

`code/shiguang/foundation/ch20/` 是第 20 章的参考实现：把一份合成的订单明细从 CSV 读进 DataFrame，处理缺失、重复、类型和脏键，用 `groupby` 按状态汇总，用 `merge` 接上商品品类，最后产出清洗表和品类汇总。

- `orders.csv`：合成的脏订单表，60 行原始明细，56 条唯一业务键。
- `products.csv`：8 行商品表，从 ch19 复制，与 ch19 逐字节一致；字段仍是 `item_id`、`title`、`price`、`condition`、`category`。
- `make_orders.py`：生成订单样本；`seed=42`，合成数据，不连接平台后台。
- `load.py`：按文本读 CSV，检查列名。
- `clean.py`：键规范化、按业务键去重、金额/数量转换、状态缺失标记、`amount` 派生。
- `group.py`：按状态聚合，对照 `size`/`count`/`sum`/`mean`/`nunique`。
- `merge_demo.py`：inner/left 对照、`validate`/`indicator`、未匹配、按品类汇总。
- `pipeline.py`：端到端管线；写 `exports/clean_orders.csv` 和 `exports/summary_by_category.csv`。
- `main.py`：命令行入口。
- `practice.py`：练习起点，4 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章不访问网络，不需要 API key，不需要 GPU。

## 2. 数据说明（非正式数据卡）

| 项 | 设定 |
|---|---|
| 名称 | 第 20 章订单表教学样本 |
| 来源 | `make_orders.py` 运行时生成；`seed=42`；提交的 `orders.csv` 是同一组行 |
| 规模 | 60 行原始明细；按 `(order_id, item_id)` 规范化后 56 行 |
| 字段 | `order_id`（字符串，如 `O0001`）、`item_id`（`SPxxx`，含少量不匹配）、`quantity`（整数）、`unit_price`（数值，元）、`status`（已完成/已取消/退款中） |
| 缺失 | `unit_price` 3 行、`quantity` 2 行、`status` 2 行；清洗时保留并计数 |
| 重复 | 规范化后有 4 行重复；按业务键保留第一条 |
| 未匹配 | 2 行 `SP099` 不在商品表；left merge 后记“未匹配” |
| 状态分布 | 清洗后：已完成 44 行、已取消 6 行、退款中 4 行、未知 2 行 |
| 许可 | 合成数据，无真实个人信息；仅用于本书教学 |
| 边界 | 不是平台真实订单/真实规模，不对应平台真实月份；成交额/客单价是教学口径，不是平台财务规则；不作为 P1 真实定价依据 |

口径：

- 原始导出允许少量文本脏值（如 `¥180`、`2件`、前后空格）；清洗后 `unit_price` 是数值（元）、`quantity` 是数值；这不是新增字段。
- `unit_price` 清洗后是数值（元），与 `products.csv` 的 `price` 原始文本不是同一个字段；两张表的价格不要求一致。
- 成交额只算 `status == "已完成"` 且 `unit_price`、`quantity` 都齐全的行。
- 清洗阶段报告三类计数：价格或数量缺失、状态未知、业务键重复（另带 `raw_rows`/`clean_rows`）；`pipeline` 在 merge 后补第四类 `item_id` 未匹配。
- 品类汇总的 `line_share` 分母是清洗后全部明细行（56），不是只算成交行；表里会写明。
- 数据设定登记在 `docs/case-shiguang.md` §6.3。
- 重跑 `python make_orders.py` 会重写 `orders.csv`；提交版对含空格字段加了引号，脚本写出的引号可能不同，解析后的数据一致。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装 pandas 需要联网一次；运行时不联网。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux 未验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch20` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch20
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py inspect
python main.py clean
python main.py group
python main.py merge
python main.py pipeline
```

`inspect` 的关键输出（`status_raw` 会列出带空格和缺失的原始值，这里只列关键行）：

```text
shape = (60, 5)
columns = ['order_id', 'item_id', 'quantity', 'unit_price', 'status']
dtypes = object / object / object / object / object
missing_raw = {'order_id': 0, 'item_id': 0, 'quantity': 2, 'unit_price': 3, 'status': 2}
duplicate_keys_raw = 2
duplicate_keys_normalized = 4
```

`clean` 的关键输出：

```text
report = {'raw_rows': 60, 'duplicate_rows': 4, 'clean_rows': 56, 'missing_price_or_quantity': 5, 'unknown_status': 2}
dtypes_after = {'order_id': 'string', 'item_id': 'string', 'quantity': 'float64', 'unit_price': 'float64', 'status': 'string', 'amount': 'float64'}
```

`group` 的确定性输出：

```text
status  lines  amount_count  orders  amount_sum  amount_mean
已完成  44     39            32      8060.0      206.666667
已取消  6      6             6       970.0       161.666667
退款中  4      4             4       1075.0      268.750000
未知    2      2             2       150.0       75.000000
```

`merge` 的确定性输出：

```text
clean_rows = 56
inner_rows = 54
left_rows = 56
merge_counts = {'both': 54, 'left_only': 2, 'right_only': 0}
unmatched_item_ids = ['SP099']
```

`_merge` 是 Categorical，`value_counts()` 会把零计数的 `right_only` 也列出 0；不是多了一行。

`pipeline` 的确定性输出：

```text
report = {'raw_rows': 60, 'duplicate_rows': 4, 'clean_rows': 56, 'missing_price_or_quantity': 5, 'unknown_status': 2, 'unmatched_item_rows': 2}
summary =
category  lines  orders  gmv     line_share
数码      20     19      5760.0  0.357143
家具      13     13      1440.0  0.232143
生活用品  14     14      610.0   0.250000
未匹配    2      2       150.0   0.035714
图书      7      7       100.0   0.125000
wrote .../exports/clean_orders.csv
wrote .../exports/summary_by_category.csv
```

表注：`lines` 含所有状态；`gmv` 只含 `已完成` 且价格、数量齐全的行；`line_share` 的分母是清洗后全部 56 行；`orders` 是品类内唯一订单数（含所有状态），跨品类不可相加；成交订单数需先筛 `已完成` 再 `nunique`。`exports/` 是运行产物，不进 Git。

## 6. 测试与工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_practice.py` 的 4 条练习测试默认 skip；填完 `practice.py` 的一个 TODO，就去掉对应测试的 skip。`tests/test_pitfalls.py` 覆盖坑 2（先去重后规范化）与坑 4（链式赋值不改原表、`.loc` 修复）的最小复现。

## 7. 文件与边界

```text
ch20/
├── orders.csv
├── products.csv
├── make_orders.py
├── load.py
├── clean.py
├── group.py
├── merge_demo.py
├── pipeline.py
├── main.py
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

目录内的 `.github/workflows/ci.yml` 是独立 workflow：把 `ch20/` 的内容作为仓库根（含 `.github/`）复制时可直接用；本书仓库的入口是根 `.github/workflows/ch20.yml`。

- 本章不教 SQL（第 21 章）、不画图（第 22 章）、不教缺失机制/特征工程/数据卡（第 28 章）、不教模型评估（第 29 章）。
- `merge` 只讲本章用到的 inner/left、`validate`、`indicator`；`concat`/`pivot_table` 只在选做/L3。
- 性能：本章主数据只有 60 行，不写性能结论；L3 选做才用 10 万行生成样本，且只报本机单次结果。
- 订单数据是合成教学样本，不是平台真实订单/规模；不要把它当成 P1 的真实定价数据。
