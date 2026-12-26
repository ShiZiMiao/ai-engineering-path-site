# B7 自检清单

> 合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 本轮起草与第 1 轮修改环境未执行 `python`/`pytest`/`ruff`/`quarto render`（Bash 被沙箱拦截）；所有实跑项标“待调度方实跑”，由调度方或主编按 README 复跑并回填。

## 正文与图片

- [x] 正文 `book/track-b/07-advertising-algorithm.qmd` 已创建：YAML `crossref`、H1 `# 广告算法`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§7、§8 L3 地图、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B7-1 pCTR/pCVR 预估与概率校准；C-B7-2 eCPM 与竞价机制；C-B7-3 预算控制与流量分配；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b7-1-ad-auction-pipeline-{light,dark}.svg`、`fig-b7-2-budget-pacing-{light,dark}.svg`；正文写 `assets/images/b07/...` 并成对引用；预算 pacing 反馈环用 Mermaid `{mermaid}` 放 §5；不加第 3 对、不做动画
- [x] §1 只写通用广告算法工作日场景（沿用拾光集市既有设定，出价/预算/日志明确为教学假设与合成夹具），不写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、不写行数/seed/读数
- [x] 内容边界按定稿 §3.4 第 7 条：CTR/CVR、pCTR/pCVR、eCPM、竞价机制、预算控制与流量分配；概率校准（校准曲线、Platt/Isotonic、业务阈值）
- [x] 只回链不重推：可靠性图与 Brier 回链基础册第 29 章 L3、ECE 回链《评测体系》“指标落地：阈值、置信区间与成本”（基础册第 29 章未讲 ECE）、第 30 章 LR、B3 的 CTR 模型与特征交叉、B4 的特征口径与延迟标签、B5 的多目标与负样本、B6 的点击日志与位置偏差
- [x] 下一章统一写《风控与异常检测》；不写 CV/NLP；不改章节数量与顺序
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集；不写“显然/易得/众所周知”
- [x] 不展开 B8 风控与 PSI、B9 A/B 与因果、B10 业务指标、B11–B14 部署/推理/监控/合规；仅一句“留后续章”或边界点名
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`，不手写图表号；正文相对项目根写 `assets/images/b07/...`
- [x] 正文不写内部案例编号、方向名、裸章号
- [x] 第 1 轮修改：§3 校准示例改为同一单调映射下成立的例子（A/B 不同出价、高分段压缩更多），并写清 Platt 严格单调 AUC 不变、Isotonic 合并同值 AUC 可能变化；§3 补 logit/sigmoid/仿射/PAVA 定义与业务阈值退化说明；§4 GSP 单槽等价第二价格、策略性出价限定多槽/预算/规则；§5 补 HHI 与 Top1/Top3 定义、图 2 说明限定为概念示意；§6 补低概率分箱空箱与 AUC 接近 0.5 的预期说明；练习 4–6 与自检对齐实际 CLI 输出

## 代码与文档

