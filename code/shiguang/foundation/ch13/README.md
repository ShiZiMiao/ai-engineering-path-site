# ch13 企业级工程规范练习项目

## 1. 这是什么

一个按价格上限筛选商品的命令行小工具，用来练习第 13 章的最小工程规范：锁定依赖、配置与密钥分离、诊断日志、测试分层、CI 和 README 交付。

数据仍是第 4 章以来的 8 行商品表；默认价格上限 200 元。Pydantic 只在 `models.py` 里做独立边界校验示例，不进入主流程。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch13` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch13
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 配置

默认值写在 `settings.py`；环境变量 `SHIGUANG_MAX_PRICE` 可覆盖。`.env.example` 是变量清单，不是密钥文件。

无第三方依赖的跑法（本章主路径）：

```powershell
$env:SHIGUANG_MAX_PRICE = "300"
python main.py
```

装了 `python-dotenv` 的读者可以把 `.env.example` 复制成 `.env`，并在 `settings.py` 顶部加 `from dotenv import load_dotenv` 和 `load_dotenv()`；只复制文件不会自动生效。本章不强制安装，主路径用上面的环境变量。`.env` 已在 `.gitignore` 里，不要提交。

## 5. 运行

```powershell
python main.py
```

默认 200 元的参考输出：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

设置 `SHIGUANG_MAX_PRICE=300` 后，参考输出：

```text
读取 8 行，7 件有有效价格
价格上限 300 元：6 件，均价 128.17 元
跳过：SP007（面议）
```

诊断日志同时写到控制台和 `logs/app.log`；最终报告只走 stdout。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q main.py settings.py logging_setup.py report.py models.py tests
```

参考结果：测试全部通过（具体条数以本机为准）；`ruff check .` 打印 `All checks passed!`，`ruff format --check .` 打印已格式化文件数，`compileall -q` 静默；三者退出码为 0 才算通过。Pydantic 装不上时，先装 `pytest` 和 `ruff` 做 §1–§4、§6–§7；`pytest -q` 会自动跳过 `tests/test_models.py`（显示 skipped），其余测试继续，不用移走文件。

## 7. 目录结构与已知边界

| 路径 | 职责 |
|---|---|
| `main.py` | CLI 入口；读配置、调用 `report`、打印报告、配置日志 |
| `settings.py` | `os.environ` 读取 `SHIGUANG_MAX_PRICE`，默认 200 |
| `logging_setup.py` | formatter + 控制台/文件 handler |
| `report.py` | 价格解析、读表、筛选、汇总；带类型注解 |
| `models.py` | Pydantic 独立小例；不被主流程导入 |
| `tests/` | 单元、集成、CLI、回归和 Pydantic 用例 |
| `pyproject.toml` | 项目元数据 + ruff/pytest 配置 |
| `requirements.txt` | 依赖锁定；安装入口 |
| `.env.example` | 配置/密钥占位 |
| `.github/workflows/ci.yml` | CI：ruff、format、compileall、pytest |

已知边界：

- 只处理 UTF-8 CSV 和本章 8 行主表；不保证所有价格文本格式。
- 不调用外部 API；`SHIGUANG_API_KEY` 只是占位示例。
- 日志只追加，不做轮转；轮转留作 L3。
- `models.py` 是独立示例，不参与报告生成；完整 Pydantic 用法在方向 A 第 5 章。

## 8. CI 的两条验证路径

- 有 GitHub 账号/远程仓库：push 后看 Actions 的 `ci` 工作流；绿色只作加强项。
- 没有账号/远程：在本地逐条跑上面四条检查命令，保留 workflow 文件，并在交付说明里写“未在托管平台验证”。不要把本地通过说成 CI 通过。
