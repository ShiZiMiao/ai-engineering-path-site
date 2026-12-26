# ch18 类型系统进阶与重构参考实现

## 1. 这是什么

`code/shiguang/foundation/ch18/` 是第 18 章的参考实现：用第 4 章以来的 8 行商品表，演示“注解不改变运行时，mypy 才会检查”，以及用 TypedDict、Protocol、泛型描述形状，再把一段坏味道代码小步重构成带类型护栏的版本。

- `legacy_report.py`：故意保留的坏味道基线；长函数、布尔开关、重复解析、魔法数、可变默认参数都在里面。
- `models.py`：`RawRow`/`SummaryDict`（TypedDict）、`Product`/`Summary`（dataclass）、`parse_price`。
- `sources.py`：`RowSource`（Protocol）、`CsvSource`、`ListSource`、`to_raw_row` 边界校验。
- `report.py`：`load_products`/`summarize`/`print_rows`/`summary_to_json`。
- `iterutils.py`：`index_by[T]` 与 `first[T]`（overload，L3）。
- `main.py`：`typed`、`typed --verbose`、`demo` 三个入口。
- `practice.py`：练习起点，三个 TODO；不纳入 mypy strict。

本章不访问网络，不需要 API key；`products.csv` 与第 17 章相同，仍是教学合成表，字段为 `item_id`、`title`、`price`、`condition`、`category`。SP007 的价格是“面议”，解析为 `None`。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次；本章运行时只用标准库，`requirements.txt` 只含 pytest/ruff/mypy 等开发工具。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux 未验证。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch18` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch18
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 运行与预期输出

```powershell
python legacy_report.py
python legacy_report.py --verbose
python main.py typed
python main.py typed --verbose
python main.py demo
```

正常 8 行表的汇总输出（legacy 与 typed 应逐字一致）：

```text
{"average": 174.14285714285714, "count": 7, "max_price": 450.0, "total": 1219.0}
```

`--verbose` 在 JSON 前多打印 8 行明细；SP007 的价格是 `None`：

```text
SP001 机械键盘 87键 箱说齐全 300.0
SP002 家用厨具 非管制刀具 80.0
SP003 降噪耳机 450.0
SP004 高等数学教材 25.0
SP005 护眼台灯 45.0
SP006 折叠书桌 120.0
SP007 布艺沙发 None
SP008 蓝牙耳机 199.0
{"average": 174.14285714285714, "count": 7, "max_price": 450.0, "total": 1219.0}
```

`demo` 演示 `cast` 如何让检查器闭嘴：`price` 故意写成整数 `300`，`cast(RawRow, ...)` 后 mypy 接受，运行时打印：

```text
300
```

把同一份 dict 写成 `raw: RawRow = {...}` 时，mypy 会报 `price` 不是 `str`；直接写 `raw["prices"]` 会被报未知键，而把 dict 当成更宽的类型再访问就不会。

## 5. mypy 的检查范围

`pyproject.toml` 的 `[tool.mypy]` 只列本章 5 个新生产模块：

```toml
[tool.mypy]
python_version = "3.12"
strict = true
files = ["models.py", "sources.py", "report.py", "iterutils.py", "main.py"]
```

所以：

```powershell
python -m mypy
```

只检查这 5 个文件，应该通过。`legacy_report.py`、`tests/`、`practice.py` 不在 `files` 里：legacy 是故意保留的反例，tests 有 pytest 装饰器/夹具的类型噪声，practice 是读者练习。

想看重构前的报错，显式指定反例文件：

```powershell
python -m mypy --strict legacy_report.py
```

它会按 strict 报错；具体条数与类别以本机输出为准。`legacy_report.py` 只有两个未注解函数，不保证覆盖正文表 18.1 的所有类别；错误行号也会随 mypy 版本变化。

`--strict` 是检查模式，不是范围；显式传 `legacy_report.py` 时，mypy 仍会按 strict 检查它。

第 13 章章内示例 CI 与本书仓库 CI 都没有改；本章只在自己的 `.github/workflows/ci.yml` 里加了 `python -m mypy` 一步。该文件位于章节目录，GitHub Actions 不会自动读取；如果仓库 CI 将来跑全仓 mypy，应确认 `legacy_report.py`/`practice.py` 被排除，或给本章单独 job。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q models.py sources.py report.py iterutils.py main.py practice.py legacy_report.py tests
python -m mypy
```

预期：

- `pytest`：`test_report.py`、`test_sources.py`、`test_legacy_parity.py`、`test_iterutils.py` 通过；`test_practice.py` 的 3 条因 `pytestmark` 跳过。具体条数以本机为准。
- `ruff check`/`ruff format --check`/`compileall`：通过。
- `mypy`：5 个生产模块通过；`legacy_report.py` 不在默认范围。

## 7. 故意保留的 bug

`legacy_report.build_report(path, verbose, rows=[])` 的 `rows=[]` 是可变默认参数：第一次调用会把 8 行追加进默认列表，第二次调用会在这个列表上继续追加。`tests/test_legacy_parity.py::test_mutable_default_accumulates_rows` 记录了这个 bug：第二次的 `count` 是第一次的两倍。

- parity 测试（正常 8 行与 `--verbose`）都显式传 `[]`，不触发这个 bug。
- 修 bug 时先让这条测试红，再改成 `first["count"] == second["count"]`；这一步**不是重构**，是修 bug，单独做、单独提交。
- 生产模块不导入 `legacy_report.py`；它只作为对照基线存在。

## 8. 验证状态与边界

本参考实现未在本机执行 `pytest`、`ruff`、`mypy`、`compileall`；上面的输出按 8 行表静态推导，具体条数、行号与报错文本以你的运行为准。`review-record.md` 记录了未验证项。

默认 `python -m mypy` 只查 5 个新生产模块；显式传 `legacy_report.py` 时 strict 仍会检查它。旧章、tests、practice 不在默认范围；它不能替代 pytest 的行为断言，也不能替代价格/字段的运行时校验。Windows 优先；macOS/Linux 未验证。

## 9. 文件树

```text
code/shiguang/foundation/ch18/
├── legacy_report.py
├── models.py
├── sources.py
├── report.py
├── iterutils.py
├── main.py
├── practice.py
├── products.csv
├── tests/
│   ├── test_report.py
│   ├── test_sources.py
│   ├── test_legacy_parity.py
│   ├── test_iterutils.py
│   └── test_practice.py
├── requirements.txt
├── pyproject.toml
├── README.md
├── CHECKLIST.md
├── review-record.md
├── .gitignore
└── .github/workflows/ci.yml
```

## 10. 与前后章的关系

- 第 7 章给了 `dataclass` 与“重构是行为不变”的定义；本章把重构对象换成一段坏味道代码，并加上 mypy 这道静态护栏。
- 第 13 章给了类型注解基础、`Row = dict[str, str]`、Pydantic 运行时校验；本章讲 `strict`、TypedDict、Protocol、泛型这些“更精确的形状”。
- 第 15 章给了 review record；本章的 `review-record.md` 与仓库级 `review-record/ch18.md` 是维护者记录，不是读者作业模板。
- 第 17 章结尾问“能不能让工具在运行前发现传错了”；本章回答“能发现一部分形状错误，但值域和业务规则仍要靠运行时校验与测试”。
- 下一步是阶段项目 0（商品 CSV 清洗 CLI）与第 19 章 NumPy；阶段项目 0 另立任务书，不要求本章的 mypy strict。
