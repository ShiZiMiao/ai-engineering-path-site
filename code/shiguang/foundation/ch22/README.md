# ch22 可视化与 EDA 参考实现

## 1. 这是什么

`code/shiguang/foundation/ch22/` 是第 22 章的参考实现：用第 20/21 章同一份合成订单样本，做 5 张图的描述性 EDA，并写出一份带 n、发现、边界和下一步的报告。

- `orders.csv`：从 ch21 复制，60 行原始明细；同一份合成教学样本。
- `products.csv`：从 ch21 复制，8 行商品表；字段仍是 `item_id`、`title`、`price`、`condition`、`category`。
- `load.py`：读 CSV、最小清洗、按 `(order_id, item_id)` 去重、`LEFT JOIN products`、派生 `amount`；未匹配填“未匹配”。
- `stats.py`：n/均值/中位数/Q1/Q3/IQR/上下界、IQR 异常标记、品类汇总、Pearson r。
- `charts.py`：5 张图（直方图、箱线图、散点图、排序点图、品类条形图），light/dark 两套配色。
- `main.py`：CLI，`summary` / `charts` / `report` / `check`。
- `make_figures.py`：生成书内 5 图 × light/dark 两版到 `assets/images/ch22/`。
- `report.md`：完成示例；`main.py report` 会把同样结构写到 `exports/report.md`。
- `practice.py`：4 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

数据与 `docs/case-shiguang.md` §6.3/§6.4 同源；本章不新增数据集。

| 项 | 设定 |
|---|---|
| 名称 | 第 22 章订单 EDA 教学样本 |
| 来源 | 第 20/21 章 `orders.csv` / `products.csv`；本章复制，不重新生成 |
| 规模 | 60 行原始明细；去重后 56 条；44 个订单；8 个商品 |
| 金额完整 | 39 行（已完成 44 − 5 行 `unit_price`/`quantity` 缺失） |
| 成交额 | 8060.0 元；仅“已完成”是成交额教学口径 |
| 未匹配 | 2 行 `SP099`（100+50=150）；商品表没有该商品 |
| 明细状态 | 已完成 44 / 已取消 6 / 退款中 4 / 未知 2 |
| 订单状态 | 已完成 32 / 已取消 6 / 退款中 4 / 未知 2 |
| 时间 | 无 `created_at`；第 21、22 章都不做时间趋势 |
| 边界 | 合成数据，无真实个人信息；不是平台真实订单/规模；不用于 P1 真实定价 |

口径：

- `products.price` 是原始文本（如 `300元`、`面议`）；`order_items.unit_price` 是清洗后的数值（元）。两者不是同一字段。
- `status='未知'` 是清洗标签，不是平台状态。
- `SP099` 的 2 行在 39 行金额完整子集内，不重复扣减；`未匹配` 是查询标签，不是平台品类。
- 箱线图只放 4 个业务品类（数码/家具/生活用品/图书），n=37 = 39 − 2 行未匹配；`products` 仍 8 行。
- 4 条 840 元明细是 `SP003`、数量 2、单价 420 的批量订单；不是错误。
- 数据卡与边界以 `docs/case-shiguang.md` §6.3/§6.4 为准；39 行登记句交主编，不阻塞本章。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `pandas`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch22` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch22
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py summary
python main.py charts
python main.py report
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py summary` 的关键输出：

```text
raw_rows = 60
clean_rows = 56
duplicate_rows = 4
orders = 44
products = 8
amount_lines = 39
missing_amount_rows = 5
unmatched_rows = 2
unknown_status = 2
gmv = 8060.0
mean = 206.67
median = 150.0
q1 = 62.5
q3 = 240.0
iqr = 177.5
upper_fence = 506.25
outlier_rows = 4
pearson_r = 0.486
```

品类汇总（gmv/share 用 39 行已完成金额、占比分母 8060；lines/orders 含所有状态，共 56 行）：

```text
category  gmv     share  lines* orders*
数码      5760.0  0.715  20     19
家具      1440.0  0.179  13     13
生活用品  610.0   0.076  14     14
未匹配    150.0   0.019  2      2
图书      100.0   0.012  7      7
```

`*` lines/orders 是 56 行全状态口径，不是 39 行金额完整子集；跨品类订单不可相加。

`main.py charts` 在 `exports/` 写 5 张 light 图；`main.py report` 再写 `exports/report.md`。`exports/` 是运行产物，不进 Git。`main.py check` 校验冻结计数。

书内图（可选，写作者用）：

```powershell
python make_figures.py --theme both
```

默认输出到仓库的 `assets/images/ch22/`；如果目录结构不同，用 `--out <路径>` 显式指定。

## 6. 中文字体

图的标题/轴标签是中文。Windows 默认有 Microsoft YaHei/SimHei；macOS 用 PingFang SC/Arial Unicode MS；Linux 需装 Noto Sans CJK SC。若标题变成方块：

1. 确认字体存在：在系统字体设置里搜索 `Microsoft YaHei` 或 `Noto Sans CJK SC`。
2. 在 `charts.py` 的 `configure_fonts()` 里把可用字体放到列表前面。
3. 不要打包/分发商业字体文件；用系统字体或开源 Noto Sans CJK。
4. CI 不校验字形；字体缺失只影响图，不影响数据/测试。

## 7. 测试

`pytest` 覆盖：

- `test_load.py`：60/56/44/8/39/5/2/8060；列名/`amount`/无 `created_at`/`SP099` 保留。
- `test_stats.py`：n=39、均值 206.67、中位数 150、Q1/Q3、IQR、上界 506.25、4 个异常；品类汇总。
- `test_correlation.py`：39 个完整对、r≈0.49（0.486）、品类计数。
- `test_charts.py`：5 张图各写一张非空 PNG；不比较像素、不校验中文字形。
- `test_practice.py`：4 个 TODO，默认 skip；填完一个去掉对应 skip。

## 8. 边界与未验证

- 合成教学样本，不是平台真实订单/规模；39 行是金额完整子集，不是总体。
- 本章是描述性 EDA：不报 p 值、不写“显著”、不做因果推断。
- 样本没有 `created_at`，不做时间趋势；`order_id` 顺序不是业务时间。
- Windows 优先；macOS/Linux/CI 未逐一验证，字体差异按 §6 处理。
- `matplotlib` 3.x / `pandas` 2.x 的 API 以写作时版本为准；若版本变化，先查官方文档。
- `SP099` 的商品主数据、5 行缺失金额的原因需要业务核对；本章只标出，不猜。
