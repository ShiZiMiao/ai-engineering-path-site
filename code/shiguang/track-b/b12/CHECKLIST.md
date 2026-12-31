# B12 自检清单

> 测试夹具，不是数据集；不用于业务读数/不进入案例圣经。成本/容量为示例参数，非报价、非实测。
> 写作环境未执行命令；以下实跑项留待调度方或读者复跑后勾选，未勾选前一律视为未验证。

## 七条裁决落实

- [x] 裁决 1（B 侧映射方案 A）：wrapper §1 用 1–2 句写“推荐/排序/风控在线模型一次前向输出分数，没有逐 token decode 段；读指标时对应‘排队 + 单次前向延迟 + 批内分摊’，链路分段、尾部延迟、容量/成本/配置/降级方法相同”；不改指标名、不加公式与术语、不写推荐模型的每百万 token 换算、不引 B10/B11 读数。
- [x] 裁决 2（薄封装单脚本）：`serving_review.py` 单脚本承担六阶段、`--mode overload`、`--keep-overload`、`--gate`；`practice.py` 4 个 TODO；不新建 `b12/fixtures/`，副本写 `out/`；`--gate` 不含 `degrade` 退出 2；与 B11 发布门分工，不进发布清单。
- [x] 裁决 3（不新增插图）：未创建 `book/track-b/assets/images/b12/`，复用共享 body 的 1 张 Mermaid 图与 10 张表。
- [x] 裁决 4（本地预览）：`book/track-b/_quarto.yml` 只加一行 `- 12-inference-optimization.qmd`；`_quarto-publish.yml`、主 `book/_quarto.yml`、`published.txt`、`index.qmd` 未改。
- [x] 裁决 5（不点名案例）：§1 不出现“拾光集市”与平台事实；不新增案例编号/读数；只按名称回链 B2/B10/B11 交付物。
- [x] 裁决 6（C12 边界）：wrapper「本章怎么读」写明“引擎内部机制与量化算法细节见 C12《推理引擎与量化》（跨册，可选，不在本章验收）”。
- [x] 裁决 7（`--gate` 以 status 阻断）：仅 `pass` 放行，`fail`/`skip`/`error` 整体退出非 0；结果写入 `out/degrade_gated.json` 的 `degraded_version.evaluation_evidence`（非空字符串，写 status + 命令/夹具引用，不写指标数值），`quality_gate` 保持 `required`；公共 `gate` 对 `skip` 退 0，b12 按 `status` 自行映射，不改公共源。

## 第 1 轮审核修订落实

