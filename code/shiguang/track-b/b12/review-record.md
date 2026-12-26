# B12 AI 代码审查记录（review record）

> 测试夹具，不是数据集；不用于业务读数/不进入案例圣经。成本/容量为示例参数，非报价、非实测。
> 本文件是作者写作时的审查记录；读者复跑后请在自己的副本里记录实跑结果，不需要修改本文件。写作环境未执行命令，以下为静态审查记录，工程门结果请调度方复跑后回填 `RUNS.md`。

## 意图

- 为方向 B 第 12 章（B12）《部署与推理优化》提供一套可离线复跑的最小教学代码：编排公共 inference-deploy 六个子命令、演示过载副本、把 B2 模型能力回归门禁接入降级/量化版本质量门、练习与测试。
- 守住边界：不重造公共检查逻辑，不做真实推理引擎/GPU/压测；不改共享正文、公共代码与公共夹具；不新增外部图。

## 改动（审查范围）

- `book/common/inference-deploy/wrapper-b.qmd`（B 册 wrapper：章首、§1 真实一天、章末练习/验收）
- `book/common/inference-deploy/body.qmd`（第 1 轮修正：prefill/decode/token 解释、成本中间算式、RPS/SLO 定义、引擎机制简注、灰度悬空指向、config 副本说明、`selection.py` 文件名、venv 安装提示、pytest/ruff 区分、L3 云端/托管推理行）
- `book/track-b/12-inference-optimization.qmd`（共享段取自 `body.qmd`；第 1 轮同步）
- `book/track-b/_quarto.yml`（只加一行章条目，仅本地预览）
- `GLOSSARY.md`（新增 B12 术语行与章节口径说明）
- `code/shiguang/track-b/b12/`：`serving_review.py`（新增 `--candidate` 别名）、`practice.py`、`tests/test_b12.py`（新增参数别名测试）、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`、`.gitignore`

## 我跑了什么

- **未跑任何命令**：写作环境无法执行 python/pytest/ruff/compileall/quarto（被环境权限拦截）；`RUNS.md` 中相应行均标“未跑/未验证”。
- 仅做只读文本检查：确认 `wrapper-b.qmd` 恰好一对共享标记、中间只空行；生成章共享段与 `body.qmd` 逐字一致；公共 `body.qmd`、`wrapper-c.qmd`、公共 `fixtures/` 与 `contract.json` 未被修改；粗算正文 CJK 约 8,280（共享体约 6,244 + wrapper 正文约 2,035），以 `scripts/count_cjk.py` 为准。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 共享源边界 | 改公共源 4 处事实/术语问题后重生成；`wrapper-c.qmd`、公共 `fixtures/` 与 `contract.json` 未改；更新后的 `body.qmd` 与 B12、C4 生成章共享段哈希一致 | 通过（静态） |
| 公共复用 | 六阶段走 `common/inference-deploy/main.py`；门禁走 `common/evaluation/main.py gate` | 通过（静态） |
| 文档—代码接口一致性 | `README.md`、`RUNS.md`、wrapper 必做 7 的命令形参（`--candidate`、`--gate-candidate`、`--gate`、`--mode overload`、`--keep-overload`、`--stages`）逐项对照 `serving_review.py` 的 `build_parser()`；`--candidate` 已注册为 `--gate-candidate` 的别名，并新增解析测试 | 通过（静态；待实跑） |
| `--gate` 语义 | `--gate` 必须含 `degrade`（否则 ValueError → 退 2）；按 `gate.status` 判定，仅 `pass` 放行；公共 `gate` 对 `skip` 退 0，b12 映射为阻断；`evaluation_evidence` 只写 status 与命令/夹具引用，不写指标数值 | 通过（静态；待实跑） |
| 退出码分层 | 公共 `main.py` 参数/输入/契约错误走 stderr `error:` + 退 2（无 JSON `status="error"`）；`serving_review.py` 汇总层才有 `status="error"` 与退 2 | 通过（静态） |
| 过载副本 | 四副本与子命令一一对应；只写 `out/overload/`，不改公共夹具源；`--keep-overload` 不覆盖手工改动；`config_overload.json` 保持自洽为 `ok` 已在正文说明 | 通过（静态；待实跑） |
| 路径解析 | 命令行路径按调用者 cwd 解析为绝对路径再交给公共脚本 | 通过（静态；待实跑） |
| 公共文件名与取值 | 正文目录列表 `selection.py` 与磁盘一致；`quality_gate` 只有 `required`/`not_required_by_quantization_choice` 两种取值，`not_applicable` 是托管 API 的 `quantization` 取值（对照 `selection.py` 与 `contract.json`） | 通过（静态） |
| 测试覆盖计数 | `test_b12.py` 20 条 + `test_practice.py` 4 条 = 24 条；未实现 `practice` 时 8 条断言 skip（两文件各 4 条） | 通过（静态；待实跑） |
| 夹具声明 | 本目录文档与公共夹具均标“测试夹具/示例参数”；未新建 `b12/fixtures/` | 通过（静态） |
| 正文口径 | §1 含 B 侧映射与术语解释、不点名案例、无平台读数；「本章怎么读」含 C12 边界；章末两层退出码口径与 README 一致；L3 地图含云端/托管推理行 | 通过（静态） |
| 术语表 | GLOSSARY 新增 B12 术语行与章节口径说明（SLA、RPS、部署形态、prefill/decode、配置契约、Liveness/Readiness、质量门、排队、重试放大、熔断、headroom/used/usage_ratio、灰度/Canary） | 通过（静态） |
| 工程门 | pytest/ruff/format/compileall/`build_track_common.py --check` | 未跑（待调度方实跑） |

## 发现（第 1 轮修订后）

- 上一版审查未发现文档与代码接口不一致（`--candidate` 未注册为参数、`quality_gate` 取值写成三种、目录列表 `select.py` 与磁盘 `selection.py` 不符、`ruff` 归为软件测试、灰度指路悬空、`RPS`/`SLO` 未定义、L3 地图缺云端推理行、测试 skip 计数写成 4 条而实际 8 条、GLOSSARY 缺 B12 条目）。本轮逐项修正并补齐接口一致性检查与参数别名测试。
- 无新发现的阻塞问题；待实跑确认 pytest/ruff/format 与公共模块子进程行为。

## 结论

- 第 1 轮问题已逐项修正，可进入调度方实跑与复审；L1/L2 离线路径完整，L3 真实环境仅地图并标未验证。

## 残余风险

- 写作环境仍未能运行 `scripts/build_track_common.py`，生成章共享段与 `body.qmd` 已做哈希核对（B12、C4 两章一致）；调度方需复跑 `python scripts/build_track_common.py --check` 确认 0 diff。公共 `body.qmd` 本轮有更新，C4 生成章共享段已同步更新。
- 公共 `gate` 的 `status`/`skipped` 字段若变更，`serving_review.py` 需同步。
- 共享正文 §6 的 `c04` 薄封装示例文本仍在 B12 生成章中，已用 README 消歧句说明；共享源中性化留后续公共源变更。
