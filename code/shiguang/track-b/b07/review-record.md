# B7 review record

> 状态：可预览（第 3 轮修改完成，待主编复审）；本机未实跑（当前环境未获授权执行命令），工程门待调度方实跑，实跑项见 `RUNS.md`。

- 日期：2026-12-24
- 范围：`book/track-b/07-advertising-algorithm.qmd`；`book/track-b/assets/images/b07/fig-b7-1-ad-auction-pipeline-{light,dark}.svg`、`fig-b7-2-budget-pacing-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b07/`（`data.py`、`pctr.py`、`calibrate.py`、`auction.py`、`budget.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B7 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`，与 b01/b03–b06 对齐）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only；无 GPU、无 API key、无 Docker；不引入 PyTorch、广告平台 SDK、DSP/SSP/ADX、消息队列、数据库或外部服务
- 数据边界：`data.py` 运行时生成合成广告夹具与竞价请求流，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 7 章 B7《广告算法》的最小可运行教学章：广告链路与 pCTR/pCVR 预估、概率校准（校准曲线、Platt/Isotonic、业务阈值）、eCPM 与竞价机制（GFP/GSP/VCG/保留价）、预算控制与流量分配，以及合成夹具上的对照、构造示例评估与测试。

## 改动摘要

- 新增 B7 正文：H1 `# 广告算法`、轻量章首与折叠读法、§1 真实一天、§2–§7 覆盖广告链路与 pCTR/pCVR、概率校准、eCPM 与竞价机制、预算控制与流量分配、最小合成对照、排查、L3 地图；章末练习/验收/自检/用时/下一章问题；
- 新增 2 对深浅 SVG：`fig-b7-1-ad-auction-pipeline`、`fig-b7-2-budget-pacing`；预算 pacing 反馈环用 Mermaid 放 §5；
- 新增 `b07` 代码：合成广告夹具与竞价请求流、最小 pCTR/pCVR 分桶平滑基线、校准分箱/Platt/Isotonic/业务阈值、eCPM 与 GFP/GSP/保留价拍卖、四种预算策略对照、公共指标只读别名加载与本地补充、CLI、练习 TODO、测试与文档；
- 公共指标沿用 b03–b06 的只读别名加载（`common_eval_metrics`）复用 `roc_auc_score`/`classification_metrics`；不改 `code/shiguang/common/evaluation/`。

## 第 1 轮修改（主编审核 + 读者试读）

- Isotonic 重复分数修复：`fit_isotonic` 先按唯一分数聚合 `(sum_label, count)` 再做 PAVA，`transform` 在唯一上界上查表；新增重复分数单测 `[0,1]/[0.5,0.5]` 与夹具端到端测试；`test_calibrators_reduce_ece_on_test` 只断言 Platt AUC 不变，并注明 Isotonic 合并同值 AUC 可能变化。
- 校准构造示例改为同一单调映射下成立的例子（A/B 不同出价、高分段压缩更多），并写清“统一比例缩放不改排序”、Platt 严格单调 AUC 不变、Isotonic 并列 AUC 可能变、不同校准误差需分群校准或重训。
- ECE 来源拆分为“可靠性图/Brier 回链基础册第 29 章 L3；ECE 回链《评测体系》”，正文、README、calibrate.py、metrics.py、REPORT 同步。
- GSP 激励表述改为“单槽简化下等价第二价格、真实出价弱占优；多槽/预算/规则下仍有策略性出价”，表格同步；补“社会福利”一句解释。
- HHI 给英文全称与一句话定义，Top1/Top3 份额解释；同步 budget.py、metrics.py、README。
- `auction` 新增 `sample_rounds`（首个请求 raw/platt × gfp/gsp 候选级明细）与 `--rounds-out` 逐轮赢家/扣费（期望值）输出，标注 `revenue_note`；正文 §4/§6 与练习 5、README 同步。
- ID 前缀改为 `EXP…`/`AUID…`，前缀口径写明为“开头连续字母 token”；`tests/test_b07.py` 改用 REGISTERED_TOKENS 集合（含 `IM/U/SM/FAM/EV/PR/IP/MD/MQ/ME` 等）逐 token 断言不重叠；同步 data.py、main.py、README、REPORT、正文 §6。
- 试读 9–15：§3/自检/README 的“单调校准不改变排序”限定为 Platt 严格单调；业务阈值 1:3 的盈亏平衡概率 0.25 与全不展示说明；logit/sigmoid/仿射/PAVA 定义；pCVR 只在点击样本上以 converted 为标签拟合；图 2 说明限定为概念示意并注明本夹具读数以复跑为准；低概率分箱空箱与 AUC 接近 0.5 的预期说明；`pacing` 进度按请求数比例的简化说明。
- 未处理：`book/track-b/_quarto-publish.yml`、`book/track-b/index.qmd`、`.github/workflows/track-b.yml` 的 B7 接线按任务书本轮不发布留待发布阶段，README §5、RUNS、CHECKLIST 已写明发布前必补。

## 第 2 轮修改（主编审核 + 读者试读）

