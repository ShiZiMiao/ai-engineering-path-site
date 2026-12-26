# ch16 生成器、装饰器与上下文管理器参考实现

## 1. 这是什么

`code/shiguang/foundation/ch16/` 是第 16 章的参考实现：在 `ch15` 的商品筛选 CLI 上，把逐行读取、导出重试和计时、CSV 文件开关分别抽成生成器、装饰器和上下文管理器。它不是拾光集市的平台功能，也不代表公司历史；数据仍是第 4 章以来的 8 行教学合成表。

`ch15` 保持只读；本章代码从 `ch15` 复制后改造，默认输出、导出内容和品类筛选行为都与 `ch15` 一致。`bench_stream.py` 的 10 万行是临时合成数据，不进入仓库，也不改变 8 行主表。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次；本章主路径不新增第三方依赖。
- 10 万行对比在普通 CPU 笔记本上即可运行；内存紧张时改用 1 万行。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch16` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch16
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 配置

默认值写在 `settings.py`；环境变量 `SHIGUANG_MAX_PRICE`、`SHIGUANG_CATEGORY`、`SHIGUANG_EXPORT`、`SHIGUANG_EXPORT_PATH` 可覆盖。`.env.example` 是变量清单，不是密钥文件。

- `SHIGUANG_EXPORT` 为 `1`/`true`/`yes`/`on` 时开启导出；其他值或未设置时关闭。
- `SHIGUANG_EXPORT_PATH` 默认 `export.csv`，相对当前工作目录；父目录不存在时会自动创建。
- 导出的是“最终筛选结果”：有品类时导出品类子集，没有品类时导出价格筛选结果；面议行不导出。

每条命令显式设/清变量，不依赖 PowerShell 会话残留：

```powershell
$env:SHIGUANG_MAX_PRICE = "200"; $env:SHIGUANG_CATEGORY = ""; $env:SHIGUANG_EXPORT = ""; python main.py
$env:SHIGUANG_MAX_PRICE = "200"; $env:SHIGUANG_CATEGORY = ""; $env:SHIGUANG_EXPORT = "1"; python main.py
```

macOS/Linux 用前缀赋值，只对当前命令有效：

```bash
SHIGUANG_MAX_PRICE=200 SHIGUANG_CATEGORY= SHIGUANG_EXPORT= python main.py
SHIGUANG_MAX_PRICE=200 SHIGUANG_CATEGORY= SHIGUANG_EXPORT=1 python main.py
```

## 5. 运行

默认输出与 `ch15` 逐字一致：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

开启导出后，stdout 不变，另外生成 `export.csv`；日志里会多一条 `export_rows 用时 ... ms`（走 stderr/`logs/app.log`，不影响 stdout）：

```text
item_id,title,price,condition,category
SP002,家用厨具 非管制刀具,80元,九成新,生活用品
SP004,高等数学教材,25元,八成新,图书
SP005,护眼台灯,45元,全新,生活用品
SP006,折叠书桌,120元,八成新,家具
SP008,蓝牙耳机,199元,全新,数码
```

`SHIGUANG_CATEGORY=数码` + 导出时，`export.csv` 只有表头和 SP008；`SHIGUANG_CATEGORY=家电` 时只有表头。`export.csv` 是合成数据的临时输出，不提交，不作为平台数据资产。

## 6. 大文件对比

`bench_stream.py` 在临时目录生成合成 CSV，分别用“整表列表”和“逐行生成器”读同一份数据，打印摘要、峰值内存和耗时：

```powershell
python bench_stream.py
python bench_stream.py 10000
```

默认 10 万行的摘要可精确复现：

```text
行数：100000
列表版：40000 件，均价 100.50 元；峰值 <本机数值> MB；耗时 <本机数值> ms
流式版：40000 件，均价 100.50 元；峰值 <本机数值> MB；耗时 <本机数值> ms
```

MB 和 ms 以本机为准，只比较同一台机器上的相对差异；生成器省的是内存和首行延迟，不是 CPU 总时间。临时文件在 `with tempfile.TemporaryDirectory()` 里创建，运行结束自动删除。

## 7. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q main.py settings.py logging_setup.py report.py models.py export.py patterns.py bench_stream.py tests
```

预期结果：测试全部通过（具体条数以本机为准）；`ruff check .` 打印 `All checks passed!`，`ruff format --check .` 打印已格式化文件数，`compileall -q` 静默；三者退出码为 0 才算通过。Pydantic 装不上时，`pytest -q` 会自动跳过 `tests/test_models.py`，其余测试继续。`bench_stream.py` 不进 pytest；CI 只跑单测，不跑 10 万行基准。

## 8. 目录结构与已知边界

| 路径 | 职责 |
|---|---|
| `main.py` | CLI 入口；读配置、调用 `report`、打印报告、可选导出、配置日志 |
| `report.py` | 价格解析、`iter_rows()` 逐行读取、`iter_filtered()`/`iter_by_category()` 生成器筛选、`summarize()` 汇总；保留 `load_rows()`/`filter_*` 列表包装 |
| `patterns.py` | `retry()`、`timed()`、`Timer`、`csv_writer()`：本章三个模式的最小实现 |
| `export.py` | `export_rows()`：`@timed` 外层、`@retry` 内层、`csv_writer` 开关文件 |
| `settings.py` | `os.environ` 读取价格上限、品类、导出开关与路径 |
| `logging_setup.py` | formatter + 控制台/文件 handler；沿用第 13 章 |
| `models.py` | Pydantic 独立小例；不被主流程导入 |
| `bench_stream.py` | 合成 10 万行，比较列表版/流式版的峰值内存与耗时 |
| `products.csv` | 第 4 章以来的 8 行主表；不改 |
| `tests/` | 单元、集成、CLI、品类、导出、模型、模式用例 |
| `.gitignore` | 排除 `.venv/`、`.env`、`logs/`、`export.csv`、`products_big.csv` 等 |

已知边界：

- 只处理 UTF-8 CSV 和本章 8 行主表；不保证所有价格文本格式。
- `main.py` 仍是列表版：8 行数据要多次遍历（价格、品类、跳过行），生成器单次消费，改成流式会引入不必要的累加器状态。
- `@retry` 只捕获 `OSError`，只适合短暂占用、可重复执行的写文件；如果文件一直被人打开，第三次失败后仍会报错。
- 导出不是原子写：如果进程在中途崩溃，可能留下半个 `export.csv`；原子写是 L3 挑战。
- `csv_writer` 用 `"w"` 覆盖写，重试会从头重写；追加模式不可这样重试。
- 10 万行是合成基准，不代表平台真实数据量；MB/ms 以本机为准。耗时在 `tracemalloc` 开启时测量，含额外开销，只作量级参考。
- 日志只追加，不做轮转；轮转留作 L3。
- 不调用外部 API；`SHIGUANG_API_KEY` 只是占位示例。
