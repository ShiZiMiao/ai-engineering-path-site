# B1 数据管道与标注：只读派生视图与数据测试

> **派生视图声明**：本目录在运行时只读派生自 `docs/case-shiguang.md` §6.12（合成买家 90 天行为表），不改源、不落盘源数据、不发布；本文件与数据卡是**教学运行产物**。`fixtures/` 与构造双标表是**构造示例/测试夹具，不是数据集**；不用于业务读数、不作为验收标准答案。

本目录是方向 B 第 1 章（B1）的专属薄封装与练习：只做 §6.12 的只读派生视图、角色映射与检查调用，不重造通用清洗/去重/切分/kappa（在公共模块 `code/shiguang/common/data-pipeline/`）。Python 3.12；CPU-only、离线；无 GPU、无 API key。

## 1. 目录

```text
code/shiguang/track-b/b01/
├── README.md            # 本文件
├── requirements.txt     # numpy、pandas、pytest、ruff（版本与基础册第 32 章对齐）
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── view.py              # 只读派生 §6.12 视图；可选只读 §6.3 订单表
├── contract.json        # §6.12 角色映射；time/group/text/label/split 角色为 null
├── run_checks.py        # 调公共源 checks.run_checks，写 out/check.json
├── practice.py          # 4 个 TODO；未实现项 pytest.skip
├── fixtures/            # constructed_double_label.csv（构造示例/测试夹具，不是数据集）
├── tests/               # pytest：软件测试 + 数据测试
├── DATA_CARD.md         # 派生视图数据卡
├── RUNS.md              # 实际跑过的命令与结果
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与派生说明

| 项 | 设定 |
|---|---|
| 来源 | 运行时只读调用 `code/shiguang/foundation/ch32/data.py` 的 `generate_users(seed=2032)`；不复制生成器、不改源、不把源数据写入文件 |
| 派生关系 | **派生视图，来源 §6.12，不改源；教学运行产物**；不是新数据集，不是 §6.3 的聚合 |
| 字段与行数 | 600 行、`user_id` + 7 个行为列（`orders_90d`、`gmv_90d`、`views_90d`、`active_days_90d`、`days_since_last_active`、`return_rate`、`category_count`）；缺失 0、重复 0；不新增字段/ID/seed/切分/标签 |
| 角色 | `id_col=user_id`；`time_col`/`group_col`/`text_col`/`label_col`/`split_col` 均为 `null`（§6.12 无日期列、无分组、无标签、无 split） |
| 边界 | 90 天窗口、无日期列、不做时间趋势；独立教学表，不与 §6.3 订单表关联、不 join、不对账；隐藏生成标签不读取、不当业务结论 |
| 可选对照 | `view.load_orders_readonly()` 只读 §6.3 `orders.csv`（60 行原始、56 条唯一业务键）作单表清洗对照；不 join §6.12、不对账 |
| 许可/隐私 | 数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名（本视图无行字段 `license`；教学示例标签只写在卡片许可栏） |

`fixtures/constructed_double_label.csv`：16 行二分类双标，列 `row,rater1,rater2`，标注员为甲/乙（不是 `A1/A2`）；只用于算 raw agreement 与 Cohen's kappa，**构造示例/测试夹具，不是数据集**。

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b01
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b01
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`view.py` 会只读调用基础册第 32 章生成器 `code/shiguang/foundation/ch32/data.py`，需要该文件存在；它依赖 `numpy`、`pandas`，已列在 `requirements.txt`（版本与基础册第 32 章 `requirements.txt` 一致），上面的安装步骤会一并装好。缺依赖时 `view.py` 给出明确提示；缺路径时给出明确错误，不静默造数。

## 4. 命令与预期输出

```powershell
python run_checks.py
python run_checks.py --out out/check.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

公共模块命令（可在 `b01` 或公共模块目录运行；`main.py` 同目录的模块会自动加入 `sys.path`）：

```powershell
python ..\..\common\data-pipeline\main.py kappa --pairs fixtures\constructed_double_label.csv --out out\kappa.json
```

或进入公共模块目录运行：

```powershell
cd ..\..\common\data-pipeline
python main.py kappa --pairs ..\..\track-b\b01\fixtures\constructed_double_label.csv --out ..\..\track-b\b01\out\kappa.json
```

`run_checks.py` 输出 JSON：`schema`、`distribution`、`leakage` 各自 `status`（`pass`/`fail`/`skip`）、`reasons`，以及 `skipped`（有则列出）。在 §6.12 视图上的预期：`schema` 为 `pass`；`distribution` 为 `pass`（缺失率阈值 0.0）；`leakage` 为 `skip`，原因写明“契约 split_col 为 null，无法按 split 检查泄漏”。退出码：0 无 `fail`；1 有 `fail`；2 输入/参数错误。`out/check.json` 只记状态与原因，不写业务读数、不落盘派生数据行、不冒充源数据；`out/` 不入 git。

## 5. 数据边界与未验证项

- 不修改 `docs/case-shiguang.md` §6.12/§6.3；不发布为数据集；不新增数据登记条目。
- 若以后要把派生视图落盘为可复现数据文件、进入验收/正文统计，或增加新字段/ID/seed/切分/标签：先按仓库案例数据登记规则新增条目再写章节。
- 夹具（公共模块 `fixtures/` 与本目录 `fixtures/constructed_double_label.csv`）均按“构造示例/测试夹具，不是数据集；不用于业务读数”处理；公共模块时间戳夹具用于时间切分/泄漏验证，不用它反推 §6.12 有日期列。
- 未验证项：Windows 实机命令、macOS/Linux、CI 结果以实际运行为准（本机未复跑则标“未验证”）；`ruff` 未安装时 `python -m ruff check .` 会报模块不存在。
- 写作时主流做法是“契约 + 台账 + 三类数据测试 + 数据卡”；工具与 API 请查最新官方文档：pandas <https://pandas.pydata.org/docs/>、pytest <https://docs.pytest.org/>。