- 无赢家返回补齐键：`auction.run_auction` 在无候选达到保留价时返回与正常结果一致的键（`winner_bid`/`winner_adv_id`/`winner_billing`/`winner_ecpm`/`runner_up`/`runner_up_ecpm`/`payment_per_event` 等，数值 0.0 或 None）；`main.py` `_round_records` 用 `.get("payment_per_event", 0.0)` 防御；新增 `test_auction_cli_high_reserve_with_rounds_out`（第 3 轮把保留价提到 `--reserve 1000`，见下）并在 `test_auction_reserve_price_blocks_low_ecpm` 断言无赢家键齐全。
- 正文 §5 `budget` 读数指引改为“以自己运行 `python main.py budget` 的实际输出为准（`RUNS.md` 尚未实跑）”，不再指向 README §4 中不存在的读数。
- 正文补“弱占优策略”白话解释（如实报出估值不会比故意报高或报低更差），表格与参考思路同步。
- 正文 §6 解释“预抽样/配对对照”：每个候选点击/转化结果在请求生成时预先抽好，同一请求流下换策略只换谁曝光与计费。
- 正文 §6 删除编辑向的“前缀字母 token/已登记教学集/4 个教学类目非平台品类”，只留泛化顺序编号示例与“4 个类目（电子/家居/运动/图书）”；前缀口径说明保留在 README/REPORT。
- 正文 §2 补“转化”定义（点击后完成下单/注册等目标行为；本夹具用 `converted` 表示观察窗内是否发生）。
- 读者版 README §5 删除轮次、调度方、CI、发布接线表述，只留“本机尚未复跑，读数以实际运行为准”；发布/CI/调度状态保留在本 review-record 与 RUNS 中。
- 未处理：发布配置/索引/CI 接线仍按任务书留待发布阶段（`book/track-b/_quarto-publish.yml`、`index.qmd`、`.github/workflows/track-b.yml` 仍止于 B6，发布前必补）。

## 第 3 轮修改（读者试读）

- `tests/test_b07.py` `test_auction_cli_high_reserve_with_rounds_out`：`--reserve` 由 `100` 提到 `1000`（夹具最高候选 eCPM 约 117；`--reserve 100` 时 raw/platt 的 GSP 仍有请求有赢家，原断言 `winner is None` 与 `served == 0` 会失败）；断言保持为所有逐轮记录无赢家、`payment_per_event`/`payment_per_exposure` 为 0、`batch.raw.gsp.served == 0`，无需放宽。
- 同步命令文本：`RUNS.md`（待复跑表与第 2 轮待验证项）、`CHECKLIST.md`（本机实跑清单）、`review-record.md`（未验证清单）中的 `--reserve 100` 改为 `--reserve 1000`。
- 未处理：发布配置/索引/CI 接线仍按任务书留待发布阶段（`book/track-b/_quarto-publish.yml`、`index.qmd`、`.github/workflows/track-b.yml` 仍止于 B6，发布前必补）。

## 已验证 / 未验证

已验证：

- 静态检查：正文结构、图表引用与图片路径符合 track-b 体例；无裸方向名/章号、内部案例编号、禁用术语；`b07` 文件结构、依赖清单与 b01–b06 口径一致。
- 第 1 轮静态复核：`calibrate.py` 重复分数聚合逻辑、`data.py` 前缀改名、`main.py` `sample_rounds`/`--rounds-out` 与测试断言已通读；未执行任何命令。
- 第 2 轮静态复核：`auction.py` 无赢家返回键、`main.py` `_round_records`、`tests/test_b07.py` 新增高保留价 CLI 测试已通读；正文 §2/§4/§5/§6 与表格/参考思路改动已核对；未执行任何命令。
- 第 3 轮静态复核：`tests/test_b07.py` 高保留价 CLI 测试改为 `--reserve 1000` 且断言未放宽；`RUNS.md`/`CHECKLIST.md`/`review-record.md` 命令文本已同步；未执行任何命令。

未验证（待调度方实跑）：

- `python main.py check / pctr / calibrate / auction / budget`、`python main.py auction --rounds-out out/auction_rounds.json` 与 `python main.py auction --reserve 1000 --rounds-out out/r.json`
- `python -m pytest -q`（含第 3 轮调整后的 `test_auction_cli_high_reserve_with_rounds_out`）、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- `scripts/count_cjk.py book/track-b/07-advertising-algorithm.qmd` 精确字数（第 1 轮粗算全文 9,099、章首 773、代码块 28、正文约 8,298）
- `quarto render book/track-b` 与浏览器深浅图/Mermaid 目检
- macOS/Linux 与远端 CI（`track-b.yml` 尚未加 b07 行、`_quarto-publish.yml` 与 `index.qmd` 尚未加 b07，发布前必补）
- 上述均已在 `RUNS.md`/`CHECKLIST.md` 标“待调度方实跑”。

## 残余风险

- pCTR/pCVR 为分桶平滑教学最小实现，校准为 Newton 迭代 + PAVA 最小实现，竞价与预算模拟为单请求逐条模拟，均不代表生产系统效果与性能；
- 合成夹具是小规模模板数据，读数只作本机演示，不构成广告效果、平台收入或业务结论；
- 校准与竞价的关键假设（业务阈值代价 1.0/3.0、GSP 最小加价 0.01、pacing 增益 0.8）是教学参数，不是平台规则；
- 业务阈值在 1:3 代价与低点击率夹具下预期落在 1.0（全不展示），已在正文/README 说明；
- 预算对照读数与结构示意可能方向不一致，正文/README 已不把示意当读数，以实际输出为准；
- 发布配置/索引/CI 尚未接入 B7，发布前必须补齐。