- [x] `code/shiguang/track-b/b07/`：`data.py`（合成广告夹具与竞价请求流、`seed=7101`/`7111`、泛化 ID `ADV/AD/AUID/ARQ/EXP`、三段切分）、`pctr.py`（最小 pCTR/pCVR 分桶平滑）、`calibrate.py`（校准分箱、Platt、Isotonic、业务阈值）、`auction.py`（eCPM、GFP/GSP、保留价）、`budget.py`（四种预算策略）、`metrics.py`（公共包只读别名加载 + 本地补充）、`main.py`、`practice.py`（5 个 TODO）、`tests/`（主测试 + 5 条练习 skip）、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0` 与 b01/b03–b06 一致；不引入 PyTorch、广告平台 SDK、DSP/SSP/ADX 或外部服务；不改其他章依赖
- [x] 公共指标只读复用沿用 b03–b06 的只读别名加载方式（`common_eval_metrics`）；不重写分类指标公式；不改 `code/shiguang/common/evaluation/`
- [x] 特征只用曝光前特征（广告 ID、类目匹配），点击/转化标签不进特征；校准器只在 calib 段拟合，test 段只评估一次，阈值只在 calib 段选
- [x] 合成夹具与文档统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；ID 前缀口径为“开头连续字母 token”（`ADV`/`AD`/`AUID`/`ARQ`/`EXP`），`tests/test_b07.py` 的 `REGISTERED_TOKENS` 覆盖 `IM/U/SM/FAM/EV/PR/IP/MD/MQ/ME` 等已登记 token 并逐 token 断言不重叠；不新增数据登记条目；不改 `docs/case-shiguang.md`
- [x] 第 1 轮修复 `calibrate.fit_isotonic`：先按唯一分数聚合 `(sum_label, count)` 再做 PAVA，重复分数取加权均值；新增 `test_isotonic_duplicate_scores_weighted_mean` 与 `test_isotonic_fixture_duplicates_end_to_end`；`test_calibrators_reduce_ece_on_test` 只断言 Platt AUC 不变，并注明 Isotonic 合并同值 AUC 可能变化
- [x] 第 1 轮扩展 `main.py auction`：新增 `sample_rounds`（首个请求 raw/platt × gfp/gsp 候选级明细）与 `--rounds-out` 逐轮赢家/扣费（期望值）输出；README、正文 §4/§6 与练习 5 同步
- [x] 第 1 轮同步 `data.py` ID 前缀改动到 `main.py`（`EXP`）、`tests/test_b07.py`、`README.md`、`REPORT.md`、正文 §6
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`pipeline/`；`book/track-b/_quarto.yml` 仅本地预览加入本章；`GLOSSARY.md` 补 B7 术语与边界
- [x] `data.py` 模块头、README、REPORT 三处均标“合成夹具，不是数据集；不用于业务读数、不进入案例圣经”

## 本轮修改记录（第 1 轮）

- 修正：Isotonic 重复分数等价取第一块（P0）；校准构造示例与单调校准性质矛盾（P0）；ECE 来源拆分（P1）；GSP 激励表述（P1）；HHI/Top1/Top3 定义（P1）；auction 逐轮记录与练习 5 对齐（P1）；ID 前缀改为 `EXP`/`AUID` 并扩展 token 测试（P1）；校准/阈值/分箱/AUC 预期与图 2 示意说明（试读 9–15）。
- 未处理：发布配置/索引/CI 接线按任务书留待发布阶段（README §5、RUNS、review-record 已写明）。

## 本轮修改记录（第 2 轮）

- 修正：无赢家返回补齐键与 `_round_records` 防御（P0）；高保留价 + `--rounds-out` 测试；正文 §5 读数指引改为以本机运行为准（P1）；§4 弱占优白话与表格/参考思路同步（P2）；§6 预抽样/配对对照解释、类目与前缀表述、§2 转化定义（P2）；README §5 去掉轮次/调度方/CI/发布接线（P2）。
- 未处理：发布配置/索引/CI 接线按任务书留待发布阶段（README §5、RUNS、review-record 已写明）。

## 本轮修改记录（第 3 轮）

- 修正：`tests/test_b07.py` 高保留价 CLI 测试的 `--reserve` 由 100 提到 1000（夹具最高候选 eCPM 约 117，100 时仍有请求有赢家），同步 `RUNS.md`、`CHECKLIST.md`、`review-record.md` 中的命令；断言保持“所有记录无赢家 + payment 为 0 + raw/gsp served == 0”。
- 未处理：发布配置/索引/CI 接线按任务书留待发布阶段（README §5、RUNS、review-record 已写明）。

## 本机实跑（待调度方实跑）

- [ ] `python main.py check`（待调度方实跑）
- [ ] `python main.py pctr` / `calibrate` / `auction` / `budget`（待调度方实跑）
- [ ] `python main.py auction --rounds-out out/auction_rounds.json` 与 `python main.py auction --reserve 1000 --rounds-out out/r.json`（待调度方实跑）
- [ ] `python -m pytest -q`（待调度方实跑；预期主测试通过、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`（待调度方实跑）
- [ ] `scripts/count_cjk.py book/track-b/07-advertising-algorithm.qmd`（待调度方实跑；第 1 轮粗算全文 9,099、章首 773、代码块 28、正文约 8,298）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检（待调度方实跑）
- [ ] CI（`track-b.yml` 是否加 b07 行）、发布配置（`_quarto-publish.yml` 是否加 b07）与索引（`index.qmd` 是否加 b07）实跑验证，未实跑前标“未验证”；当前发布配置/索引/CI 仍止于 B6，发布前必补
