# ch15 审查练习参考实现

## 1. 这是什么

`code/shiguang/foundation/ch15/` 是第 15 章“审 AI 写的代码”的参考实现：在 `ch14` 的 CLI 上保留一个小的导出功能，删除 AI 候选里的缓存，补齐测试和审查记录。它不是拾光集市的平台功能，也不代表公司历史；数据仍是第 4 章以来的 8 行教学合成表。

`review-labs/part1/` 是这一部（本书前半第一部）的审查 lab：里面有一份构造的 AI PR，包含 5 个问题。先把你的 `ch14` 练习副本复制成 `ch15`，应用 lab 的 `pr.diff` 或覆盖 `after/`，审查、修复，再和本目录对照。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次；本章主路径不新增第三方依赖。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch15` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch15
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 配置

默认值写在 `settings.py`；环境变量 `SHIGUANG_MAX_PRICE`、`SHIGUANG_CATEGORY`、`SHIGUANG_EXPORT`、`SHIGUANG_EXPORT_PATH` 可覆盖。`.env.example` 是变量清单，不是密钥文件。

- `SHIGUANG_EXPORT` 为 `1`/`true`/`yes`/`on` 时开启导出；其他值或未设置时关闭。
- `SHIGUANG_EXPORT_PATH` 默认 `export.csv`，相对当前工作目录；路径的父目录不存在时会自动创建。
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

默认输出与 `ch14` 逐字一致：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

开启导出后，stdout 不变，另外生成 `export.csv`：

```text
item_id,title,price,condition,category
SP002,家用厨具 非管制刀具,80元,九成新,生活用品
SP004,高等数学教材,25元,八成新,图书
SP005,护眼台灯,45元,全新,生活用品
SP006,折叠书桌,120元,八成新,家具
SP008,蓝牙耳机,199元,全新,数码
```

`SHIGUANG_CATEGORY=数码` + 导出时，`export.csv` 只有表头和 SP008；`SHIGUANG_CATEGORY=家电` 时只有表头。`export.csv` 是合成数据的临时输出，不提交，不作为平台数据资产。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q main.py settings.py logging_setup.py report.py models.py export.py tests
```

参考结果：测试全部通过（具体条数以本机为准）；`ruff check .` 打印 `All checks passed!`，`ruff format --check .` 打印已格式化文件数，`compileall -q` 静默；三者退出码为 0 才算通过。Pydantic 装不上时，`pytest -q` 会自动跳过 `tests/test_models.py`，其余测试继续。compileall 包含新增的 `export.py`。

## 7. 目录结构与已知边界

| 路径 | 职责 |
|---|---|
| `main.py` | CLI 入口；读配置、调用 `report`、打印报告、可选导出、配置日志 |
| `settings.py` | `os.environ` 读取价格上限、品类、导出开关与路径 |
| `export.py` | `export_rows()`：把筛选结果写成 UTF-8 CSV；只写 5 个字段 |
| `report.py` | 价格解析、读表、价格筛选、品类筛选、汇总；沿用第 14 章 |
| `logging_setup.py` | formatter + 控制台/文件 handler；沿用第 13 章 |
| `models.py` | Pydantic 独立小例；不被主流程导入 |
| `products.csv` | 第 4 章以来的 8 行主表；不改 |
| `tests/` | 单元、集成、CLI、品类、导出、模型用例 |
| `review-record.md` | 七字段审查记录示例；读者替换成自己的 |
| `.gitignore` | 排除 `.venv/`、`.env`、`logs/`、`export.csv` 等 |

已知边界：

- 只处理 UTF-8 CSV 和本章 8 行主表；不保证所有价格文本格式。
- 导出路径相对当前工作目录；不解析 `~`，不保证跨平台盘符。
- 面议行不导出；这是导出器的限制，不是平台规则。
- 默认价格上限 200 是 CLI 默认值，不是平台定价规则。
- 没有缓存；8 行数据每次重新解析。删除缓存只针对这个 8 行文件缓存，不表示缓存对更大的数据永远无用。
- 不调用外部 API；`SHIGUANG_API_KEY` 只是占位示例。
- 日志只追加，不做轮转；轮转留作 L3。

## 8. 与 lab 的关系

`review-labs/part1/` 里的 PR 是构造的教学候选，不是某个 AI 产品的真实输出。它加了缓存和导出，埋了 5 个问题。读者先在 `ch14` 副本上应用它、审查、修复；本目录是“审完并修复”的参考版：保留导出、删除缓存、修正写出函数、补行为测试、更新 `.gitignore`。不要直接把 lab 的 `after/` 当成本目录的答案。

## 9. CI 的两条验证路径

- 有 GitHub 账号/远程仓库：push 后看 Actions 的 `ci` 工作流；绿色只作加强项。
- 没有账号/远程：在本地逐条跑上面四条检查命令，保留 workflow 文件，并在交付说明里写“未在托管平台验证”。不要把本地通过说成 CI 通过。
