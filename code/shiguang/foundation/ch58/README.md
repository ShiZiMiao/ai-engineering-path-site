# 第 58 章 复盘：实验档案审计器

本目录用纯标准库演示“三份构造档案 → 证据链盘点 → 五项数据质量 → 成本归一 → 结论强度 → 一页报告骨架”。

- **不训练模型、不调用 API、CPU 秒级**；运行时零第三方依赖。
- 三份档案（p2/p3/diffusion）是 `archive.py` 运行时生成的**审计副本**（`gen_seed=2201`），不是第 11/20/21 章的数据复用；缺陷是人为植入的，不代表原章节存在这些问题。
- 报告只填证据与占位，缺证据处保留“未验证”；缺费率显示“未配置费率”，不显示金额。
- 本章不评价平台真实能力，不把构造读数外推。

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch58
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

**工程豁免**：本章无密钥、无 API、运行时零第三方依赖，因此没有 `.env`、没有 lock 文件；`pytest`/`ruff` 是开发依赖，版本固定在 `requirements.txt` 与 `pyproject.toml`。这不是遗漏。

## 运行

```powershell
python main.py archive      # 生成 archive/p2、p3、diffusion 与 summary.json
python main.py inventory    # 证据链盘点；写 results/manifest.json
python main.py quality      # 五项数据质量；写 results/quality.json
python main.py cost         # 成本归一；写 results/cost.json、cost.csv
python main.py claims       # 结论强度；写 results/claims.json
python main.py report --project p2   # 一页报告骨架；写 results/REPORT-p2.md
python main.py all          # 全链；重建 archive，三份报告
```

## 预期输出（形状）

```text
archive: ['p2', 'p3', 'diffusion']
manifest: ['p2', 'p3', 'diffusion']
quality: ['p2', 'p3', 'diffusion']
cost rows: 13
claims: ['p2', 'p3', 'diffusion']
report: results/REPORT-p2.md
```

具体读数以 `results/manifest.json`、`quality.json`、`cost.csv`、`claims.json` 为准。本章正文的构造读数与这些文件一一对应；若本机复跑后数字不同，以复跑结果为准，并同步 `docs/case-shiguang.md` §6.26。

## 六个动作

| 动作 | 读什么 | 写什么 | 回答什么问题 |
|---|---|---|---|
| `archive` | 无 | `archive/` | 三份审计副本长什么样 |
| `inventory` | 三卡、run/config/metrics/claims | `results/manifest.json` | 证据链缺哪环 |
| `quality` | corpus/items/images/annotation | `results/quality.json` | 数据配不配支撑结论 |
| `cost` | `cost.json` | `results/cost.json`、`cost.csv` | 成本单位/口径是否可比 |
| `claims` | `claims.json` + 证据文件 | `results/claims.json` | 每条结论能标到哪一级 |
| `report` | 上述结果 | `results/REPORT-*.md` | 一页报告还缺什么 |

## 测试与工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
pytest
```

测试覆盖已登记的构造缺陷：p2 的 8 条重复/2 对近重复/2 对跨 split 泄漏/5 条缺许可；p3 的 4 个 item 跨 split/6 个 item 缺 gold；diffusion 的 train 缺“书”类；成本的三类口径问题；8 条 claim 的分级。图像只到 CSV 元数据层，配置/来源路径由 `inventory`/`cost` 检查存在性。

**本环境未执行 Python**：以上命令由调度方实跑；未跑项按“待调度方实跑”记录，见 `CHECKLIST.md` 与 `review-record.md`。旧 `archive/`/`results/` 已在 `.gitignore`；交付前请删除旧目录（或跑 `python main.py all` 覆盖），不要引用其中的旧读数。

## 文件

```text
ch22/
├── common.py            # 路径、读写、级别顺序
├── archive.py           # 三份构造档案（gen_seed=2201）
├── inventory.py         # 证据链盘点
├── quality.py           # 五项数据质量
├── cost.py              # 成本归一（不折金额）
├── claims.py            # 结论强度分级/改写提示
├── report.py            # 一页报告骨架
├── main.py              # archive/inventory/quality/cost/claims/report/all
├── configs/rates.example.json   # 费率模板；全 null
├── tests/test_audit.py
├── SCHEMA.md            # 接入自己档案的字段说明
├── CHECKLIST.md
├── review-record.md
├── requirements.txt
└── pyproject.toml
```

## 边界

- 三份档案是合成教学构造；不是平台真实商品/规模/实验；不引用第 11/20/21 章读数。
- 档案只生成 CSV/JSON/Markdown 元数据，不生成 PNG；`images.csv` 的 `path` 是逻辑路径，质量检查只到元数据层。
- 缺陷是人为植入的，用于演示审计；不代表原章节数据或代码有问题。
- 成本只列原生单位（秒/人时/token/次数）；不折金额；不写单价。
- 结论四级只标结论，不标读数；第 56 章的“本机实测/估算/未实测”仍用于读数来源。
- 不生成图、不做 Web UI、不自动写结论；报告中的 `<待人工填写>` 必须由读者补。
- 不用于生产评测平台、实验追踪系统、RAG/Agent 评测或训练/对齐评测；这些分别在方向 A/B/C。
