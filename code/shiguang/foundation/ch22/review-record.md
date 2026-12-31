# ch22 代码 review record

- 日期：2026-12-11
- 范围：`code/shiguang/foundation/ch22/` 的加载、统计、图表、CLI、测试、README/CHECKLIST
- 结论：**内容评审通过；运行验证未完成。** 本机 Bash 对 Python/ruff/quarto 的执行权限未授予，`main.py`、`pytest`、`ruff`、`compileall`、`make_figures.py`、`quarto render` 均未跑；下列“已做”只包含只读命令与静态核对。不能签 G2/G6。

## 1. 意图

用第 20/21 章同一份 56 行订单宽表，做 5 张图的描述性 EDA：直方图、按业务品类箱线图、单价×数量散点、排序金额点图、品类 GMV 条形图；并写出一份带 n、发现、边界和下一步的报告。

## 2. 我改了什么

- 新增 `orders.csv`、`products.csv`（从 ch21 复制；`cmp` 逐字节一致）。
- 新增 `load.py`：读 CSV、清洗键/状态/数量/单价、按业务键去重、`LEFT JOIN products`、派生 `amount`、冻结计数。
- 新增 `stats.py`：汇总统计、IQR 边界、异常标记、品类汇总、Pearson r。
- 新增 `charts.py`：5 张图，light/dark 两套配色；`Agg`；保存 PNG + SVG。
- 新增 `main.py`：`summary`/`charts`/`report`/`check`。
- 新增 `make_figures.py`：生成书内 5 图 × 2 主题。
- 新增 `report.md`：完成示例。
- 新增 `practice.py` 与 `tests/`；`test_practice.py` 默认 skip。
- 新增 `requirements.txt`、`pyproject.toml`、`.gitignore`、`.github/workflows/ci.yml`、`README.md`、`CHECKLIST.md`、本记录。
- 新增 `assets/images/ch22/` 的 10 个 SVG（5 图 × light/dark）；当前为按同一数据口径手工制作的静态资产，`make_figures.py` 运行后会生成同名的 PNG/SVG。

## 3. 我跑了什么

未运行：

```powershell
python main.py summary
python main.py charts
python main.py report
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
python make_figures.py --theme both
quarto render book
```

已做（只读/静态）：

- `cmp code/shiguang/foundation/ch21/orders.csv code/shiguang/foundation/ch22/orders.csv`：一致。
- `cmp code/shiguang/foundation/ch21/products.csv code/shiguang/foundation/ch22/products.csv`：一致。
- `ls assets/images/ch22`：10 个 SVG，5 图 × 2 主题。
- `grep` 章节结构：8 个编号 H2 + 1 个 unnumbered 章末块；6 个 `#fig-ch22-*` 图块；表 22.1–22.5 连续。
- `grep` 禁用词：无“显然/易得/众所周知”；“显著”只出现在“不要写显著”的否定说明里。
- 手工核对数字：60/56/44/8/39/5/2/8060；56=39+5+6+4+2；4×840=3360=41.7% GMV；数码 5760=71.5%；r≈0.49（0.486）；箱线图组 n=14/9/9/5，总计 37。

## 4. 我查了什么

- 数据口径以 `docs/case-shiguang.md` §6.3/§6.4 与第 20/21 章正文为准；未新增平台业务规则。
- 箱线图分组：数码 Q1=205、中位数=280、Q3=700、须到 840；生活用品 Q3=75、150 为组内离群点；家具 110–200；图书全部 20。
- 3σ 对比：840 的 z≈2.7，低于 3；正文只作规则对比，不把 IQR 说成唯一真理。
- 未逐条拉取 pandas/matplotlib 官方文档；`quantile`/`corr`/`boxplot`/`savefig`/字体等 API 需在运行环境复核。

## 5. 发现与残余风险

- 未运行任何 Python；不能保证一次通过 pytest/ruff/format/compileall，也不能保证图在 3.12/macOS/Linux/CI 下与手工 SVG 完全一致。
- 本机可用的 Python 是 3.13/3.14，未找到 3.12；代码按 3.12 写，未在 3.12 实测。
- 10 个 SVG 是手工静态资产，不是 `make_figures.py` 的实际输出；`make_figures.py` 生成的是 matplotlib 版本，二者数据口径一致但视觉细节可能不同。
- Mermaid EDA 循环、双主题图、Quarto 页面未渲染检查；`fig-cap` 图块的跨引用/编号未验证。
- 字体：Windows 预期有 Microsoft YaHei/SimHei；macOS/Linux/CI 未验证。
- `exports/` 未生成；`.gitignore` 已忽略。

## 6. 结论

代码、测试、文档和图表资产已按任务书落盘；运行验证未完成。未跑的命令不写成“通过”；下一步需在有 Python 3.12 + 网络的环境中按 README 跑通，再签 G2/G6。
