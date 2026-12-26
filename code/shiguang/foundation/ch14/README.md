# ch14 AI 结对编程练习项目

## 1. 这是什么

在 `ch13` 的命令行小工具上增加按品类筛选，用来练习第 14 章的 AI 结对流程：任务说明、生成候选、验证、迭代、简短 note。

数据仍是第 4 章以来的 8 行商品表；默认价格上限 200 元。`drafts/v1/` 是随书提供的构造示例第一版，用来给没有 AI 账号的读者做验证/迭代；它不是独立项目，也不是某个 AI 产品的真实输出。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch14` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch14
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 配置

默认值写在 `settings.py`；环境变量 `SHIGUANG_MAX_PRICE` 和 `SHIGUANG_CATEGORY` 可覆盖。`.env.example` 是变量清单，不是密钥文件。

`SHIGUANG_CATEGORY` 未设置、空或纯空白时不过滤；品类先 `strip()` 首尾空格再精确匹配。每条命令都显式设/清两个变量，不依赖 PowerShell 会话残留：

```powershell
$env:SHIGUANG_MAX_PRICE = "200"; $env:SHIGUANG_CATEGORY = ""; python main.py
$env:SHIGUANG_MAX_PRICE = "200"; $env:SHIGUANG_CATEGORY = "数码"; python main.py
$env:SHIGUANG_MAX_PRICE = "200"; $env:SHIGUANG_CATEGORY = "家电"; python main.py
$env:SHIGUANG_MAX_PRICE = "300"; $env:SHIGUANG_CATEGORY = "数码"; python main.py
```

macOS/Linux 用前缀赋值，只对当前命令有效：

```bash
SHIGUANG_MAX_PRICE=200 SHIGUANG_CATEGORY= python main.py
SHIGUANG_MAX_PRICE=200 SHIGUANG_CATEGORY=数码 python main.py
SHIGUANG_MAX_PRICE=200 SHIGUANG_CATEGORY=家电 python main.py
SHIGUANG_MAX_PRICE=300 SHIGUANG_CATEGORY=数码 python main.py
```

## 5. 运行

四条参考输出（按代码与第 13 章口径推导，待本机复跑；`家电` 的 warning 走 stderr/logging，不在 stdout）：

默认：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

`SHIGUANG_CATEGORY=数码`：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
品类 数码：1 件，均价 199.00 元
跳过：SP007（面议）
```

`SHIGUANG_CATEGORY=家电`：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
品类 家电：0 件，均价 0.00 元
跳过：SP007（面议）
```

`SHIGUANG_MAX_PRICE=300` + `SHIGUANG_CATEGORY=数码`：

```text
读取 8 行，7 件有有效价格
价格上限 300 元：6 件，均价 128.17 元
品类 数码：2 件，均价 249.50 元
跳过：SP007（面议）
```

价格行始终是全表口径；品类行才是筛选后的数字。跳过行也是整表诊断，不随品类变化。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q main.py settings.py logging_setup.py report.py models.py tests
```

参考结果：测试全部通过（具体条数以本机为准）；`ruff check .` 打印 `All checks passed!`，`ruff format --check .` 打印已格式化文件数，`compileall -q` 静默；三者退出码为 0 才算通过。Pydantic 装不上时，`pytest -q` 会自动跳过 `tests/test_models.py`，其余测试继续，不用移走文件。

`drafts/v1/` 不在 `tests/` 下，`pytest` 默认不会收集它；它只用于覆盖式练习，不作为项目测试。主项目和 CI 的 `compileall` 都不含 `drafts`；需要时单独跑 `python -m compileall -q drafts`。`ruff check .` 和 `ruff format --check .` 仍会检查 `drafts/`。

## 7. 目录结构与已知边界

| 路径 | 职责 |
|---|---|
| `main.py` | CLI 入口；读配置、调用 `report`、打印报告、配置日志 |
| `settings.py` | `os.environ` 读取价格上限与品类，默认 200 / 空 |
| `logging_setup.py` | formatter + 控制台/文件 handler |
| `report.py` | 价格解析、读表、价格筛选、品类筛选、汇总；带类型注解 |
| `models.py` | Pydantic 独立小例；不被主流程导入 |
| `products.csv` | 第 4 章以来的 8 行主表 |
| `pyproject.toml` | 项目元数据 + ruff/pytest 配置；沿用第 13 章 |
| `requirements.txt` | 依赖锁定；沿用第 13 章 |
| `CHECKLIST.md` | 第 13 章最小工程清单；原样沿用 |
| `.gitignore` | 排除 `.venv/`、`.env`、`logs/` 等 |
| `tests/` | 单元、集成、CLI、品类、模型用例 |
| `drafts/v1/` | 覆盖式构造示例；不是独立项目；用法见 §8 |
| `REVIEW-NOTE.md` | 示例；读者替换成自己的审查 note |
| `.env.example` | 配置/密钥占位 |
| `.github/workflows/ci.yml` | CI：ruff、format、compileall、pytest |

已知边界：

- 只处理 UTF-8 CSV 和本章 8 行主表；不保证所有价格文本格式。
- 品类先 `strip()` 首尾空格，再精确匹配；不做大小写、别名或内部空格归一。
- 价格行始终是全表口径；品类行才是筛选后的数字。
- 未知品类输出 0 件/0.00，并在 stderr/logging 发 warning；已知品类在价格上限内 0 件不 warning，需要提示时用 info。
- 不调用外部 API；`SHIGUANG_API_KEY` 只是占位示例。
- `drafts/v1/` 是构造示例，不是某个 AI 产品的真实输出；不要把它当正确答案。
- 日志只追加，不做轮转；轮转留作 L3。

## 8. drafts/v1 怎么用

`drafts/v1/` 只放四个覆盖文件，不复制 `products.csv`，也不是独立可跑项目：

1. 先整目录复制 `code/shiguang/foundation/ch13` 到练习目录，改名为 `ch14`。
2. 把 `drafts/v1/settings.py`、`drafts/v1/report.py`、`drafts/v1/main.py` 覆盖到 `ch14` 根目录。
3. 把 `drafts/v1/tests/test_cli.py` 覆盖到 `ch14/tests/test_cli.py`。
4. 不要复制 `products.csv`；`ch14` 已有。
5. 跑 `python -m pytest -q` 和四条命令，按第 14 章 §4/§5 找偏差。

`drafts/v1` 故意留了两个偏差：默认价格上限 300、未知品类返回全部；测试也只覆盖默认 300 和数码，不覆盖家电/空品类。找到后按任务说明改回，并补测试。四个文件头都标“构造示例，不是某个 AI 产品的真实输出”。

## 9. CI 的两条验证路径

- 有 GitHub 账号/远程仓库：push 后看 Actions 的 `ci` 工作流；绿色只作加强项。
- 没有账号/远程：在本地逐条跑上面四条检查命令，保留 workflow 文件，并在交付说明里写“未在托管平台验证”。不要把本地通过说成 CI 通过。