- [x] 问题 1/11（`--candidate` 不存在）：`serving_review.py` 的 `--gate-candidate` 注册别名 `--candidate`（`dest="gate_candidate"`）；wrapper 必做 7、README、RUNS 命令可照抄执行；新增 `test_gate_candidate_alias_matches_gate_candidate` 解析测试。
- [x] 问题 2（`quality_gate` 三种取值）：wrapper 必做 8 改为 `quality_gate` 两种取值（`required`/`not_required_by_quantization_choice`）与托管 API 的 `quantization` 为 `not_applicable`；与 §3 正文一致。
- [x] 问题 3/12（`select.py` 应为 `selection.py`）：`body.qmd` 目录列表与生成章改为 `selection.py`（并注明 CLI 子命令名仍是 `select`）。
- [x] 问题 4（`ruff` 归为软件测试）：`body.qmd` 与生成章改为“`pytest` 是软件测试，验证程序行为与边界；`ruff` 是代码风格与静态检查，不执行程序”。
- [x] 问题 5（灰度悬空指向）：删除“具体做法回上线部署章”，改为“只点名、不展开；本章主路径用发布门禁、回滚与降级阶梯保证可回退”；与 B11 口径一致。
- [x] 问题 6/13/14/15（术语）：`RPS`、`SLO`、`prefill`/`decode`/`token` 首次出现给一句话定义/类比；§1 解释“一次前向”“批内分摊”“逐 token decode”；六个引擎机制加简短中文注释并说明不出现在本章夹具或 `select` 输出里。
- [x] 问题 7（GLOSSARY 缺 B12 条目）：`GLOSSARY.md` 新增 SLA、RPS、部署形态、prefill/decode、配置契约、Liveness/Readiness、质量门、排队、重试放大、熔断、headroom_ratio/used_ratio/usage_ratio、灰度（发布）/Canary 行与 B12 章节口径说明；注明与第 46 章 `canary / 哨兵样本` 不同义。
- [x] 问题 8/19（L3 地图缺云端推理/真实压测行；A14/C4 未说明）：`@tbl-inf-10-l3` 新增“云端/托管推理与真实压测”行；必做/验收补 C12/B13/B14 章名并说明 A14 与 C4 是共用同一公共核心的另两册章。
- [x] 问题 9（skip 计数）：README、RUNS 改为 24 条用例（`test_b12.py` 20 + `test_practice.py` 4），未实现 `practice` 时 8 条 skip（两文件各 4 条）。
- [x] 问题 10（review record 未发现接口不一致）：更新 `review-record.md` 的“我查了什么/发现”，新增文档—代码接口一致性核对与参数别名测试说明。
- [x] 问题 16（成本中间算式）：`@tbl-inf-2-cost` 补 `2×1×12×720 = 17,280` 与 `2×800×0.5×720×3600 = 2,073,600,000` 两个中间算式。
- [x] 问题 17（命令块缺安装前置）：§6 正文写“首次运行先按 README 建 venv 装 `pytest`/`ruff`，否则报 `No module named`；装好后离线可跑”。
- [x] 问题 18（`config_overload` 仍 ok）：正文改为“`config_overload.json` 仍自洽为 `ok`，越界或不自洽才红”。

## 正文与结构

- [x] wrapper `book/common/inference-deploy/wrapper-b.qmd`：YAML `crossref`、H1 `# 部署与推理优化`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、共享标记恰好一对且中间只空行、章末 `## 本章练习与验收 {.unnumbered}`
- [x] 生成章 `book/track-b/12-inference-optimization.qmd` 共享段取自 `body.qmd`，未手改共享段
- [x] 三概念簇沿用公共源（C-INF-1/2/3），wrapper 不另加；§1 不计簇，L3 不计簇
- [x] 正文不写内部案例编号、方向名、裸章号、手写图表号；基础册引用均带“基础册”前缀
- [x] 两层退出码口径在正文、README、RUNS 写清
- [x] 未改主 `book/_quarto.yml`、`book/track-b/_quarto-publish.yml`、`published.txt`、`contract.json`、其他章；公共 `body.qmd` 经第 1 轮审核要求更新，B12 与 C4 生成章共享段同步重生成（哈希一致）；`modules.json` 的 b 目标由调度方改为 `pending: false`

## 代码与文档

- [x] `code/shiguang/track-b/b12/`：`serving_review.py`、`practice.py`、`tests/test_b12.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`requirements.txt` 只锁 `pytest==9.0.3`、`ruff==0.14.0`；不引入第三方运行时依赖
- [x] 公共包只读复用：六阶段走 `common/inference-deploy/main.py`，回归门禁走 `common/evaluation/main.py gate`；不复制、不改写公共包

## 实跑与工程门（待调度方实跑）

- [ ] `python scripts/build_track_common.py --check` 0 diff（待调度方实跑；当前 B12、C4 共享段与 `body.qmd` 哈希一致）
- [ ] `python -m pytest -q`（待调度方实跑；预期 24 条，8 条 practice skip）
- [ ] `python -m ruff check .`（待调度方实跑）
- [ ] `python -m ruff format --check .`（待调度方实跑）
- [ ] `python -m compileall -q .`（待调度方实跑）
- [ ] 公共包六命令与 `b12` 默认/过载/门禁命令（待调度方实跑）
