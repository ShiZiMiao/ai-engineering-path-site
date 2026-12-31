# ch10 Git 与版本控制练习项目

- Python：3.12；不是 3.12 用 `py -3.12 main.py`
- 环境：在 `ch10` 建自己的 `.venv`（步骤回第 2 章 §5）；运行 `main.py` 不需要第三方包，跑测试需要 pytest，工程检查需要 ruff
- 运行：本书示例在 `code/shiguang/foundation/ch10`；复制整个目录到自己的练习目录（如 `D:\shiguang\ch10`）后，在该目录执行 `git init`
- 输入：`products.csv`，5 列：`item_id,title,price,condition,category`；8 行数据，SP007 价格为“面议”
- 输出：终端摘要；不生成文件
- 数据：8 行商品表沿用第 4 章以来（第 5–9 章同表）；机械键盘 300、九成新来自案例；`MAX_PRICE` 是教学构造
- 边界：只处理 UTF-8 CSV；价格解析只覆盖本章 8 行主表；`面议` 跳过；不保证 `￥`、千分位、负价等第 5 章边界；没有网络请求

## 首次运行

```powershell
cd D:\shiguang\ch10
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
```

激活被策略拦住时，把 `python -m pip install -r requirements.txt`、`python main.py`、`python -m pytest -q` 里的 `python` 换成 `.\.venv\Scripts\python.exe`。`requirements.txt` 里有 pytest 和 ruff；运行 `main.py` 本身不需要它们。

## 代码结构

| 文件 | 职责 |
|---|---|
| `main.py` | 价格上限 `MAX_PRICE`；读表、筛选、打印摘要 |
| `report.py` | `parse_price`、`load_rows`、`filter_rows`、`summarize` |
| `test_report.py` | 解析、筛选、汇总 4 个测试 |
| `products.csv` | 第 4 章以来（第 5–9 章同表）的 8 行主表 |
| `requirements.txt` | pytest 与 ruff |
| `.gitignore` | `.venv/`、`__pycache__/`、`.pytest_cache/`、`*.pyc`、`.env`、`*.log`、`report.txt` |

## 工程检查

在本书仓库根目录：

```powershell
ruff check code/shiguang/foundation/ch10
ruff format --check code/shiguang/foundation/ch10
python -m compileall -q code/shiguang/foundation/ch10
```

在复制到 `D:\shiguang\ch10` 的副本里，按“首次运行”装好依赖后可以跑 `ruff check .` 和 `ruff format --check .`；测试仍按“首次运行”跑 `python -m pytest -q`。`requirements.txt` 已锁定 pytest 与 ruff 版本，先按锁定版本安装，再判断 lint 结果。

## 预期结果

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

`python -m pytest -q` 参考 4 passed，以本机为准。

## Git 记录

完成练习后，把下面的输出贴到这里：

```powershell
git log --oneline --graph --all
git status
```

- 分支：`main`、`feature/filter-300`、`feature/filter-150`、`feature/readme-run`
- 合并：`feature/filter-300` 先合入 `main`，`feature/filter-150` 再合入时冲突，按 300 解决
- 评审：`pr.md` 写清“改了什么 / 为什么 / 怎么验证 / 风险”，按 5 条清单自审

## 提交规范

本章起用 `type(scope): 摘要`，scope 可省：

| 类型 | 用途 | 例子 |
|---|---|---|
| `feat` | 新功能 | `feat(filter): 价格上限改为 300` |
| `fix` | 修 bug | `fix(report): 面议行不再计入均价` |
| `docs` | 文档 | `docs(readme): 补运行命令与预期输出` |
| `test` | 测试 | `test(filter): 补 300 元边界用例` |
| `refactor` | 重构，不改行为 | `refactor(report): 抽出 summarize` |
| `chore` | 杂项 | `chore: 忽略 .venv 与日志` |

## 评审清单

1. diff 里只有这次要改的东西，没有格式化全文件或无关文件。
2. 边界（空、`None`、0、面议）有测试或手动验证。
3. 合并前 `python -m pytest -q` 全绿。
4. 没有 `.env`、密钥、大文件、`.venv` 进 diff；README 同步。
5. 命名、注释、输出能看懂；提交信息说清“为什么”。

## 刷题记录

每周 2 题（慢速 1 题），至少留 1 条四栏记录；不计入本章 Git 验收：

- 题目来源/题号或任务名：
- 模式：
- 时间复杂度：
- 卡点：

## 已知边界

- 只覆盖 8 行主表；不保证 `￥`、千分位、负价等第 5 章边界。
- 不写入文件；`report.txt` 只作为 `.gitignore` 示例，不在代码里生成。
- 分支名与远程路径是教学构造，不是团队规范。
