# A12 自检清单

> 构造示例/测试夹具，不是数据集。工程门与 render 未实跑前标“待调度方实跑/未验证”；实跑后按实际更新。

- [ ] `python protocol_check.py --protocol fixtures/constructed_protocol_complete.json` 退出码 0，`missing_fields=[]`、`banned_terms=[]`（待调度方实跑）
- [ ] `python protocol_check.py --protocol fixtures/constructed_protocol_missing.json` 退出码 1，缺失字段可见（待调度方实跑）
- [ ] 缺文件路径退出码 2；`protocol_check.py` 不计算指标、不是模型能力门禁（README 与 CHECKLIST 写明）
- [ ] `python -m pytest -q`：除 `practice` 4 个 skipped 外全部通过（待调度方实跑）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .` 通过（待调度方实跑）
- [ ] 配对夹具 `constructed_pair_checks.csv` 只读公共 `contract.json` 的 `paired_cols` 与 `bootstrap_seed`，不新增 seed/契约
- [ ] `fixtures/` 三个文件在 `_note`、`fixtures/README.md`、`README.md`、`EVAL_PROTOCOL.md` 标“构造示例/测试夹具，不是数据集”
- [ ] 未复制 b02/c02 的五个脚本；训练 smoke test、复现核对、污染检查、judge 偏差不进 A12 验收
- [ ] `practice.py` 4 个 TODO，`tests/test_practice.py` 默认逐条 skip，不是环境问题
- [ ] 不重跑 A2 `eval --split test`、不改 A1–A11 与公共代码/夹具；不新增数据事实/ID/schema/seed/切分/gold
- [ ] `.gitignore` 覆盖 `out/`、`.venv/`、缓存；无密钥、无真实 PII、无网络请求、无大文件
- [ ] wrapper 有且仅有一对共享标记、中间只有空行；A12 生成章共享段与 `body.qmd` 一致
- [ ] **待主编裁决（跨公共源改动）**：第二轮审稿意见要求修改共享 `body.qmd`，已修改并同步 B2/C2 共享段；是否批准该跨公共源改动待主编确认。若不批准，回退 `body.qmd`、B2/C2 与 A12 共享段，仅在 wrapper 内处理
- [ ] wrapper 无内部案例编号、方向名、裸章号、手写图表号、别册方向内 ID；零新增图、不建 `book/track-a/assets/images/a12/`
- [ ] wrapper 无“A/B 设计见 A10”、无“方向 B/B9”；A/B 只作引子 + 基本逻辑回链基础册第 25 章 + 灰度/反馈闭环回链 A18 + 实验设计不在 A 册展开；A10 只在成本/延迟语境
- [ ] wrapper 无“固定样例是 A2/A3 具名产物”的误导；必做 3 已说明“固定样例”指固定输入 + 期望输出的做法；必做 2、自检 5 的五类归类已写明（A3 Mock 场景轨迹→软件测试）
- [ ] wrapper §1 不堆术语：一步只讲一件事；`KB.split` 仅元数据；A3 13 个构造场景为构造测试夹具；Wilson/配对差值/回归门禁等首次出现处标明 §7/§8 展开
- [ ] 共享 body 的 §6 五类类比与五行表一致；§7 双标表说明 v1/v2/tie 与 kappa 公式；§9 契约字段含 `id_col`/`group_col`/`time_col`/`preference_cols`/`allowed_values` 与 `FX`/`QX`/`FXR`；L3 段注明未实现、未验证（已同步 A12/B2/C2 共享段）
- [ ] 篇幅：全章 A12 8,295 CJK（调度方实测，≤8,300）；wrapper 正文 2,033 CJK（基于 body 6,262，上限 2,038；调度方实测）；B2 8,290、C2 8,291
- [ ] 预览/CI：`12-evaluation-system.qmd` 已加入 `book/track-a/_quarto.yml` 的 `chapters`；`a12` 已加入 `.github/workflows/track-a.yml` 依赖安装与离线循环；未改 `_quarto-publish.yml`、`index.qmd`、主 `book/_quarto.yml`、`published.txt`
- [ ] `python scripts/build_track_common.py --check` `ok: 12 shared chapter(s) up to date`（调度方实测）；`python scripts/check_merged_numbering.py` 与 `quarto render book/track-a` 待调度方实跑

## 未验证 / 已知项

- 远端 CI、macOS/Linux、干净环境重装：未验证。
- 真实模型/API、真实 LLM-as-judge、外部评测集：未运行/未验证（只给 L3 地图）。
- **公共源已知项 1**：公共 `code/shiguang/common/evaluation/README.md` 表述早于 A 册接入（写“方向 B/C 共用公共章”），留给调度方或后续公共源清理，不阻塞 A12。
- **公共源已知项 2**：公共 `code/shiguang/common/evaluation/RUNS.md` 的 21 条测试复跑记录待调度方更新；公共 RUNS 的字数/组装段已按调度方实测更新。
- 本会话作者环境未执行命令；`pytest`/`ruff`/`format`/`compileall`/`check_merged_numbering.py`/`quarto render`/`count_cjk.py` 均待调度方实跑、按实际回填 `RUNS.md`。
