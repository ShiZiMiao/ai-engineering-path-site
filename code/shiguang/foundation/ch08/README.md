# ch08 算法基础（查重、排序、双指针、滑窗、二分、递归）

- Python：3.12；不是 3.12 用 `py -3.12 main.py`
- 环境：在 `ch08` 建自己的 `.venv`（步骤回第 2 章 §5）；运行 `main.py`/`benchmark.py` 不需要第三方包；跑测试需要 pytest，工程检查需要 ruff
- 运行：本书示例在 `code/shiguang/foundation/ch08`；复制到自己的练习目录（如 `D:\shiguang\ch08`）后，按下面的命令运行
- 输入：`products.csv`，5 列：`item_id,title,price,condition,category`；8 行数据，SP007 价格为“面议”
- 输出：终端摘要；benchmark 增长表；测试结果
- 数据：教学合成表；机械键盘 300、九成新来自案例；其余价格为教学合成值
- 边界：只处理 UTF-8 CSV；价格支持 `300元`、`￥300`、`1,299元`；`面议` 和无法解析的价格跳过并记录；滑窗假设价格非负

## 首次运行

```powershell
cd D:\shiguang\ch08
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python benchmark.py
python -m pytest -q
```

激活被策略拦住时，把 `python -m pip install -r requirements.txt`、`python main.py`、`python benchmark.py`、`python -m pytest -q` 里的 `python` 换成 `.\.venv\Scripts\python.exe`。`requirements.txt` 里有 pytest 和 ruff；运行 `main.py`/`benchmark.py` 本身不需要它们。

## 代码结构

| 文件 | 职责 |
|---|---|
| `algorithms.py` | 查重、配对、滑窗、二分、归并、递归；只接收列表 |
| `data.py` | 读 CSV，保留 5 字段原始记录，记录缺字段行 |
| `benchmark.py` | 生成 500–4000 条互不重复标题，测两层循环和 set |
| `main.py` | 解析价格、派生标题/价格列表、串起六个演示 |
| `test_algorithms.py` | 12 条测试：边界、重复、空表、无解 |
| `products.csv` | 从 `ch07` 复制的 8 行主表 |

`data.py` 返回 `(records, skipped)`：`records` 是 5 字段 dict，`price` 保留原始文本；`skipped` 记录缺字段行。`main.py` 用最小 `parse_price`/`price_value` 解析价格，面议行进入跳过列表；算法函数只接收 `titles`/`prices` 列表。

## 预期结果

```text
读取 8 行，有效 7 件，跳过 1 行
平均挂牌价：174.14 元
重复标题：无
价格排序：25.0 45.0 80.0 120.0 199.0 300.0 450.0
两件总价 570：120.0 + 450.0
预算 500 最长连续：4 件
预算 200 最长连续：3 件
第一个不低于 100 元的价格：120.0（下标 3）
递归求和：1219.0（与 sum 一致：True）
跳过明细：
  第 8 行 SP007：价格无法解析：面议
```

## benchmark

`benchmark.py` 同时打印比较/查找次数和毫秒数；下面的次数是按 n 精确计算的，用来解释趋势：

```text
n=500:  两层 124,750 次比较；set 500 次查找
n=1000: 两层 499,500 次比较；set 1,000 次查找
n=2000: 两层 1,999,000 次比较；set 2,000 次查找
n=4000: 两层 7,998,000 次比较；set 4,000 次查找
```

两层比较次数随 n 翻倍 ×4，set 查找次数 ×2；4000 行仍能跑完。脚本还会打印毫秒数，但 set 在本机通常不到 1 毫秒，具体以你的机器为准，倍率不稳定，不作为验收。

## 测试

`test_algorithms.py` 共 12 条测试，覆盖：查重（空/唯一/重复）、配对（有解/无解/不能重复用同一件）、滑窗（500/200/空/全超预算）、二分（六个边界 + 重复值）、归并（空/单边/交错/重复/稳定性）、递归（空/单元素/7 个价格/起点）。

```powershell
python -m pytest -q
```

参考 12 passed，以本机为准；条数不是硬指标，全绿才是。

## 刷题记录

从本章起每周 2 题（慢速 1 题），本周至少 1 条。四栏即可：

本周可直接用本章练习当题：输入一组标题，输出是否有重复；或输入价格列表和目标值，输出两个价格（无解写 `None`）。E5 是延伸题单，不是本周前置。

| 日期 | 题目来源/题号或本章任务名 | 模式 | 时间复杂度 | 卡点 |
|---|---|---|---|---|
|  |  |  |  |  |

题单、单题循环和错题本格式见 E5 第 1 章；题型模板见 E5 第 2 章；30/40/48 周节奏见附录六。这是练习节奏，不是就业承诺。

## 工程检查

- 前提：已按“首次运行”装好依赖；在本书仓库根目录执行 `ruff check code/shiguang/foundation/ch08`、`python -m compileall -q code/shiguang/foundation/ch08`。
- 复制到 `D:\shiguang\ch08` 的副本：只跑 `python -m compileall -q .`；不要在副本里直接跑 `ruff check .`，import 分组会随工作目录变化而报 I001（第 13 章用 pyproject 配置），ruff 回仓库根跑。

## 数据说明

- 来源：手工构造；5 字段见第 4 章表 4.5；8 行数据中 SP007 价格为“面议”
- 行数：主表表头 1 行 + 数据 8 行；有效 7 件，跳过 1 行；平均挂牌价 174.14 元
- 已知限制：只支持 UTF-8；表头必须固定；价格里的逗号按千分位删除，不支持逗号作小数点
- 隐私：合成数据，不含真实个人信息
