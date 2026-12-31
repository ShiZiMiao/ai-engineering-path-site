# A14 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“待调度方实跑”；离线检查不是平台真实读数、模型评测或真实 judge 结果。
> 测试夹具，不是数据集；不用于业务读数/不进入案例圣经；成本/容量为示例参数，非报价、非实测。

## 1. 意图

在 A13 上线部署与发布门禁之后，用离线 CPU-only 的教学代码接上“部署与推理优化”：编排公共 `inference-deploy` 六个子命令、用 `out/overload/` 副本做过载演练、把 A12 模型能力回归门禁接入降级/量化版本质量门，并留 4 个练习 TODO；不重复实现公共包，不做真实推理引擎/GPU/量化/云。

## 2. 改动摘要

- 新增 `book/common/inference-deploy/wrapper-a.qmd`：YAML `crossref`、H1 `# 部署与推理优化`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（A2 的 RAG 工程化与检索索引、A5 `/healthz`+Request ID 日志、A10 成本与 P50/P95、A12 评测协议/回归门禁、A13 发布门禁/回滚清单之后的一天；写明健康/就绪与两套日志字段口径）、共享标记与章末（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 / 用时 / 下一章问题 A15 / 主流做法）。零新增图。
- 生成章 `book/track-a/14-inference-optimization.qmd`：由 `build_track_common.py` 生成；共享段与 `body.qmd` 一致。
- 新增 `code/shiguang/track-a/a14/`：`serving_check.py`（六阶段编排 + `--mode overload`/`--keep-overload` + `--gate` 接公共 `evaluation` `gate`）、`practice.py`（4 个 TODO：`triage_symptom`、`cost_per_million_tokens`、`required_instances`、`pick_form`）、`tests/test_a14.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；不建 `fixtures/`。
- 本轮小修：`body.qmd` 补回 §2/§3 收束句（连同 §4/§6 两处恢复，共 8 处）；`wrapper-a.qmd` 练习 3 补在 `a14` 下建 `out/` 与复制两份夹具的 PowerShell 命令，练习 5 补指数退避人工核对；`config_check.py` 的 `retry_budget_vs_timeout` 通过/失败文案标明“线性下界（未含指数退避，指数下界需人工核对）”；A14/B12/C4 共享段已重生成。
- `book/common/modules.json`：`inference-deploy.targets.a.pending` 由 `true` → `false`。
- 本轮审核修订：`book/common/inference-deploy/body.qmd` 恢复/保留 4 处收束句与“只记平均值…”句；`GLOSSARY.md:1450/1453/1455` 同步；公共夹具与选型文案术语统一为“回归门禁”：`fixtures/contract.json`、`fixtures/fixture_degrade_thresholds.json`、`selection.py`、`tests/test_inference_deploy.py`；`wrapper-a.qmd` 恢复选做 1、挑战 2–3、主流做法段并压缩 §1/练习/验收措辞；A14/B12/C4 生成章共享段已重生成。
- 预览挂载：按 A12/A13 先例补 `book/track-a/_quarto.yml` 的 `chapters` 与 `.github/workflows/track-a.yml` 的依赖安装行与 `for d in ... a14` 离线循环；未动主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`index.qmd`、`published.txt`，不发布。

## 3. 我跑了什么

- 作者环境**未执行命令**：`serving_check.py`、`pytest`、`ruff check .`、`ruff format --check .`、`compileall`、`build_track_common.py --check`、`check_merged_numbering.py`、`quarto render`、`count_cjk.py` 均未执行（工具权限拦截），待调度方实跑；`RUNS.md` 未预填读数。
- 静态核对：wrapper 共享标记恰好一对、中间只有空行；生成章共享段与 `body.qmd` 逐字一致；wrapper 无内部案例编号/方向名/裸章号/手写图表号/`§N` 指代；本轮已按审核修订修改 `body.qmd`、`GLOSSARY.md`、公共夹具/契约/选型文案/公共测试（仅术语同步）并重生成 A14/B12/C4 共享段；未改 `wrapper-b/c`。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 裁决落实 | 六条裁决逐条落进 wrapper、README、CHECKLIST：薄封装单脚本且不调用 A13；L1/L2 严格离线、真实环境只放 L3；预览与 CI 接线；§1 回链 A2–A13 并写两套日志/健康口径；公共源已知项按本轮审核修订修正并重生成共享段；零新增图 |
| 公共复用 | 六阶段走 `common/inference-deploy/main.py`；门禁走 `common/evaluation/main.py gate`；不复制公共检查逻辑；不调用 A13 的 `deploy_pipeline.py` |
| 退出码/汇总 | `overall_status` 与 `exit_code_for` 沿用公共口径：0 仅 `ok`，1 `fail`/`ok_with_skip`/`skip`，2 `error`；公共 `main.py` 参数/输入/契约错误走 stderr `error:` 退 2（无 JSON `status="error"`） |
| 门禁先红后绿 | `--gate` 默认 pass 写入降级副本后 degrade 通过；退化候选 fail 写入 → 整体阻断；缺失候选 → error；公共 `gate` 对 `skip` 退 0 而 a14 按 `status` 判阻断 |
| 文档—代码接口一致性 | README/RUNS/wrapper 命令形参与 `build_parser()` 逐项对照：`--mode run|overload`、`--stages`、各阶段参数、`--overload-dir`、`--keep-overload`、`--gate`、`--gate-baseline`、`--gate-candidate`/`--candidate`、`--gate-out`、`--out`；`--gate` 不含 `degrade` 退 2；`evaluation_evidence` 非空且不含指标数值 |
| 过载副本 | 四副本与子命令一一对应；只写 `out/overload/`，不改公共夹具源；`--keep-overload` 不覆盖手工改动；`config_overload.json` 仍自洽为 `ok` |
| 练习断言 | `practice.py` 4 TODO 与 `test_practice.py` 断言一致（8.333333、实例数 2/3、形态与 `quality_gate`）；`test_a14.py` 不重复练习断言 |
| 边界与数据 | 不新增数据事实/ID/schema/seed；不改 A1–A13 与 A2 数据/读数；不重跑 A2 评测；夹具声明齐全；不断言真实引擎/GPU/量化/云结论 |
| 公共源已知项 | 本轮审核修订已修正 `body.qmd` RPS 类比“每秒进店客人”、配置契约“最大输出 ≤ 上下文”、重试退避线性下界说明与回归门禁/发布门禁术语；`GLOSSARY.md:1450/1453/1455` 同步；公共夹具 `contract.json`/`fixture_degrade_thresholds.json`、`selection.py`、`tests/test_inference_deploy.py` 术语统一为“回归门禁”；A14/B12/C4 共享段已重生成 |

## 5. 发现与残余风险

- 作者环境未执行命令，残余风险：`ruff format` 可能微调换行；`pytest` 断言需实跑确认；`count_cjk.py` 实测值若超 8,300 需再压 wrapper（不改 `body.qmd`）；公共 `evaluation gate` 的字段若变更，`serving_check.py` 需同步。
- 本轮已静态复算字数（待调度方实跑复核）：A14 全文 8,954、去代码块 8,920、章首 624、正文 8,296（≤8,300，余量 4）；wrapper 2,581（正文 1,957）；`body.qmd` 去代码块 6,339。已见 `RUNS.md`。
- 公共源已知项本轮已修正：公共 `body.qmd` 的 RPS 类比改为“每秒进店客人”、补重试退避线性下界与指数退避公式、统一回归门禁/发布门禁术语；`GLOSSARY.md:1450/1453/1455` 同步；公共夹具 `contract.json`/`fixture_degrade_thresholds.json`、`selection.py` 与公共测试的“评测门/回归门”已统一为“回归门禁”；A14/B12/C4 共享段已重生成。
- 真实 vLLM/SGLang/GPU/量化/云端推理：只给地图与 L3 选做，未运行、未验证。

## 6. 结论

改动口径已在 wrapper、生成章、a14 代码、测试与文档中对齐；作者环境未执行命令，工程门与 render 待调度方实跑并按实际回填 `RUNS.md`；在实跑通过前，不宣称“已通过工程门”。
