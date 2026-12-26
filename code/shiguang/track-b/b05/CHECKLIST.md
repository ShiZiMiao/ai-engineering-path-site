# B5 自检清单

> 合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 初稿 2026-12-24 经调度方本机实跑（`pytest` 13 passed、5 skipped；`ruff`/`format`/`compileall` 通过，见 `RUNS.md`）；第 1–2 轮修改（`data.py`/`negatives.py`/`sequence_model.py`/`tests/test_b05.py`/正文/文档）后的复跑与 `quarto render` 待调度方实跑，未跑项标“未验证”。

## 正文与图片

- [x] 正文 `book/track-b/05-recommender-advanced.qmd` 已创建：YAML `crossref`、H1 `# 推荐模型进阶`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B5-1 行为序列与兴趣建模；C-B5-2 双塔向量召回与负样本采样；C-B5-3 多目标排序；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b5-1-sequence-attention-{light,dark}.svg`、`fig-b5-2-two-tower-negatives-{light,dark}.svg`；正文写 `assets/images/b05/...` 并成对引用；多目标结构用 Mermaid `{mermaid}` 放 §5；不加第 3 对、不做动画
- [x] §1 只写通用推荐工作日场景，不写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、不写行数/seed/读数
- [x] §2 DIEN 只讲结构与代价，明示最小演化实现为选做、不纳入验收；§5 L2 必做只做 DIN + 两个基线
- [x] §5 多目标按三目标：点击、转化（含延迟/缺失掩码）、停留时长；点击与时长用全样本，转化损失按掩码只对已到达标签计；融合分固定权重并标注“教学演示，非业务权重”
- [x] 负样本采样：随机负采样为全库均匀随机抽（非按热度），每个正样本抽满 2 条（抽到正商品重抽）；假负例清洗为对前几类负样本的过滤（非独立来源），`cleaned` 口径在正文写明；`neg` 的 `hot_item_share`（负样本集合）与 `tower` 的 `hot_share`（推荐 top-K 列表）区分写明；`popularity_downsample` 只降负样本热门占比、未做 logQ 校正，top-K `hot_share` 可能不降反升，正文与图已注明
- [x] 时间窗检查：`time_window_check` 支持 `split`，新增 `train_label_future_count`；`data.py` train 转化标签按 `TRAIN_CUTOFF` 截断、val 以观测终点为界
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集；不写“显然/易得/众所周知”
- [x] 不展开 B6 搜索/LTR、B7 广告与校准/竞价、B8 风控与 PSI、B9 A/B 与因果、B11–B14 部署/推理/监控/合规；仅一句“留后续章”或边界点名
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`，不手写图表号；正文相对项目根写 `assets/images/b05/...`
- [x] 正文不写内部案例编号、方向名、裸章号

## 代码与文档

- [x] `code/shiguang/track-b/b05/`：`data.py`（合成曝光/行为/多标签、`seed=5301`、泛化 ID、时间切分）、`negatives.py`（四类负样本来源与假负例清洗（前三类过滤后合并成 `cleaned`）、采样偏差诊断、时间窗检查）、`two_tower.py`（双塔用户塔/物品塔、精确 top-K、时间窗错配对照）、`sequence_model.py`（DIN + no_sequence + mean_pool）、`multitask.py`（共享底层三目标 + 单目标 CTR、转化掩码、固定权重融合分）、`metrics.py`（公共包只读别名加载 + 本地 LogLoss/Recall@K/热门占比/秩相关/top-K 重合）、`main.py`、`practice.py`（5 个 TODO）、`tests/`（主测试 + 5 条练习 skip）、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，带 `--extra-index-url https://download.pytorch.org/whl/cpu` 与 `torch==2.15.0+cpu`，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0` 与 b01–b04 一致；不改 b01/b03/b04 依赖与其他章
- [x] 公共指标只读复用沿用 b03/b04 的只读别名加载方式（`common_eval_metrics`）；公共包未提供的 LogLoss/Recall@K 等在本目录补充并在 README 注明；不改 `code/shiguang/common/evaluation/`
- [x] L1/L2 不引入 ANN 引擎/向量库、推荐训练框架、消息队列、数据库或 HTTP 服务；不调用真实 API/GPU/联网；无 Docker
- [x] L3 只放类别地图、官方入口与风险，标“未验证”，不写云厂商/平台产品结论
- [x] 合成数据与文档统一标“合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；不用已登记教学集 ID 前缀；不新增数据登记条目；不改 `docs/case-shiguang.md`
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`pipeline/`（`book/track-b/_quarto.yml` 仅本地预览加入本章；`GLOSSARY.md` 补 B5 术语与边界）
- [x] `data.py`/`negatives.py` 模块头、README、REPORT 三处均标“合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经”

## 本机实跑

### 初稿实跑（2026-12-24，调度方本机）

- [x] `python -m pytest -q`：13 passed、5 skipped
- [x] `ruff check .`、`ruff format --check .`、`compileall -q .`：通过（`format` 记录按本目录 10 个 `.py` 更正）
- [x] 仓库根 `preflight --volume 方向B --chapter 5`：初稿 8249 字

### 第 1–2 轮修改后（待调度方复跑勾选）

- [ ] `python main.py check` / `seq` / `neg` / `tower` / `multitask`（退出码 0）
- [ ] `python -m pytest -q`（预期主测试 16 passed、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/05-recommender-advanced.qmd`（正文目标 8,000、上限 8,300）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检；确认 `@fig-b5-1`/`@fig-b5-2`/`@fig-b5-3` 与 `@tbl-b5-1`–`@tbl-b5-4` 正常解析
- [ ] 复跑后回填 `RUNS.md` 与 `REPORT.md` 读数
- [ ] CI（`track-b.yml` 的 b05 安装与测试步骤）留到上线/起草阶段补，未接线前标“未验证”
