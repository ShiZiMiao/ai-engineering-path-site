# A14 自检清单

> 测试夹具，不是数据集；不用于业务读数/不进入案例圣经。成本/容量为示例参数，非报价、非实测。
> 写作环境未执行命令；以下实跑项留待调度方或读者复跑后勾选，未勾选前一律视为未验证。

## 六条裁决落实

- [x] 裁决 1（薄封装范围与脚本名）：`code/shiguang/track-a/a14/serving_check.py` 单脚本承担 `--mode run` 六阶段、`--mode overload`/`--keep-overload`、`--gate` 接 A12 回归门禁；`practice.py` 4 个 TODO（`triage_symptom`、`cost_per_million_tokens`、`required_instances`、`pick_form`）；不复制 b12/c04 代码；不调用 A13 的 `deploy_pipeline.py`，正文与 README 写明“先过 A12 回归门禁、再走 A13 发布门禁”的分工与本册薄封装不互相调用。
- [x] 裁决 2（L1/L2 严格离线）：L1/L2 与练习仅 CPU-only、离线、Python 3.12 标准库，无 GPU/Docker/API key/云/引擎命令或截图；真实 vLLM/SGLang/GPU/量化/云端推理只在 §10 L3 地图与 L3 选做，标“未验证、可跳过、不纳入统一验收”，不作后续硬门槛。
- [x] 裁决 3（预览与 CI 接线）：起草交付时在 `book/track-a/_quarto.yml` 的 `chapters` 加 `14-inference-optimization.qmd`，在 `.github/workflows/track-a.yml` 加 `a14` 依赖安装与离线循环；未动 `_quarto-publish.yml`、`index.qmd`、主 `book/_quarto.yml`、`published.txt`，不发布。
- [x] 裁决 4（§1 回链与日志/健康口径）：wrapper §1 按名称回链 A2 的 RAG 工程化与检索索引、A5 `/healthz`+Request ID 日志、A10 成本与 P50/P95、A12 评测协议/回归门禁/复现清单、A13 发布门禁/回滚清单，不写读数、平台名、裸章号或 `§N` 指代；章首与 §1 写明“A5 `/healthz` 是应用层健康检查，不是推理就绪端点；A5/A13 请求日志字段与 `inference-deploy` 配置契约日志字段是两套口径”。
- [x] 裁决 5（公共源已知项）：本轮审核修订已修正公共源 `body.qmd` 的 RPS 类比“每秒进店客人”、配置契约“最大输出 ≤ 上下文”与重试退避线性下界说明；`GLOSSARY.md:1450/1453` 同步；A14/B12/C4 共享段已重生成；未因遗留项停止起草。
- [x] 裁决 6（零新增图）：复用共享 body 的 1 张 Mermaid（`@fig-inf-1-chain`）与 10 张表（`@tbl-inf-1-metrics`～`@tbl-inf-10-l3`）；未建 `book/track-a/assets/images/a14/`，未新增 SVG 或动画。

## 正文与结构

- [x] wrapper `book/common/inference-deploy/wrapper-a.qmd`：YAML `crossref`、H1 `# 部署与推理优化`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、共享标记恰好一对且中间只空行、章末 `## 本章练习与验收 {.unnumbered}`
- [x] 生成章 `book/track-a/14-inference-optimization.qmd` 由 `scripts/build_track_common.py` 生成；共享段与 `body.qmd` 一致，未手改共享段
- [x] 三概念簇沿用公共源（C-INF-1/2/3），wrapper 不另加；§1 不计簇，L3 不计簇
- [x] 正文不写内部案例编号、方向名、裸章号、手写图表号；基础册引用均带“基础册”前缀
- [x] 两层退出码口径在正文、README、RUNS 写清；`quality_gate` 只有 `required`/`not_required_by_quantization_choice` 两种取值，`not_applicable` 是托管 API 的 `quantization` 取值
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`book/track-a/index.qmd`、`published.txt`、`docs/case-shiguang.md`；本轮已按审核修订修改 `book/common/inference-deploy/body.qmd`、`GLOSSARY.md`、公共夹具/契约/`selection.py`/公共测试并重生成 A14/B12/C4 共享段

## 代码与文档

- [x] `code/shiguang/track-a/a14/`：`serving_check.py`、`practice.py`、`tests/test_a14.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；不建 `fixtures/`
- [x] 依赖：`requirements.txt` 只锁 `pytest==9.2.0`、`ruff==0.17.1`（与 A12/A13 同批）；不引入第三方运行时依赖
- [x] 公共包只读复用：六阶段走 `common/inference-deploy/main.py`，回归门禁走 `common/evaluation/main.py gate`；不复制、不改写公共包
- [x] 过载四副本只写 `out/overload/`，不改公共夹具源；`--keep-overload` 复用且不覆盖手工改动
- [x] `--gate` 必须含 `degrade`（否则退 2）；按 gate `status` 判阻断（公共 `skip` 退 0，a14 仍阻断）；`evaluation_evidence` 写非空字符串且不写指标数值；`quality_gate` 保持 `required`
- [x] 练习断言只在 `tests/test_practice.py`（4 条），`test_a14.py` 不重复练习断言，避免 skip 计数与 README 不一致

## 实跑与工程门（待调度方实跑）

- [ ] `python scripts/build_track_common.py --check` 0 diff
- [ ] `python scripts/check_merged_numbering.py`
- [ ] `python -m pytest -q`（预期 `test_a14.py` 17 条 + `test_practice.py` 4 条；practice 未实现时 4 条 skip）
- [ ] `python -m ruff check .` / `python -m ruff format --check .` / `python -m compileall -q .`
- [ ] 公共包六个子命令与 `a14` 默认/过载/门禁/缺失输入命令
- [ ] `quarto render book/track-a` 与 Mermaid 目检

## 未验证 / 已知项

- 远端 CI（`track-a.yml`）、macOS/Linux、干净环境重装：未验证。
- 真实引擎/GPU/量化/云端推理/真实压测：只给 L3 地图与 L3 选做，未运行/未验证。
- 公共源已知项已修正：`body.qmd` RPS 类比改为“每秒进店客人”，`GLOSSARY.md:1450` 同步，`GLOSSARY.md:1453` 配置契约改为“最大输出 ≤ 上下文”；A14/B12/C4 共享段已重生成。
