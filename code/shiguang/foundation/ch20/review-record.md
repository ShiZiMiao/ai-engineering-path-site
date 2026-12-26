# ch20 Pandas 参考实现 review record

## 意图

用一份合成的订单明细，演示 DataFrame 读入、缺失/重复/类型清洗、groupby 汇总、merge 商品表和端到端管线；给读者一个能跑、能改、能核对计数的最小参考实现。

## 改动

- 新建 `code/shiguang/foundation/ch20/`：`orders.csv`、`products.csv`、`make_orders.py`、`load.py`、`clean.py`、`group.py`、`merge_demo.py`、`pipeline.py`、`main.py`、`practice.py`、`tests/`。
- 新建 `README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；目录内 `.github/workflows/ci.yml` 是独立 CI，本书仓库入口是根 `.github/workflows/ch20.yml`。
- `products.csv` 从 ch19 复制，`cmp` 确认逐字节一致；不改 ch1–ch19。
- 订单样本按 `docs/case-shiguang.md` §6.3 登记：5 字段、60 行原始明细、56 条唯一业务键、seed=42、合成数据。

## 第 2 轮修改

- `tests/test_merge.py`：`_merge.value_counts()` 断言补 `right_only: 0`（Categorical 会列零计数类别）；正文 §5、README、CHECKLIST 同步。
- 正文表 20.4：`right` 行数从 56 改为 54；补“本例商品都能匹配，outer 才 56”。
- 正文 §2：原始状态筛选改为 `.str.strip() == "已完成"`，并说明直接 `==` 只 43 行、strip 后 48 行。
- 正文 §3/§8、README、CHECKLIST：`clean` 明确为三类计数；第四类未匹配由 `pipeline` 在 merge 后补。
- 正文 §2/§5/§7 加 `🔴 L3 深水区（可跳过）`；挑战标题加 `🔴`。
- 正文补 pandas 官方链接（IO/groupby/merging/10min/missing/SQL 对照）。
- `code/shiguang/foundation/ch20/.github/workflows/ci.yml` 改为可独立复制的 workflow；根 `.github/workflows/ch20.yml` 仍是本书仓库入口。
- 新增 `tests/test_pitfalls.py`：先去重后规范化、链式赋值不改原表、`.loc` 修复。

## 我跑了什么

- 本会话未获得 Python/Quarto 执行权限：`pytest`、`ruff check`、`ruff format --check`、`compileall`、`main.py`、`quarto render` 均未在本机运行。
- 已做静态/文本核对：
  - `wc -l orders.csv` = 61（表头 + 60 行）。
  - 去空格/引号/大小写后 `sort | uniq -d` 得到 4 个重复业务键：`O0001,SP001`、`O0002,SP004`、`O0013,SP001`、`O0014,SP002`。
  - `grep -c` 原始状态：已完成 48、已取消 6、退款中 4；去重后 44/6/4，另 2 行状态缺失。
  - `grep -c` 缺失：`unit_price` 3 行、`quantity` 2 行、`status` 2 行。
  - `cmp ch19/products.csv ch20/products.csv` 通过。
- 预期计数由固定 CSV 手工推演并写入 tests/README；未用 pytest 复跑。
- 审核方外部复核（2026-12-11）：
  - `python main.py merge` → `{'both':54,'left_only':2,'right_only':0}`。
  - `tests/test_pitfalls.py` 3 条直接执行通过。
  - `ruff check`、`ruff format --check`、15 个 `.py` 文件的语法编译通过。
  - 完整 `pytest` 未跑（复核环境未安装 pytest）。

## 我查了什么

- 正确性（静态）：`normalize_keys` 先 `strip`/`upper` 再去重；`parse_money`/`parse_quantity` 去符号后再 `to_numeric(errors="coerce")`；缺失行保留、不填 0；`amount` 的 NaN 传播；`groupby` 的 `size`/`count`/`sum`/`nunique`；`merge` 的 `left`/`inner`、`validate="many_to_one"`、`indicator`；`line_share` 分母 56。
- 测试：固定 CSV 上断言计数/金额；`test_pitfalls.py` 覆盖坑 2/4（先去重后规范化、链式赋值不改原表、`.loc` 修复）；`test_practice.py` 4 条逐条 skip；`test_pipeline.py` 用 `tmp_path`，不写绝对路径。
- 依赖：`pandas==2.3.3`（官方 What's New 页确认 2025-09-29 发布）、`pytest==9.0.3`、`ruff==0.14.0`；不引入 matplotlib/SQLAlchemy/sklearn。
- 数据：60 行原始明细；3 行价格缺失、2 行数量缺失、2 行状态缺失；规范化后 4 行重复；2 行 `SP099` 未匹配；成交额 8060 元。
- 安全：无密钥、无网络、无真实个人信息、无外部数据。

## 发现

- 本会话未运行：`pytest`、`ruff`、`format`、`compileall`、`main.py`、`quarto render`；尝试 `ruff check .`/`quarto --version` 被环境权限拦截；本记录不声称完整测试全绿。
- 审核方外部复核已确认：`main.py merge` 输出含 `right_only: 0`；`test_pitfalls.py` 3 条通过；`ruff check`/`format`/15 个 `.py` 语法编译通过；完整 `pytest` 未跑（环境无 pytest）。
- `requirements.txt` 按写作时版本锁定为 `pandas==2.3.3`、`pytest==9.0.3`、`ruff==0.14.0`；CI 首次运行可能暴露版本/格式差异。
- 预期输出基于提交的 `orders.csv` 手工计算；若 CSV 被改动，README/tests 的数字要同步。
- `make_orders.py` 用固定数量公式（`seed=42`）生成同一组行；提交的 `orders.csv` 对含空格字段加了引号，脚本重写后引号可能不同，但解析后的数据一致。
- 图 20.1 是 Mermaid 流程图；未做浅色/深色视觉检查。

## 结论

参考实现结构完整，静态计数与数据口径一致；审核方外部复核确认 `merge` 输出、`test_pitfalls.py` 3 条、`ruff check`/`format`/语法编译通过；**完整 `pytest` 未跑（环境无 pytest）**。第 2 轮已修已知的 `right_only` 断言、`right` 行数、筛选示例、计数口径、L3 标记、官方链接、目录内 CI 与坑 2/4 回归测试；发布前在装 pytest 的环境补跑完整 `pytest`。

## 残余风险

- 完整 `pytest` 未跑（复核环境未安装 pytest）；发布前需补跑。
- pandas 2.3.3 的 `merge` 已由复核实测；`StringDtype`/`float64` 转换、`pd.errors.MergeError` 等其余行为未逐一复跑。
- Windows 优先；macOS/Linux/CI 未验证。
- Mermaid 图未做实际渲染检查；失败时按任务书退回表格。
- 订单样本是合成数据，不是平台真实订单/规模；成交额/状态口径是教学口径，不是平台财务规则。
