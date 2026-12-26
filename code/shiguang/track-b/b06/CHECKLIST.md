# B6 自检清单

> 合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 当前代码（第 2 轮修改后）经调度方实测：`main.py check` 通过、`pytest` 16 passed / 5 skipped、`ruff`/`format`/`compileall` 通过，`ltr` 读数 BM25=0.9971 / Pointwise=0.0504 / Pairwise=0.0651 / Listwise=0.0834 / LambdaMART=0.1580（见 `RUNS.md`）；第 3 轮修改后的复跑与 `quarto render` 待调度方实跑，未跑项标“未验证”。

## 正文与图片

- [x] 正文 `book/track-b/06-search-algorithm.qmd` 已创建：YAML `crossref`、H1 `# 搜索算法`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§6、§7 L3 地图、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B6-1 查询理解；C-B6-2 倒排索引与 BM25；C-B6-3 Learning to Rank 与 LambdaMART；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b6-1-search-pipeline-{light,dark}.svg`、`fig-b6-2-ltr-click-log-{light,dark}.svg`；正文写 `assets/images/b06/...` 并成对引用；LambdaMART 迭代流程用 Mermaid `{mermaid}` 放 §4；不加第 3 对、不做动画
- [x] §1 只写通用搜索工作日场景（沿用拾光集市既有设定），不写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、不写行数/seed/读数
- [x] 内容边界按定稿 §3.4 第 6 条：倒排索引、BM25、Learning to Rank（Pointwise/Pairwise/Listwise）、LambdaMART 进主线与验收；向量召回/RRF/两阶段重排只回链基础册第 54 章；训练-服务一致（回链《特征平台与实时特征》）、冷启动（回链推荐章节）、通用评测（回链基础册第 29 章）只作接口点名、不进验收
- [x] 查询理解五类中，归一化/切词/纠错/同义词扩展由规则版实现，意图识别与改写只在正文点名、不进代码与验收（正文 §2、章首 L2 说明、§5 模块说明一致）
- [x] 下一章统一写《广告算法》；不出现 CV/NLP；不改章节数量与顺序
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集；不写“显然/易得/众所周知”
- [x] 不展开 B7 广告与校准/竞价、B8 风控与 PSI、B9 A/B 与因果、B11–B14 部署/推理/监控/合规；仅一句“留后续章”或边界点名
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`，不手写图表号；正文相对项目根写 `assets/images/b06/...`
- [x] 正文不写内部案例编号、方向名、裸章号

## 代码与文档

- [x] `code/shiguang/track-b/b06/`：`data.py`（合成查询-文档-点击夹具、`seed=6101`、泛化 ID、查询划分）、`query.py`（规则版查询理解）、`inverted_index.py`（倒排索引）、`bm25.py`（BM25 打分/召回）、`ltr.py`（特征/点击标签/Pointwise/Pairwise/Listwise/LambdaMART）、`metrics.py`（公共包只读别名加载 + 薄封装）、`main.py`、`practice.py`（5 个 TODO）、`tests/`（主测试 + 5 条练习 skip）、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0` 与 b01/b03–b05 一致；不引入 PyTorch、ANN/向量库或外部服务；不改其他章依赖
- [x] 公共指标只读复用沿用 b03–b05 的只读别名加载方式（`common_eval_metrics`）；不重写 NDCG/MRR 公式；不改 `code/shiguang/common/evaluation/`
- [x] 相关性标签只用于评估、不进入特征与训练标签；合成曝光/点击生成时不读取相关性标签，但点击与相关性口径不同、仍可能相关（测试 `test_click_log_generation_does_not_read_relevance` 覆盖）；训练标签只取 `clicked`、未做位置去偏；训练/评估查询 `query_id` 不交但同主题同分布，正文/README/REPORT 已写明不能当泛化结论
- [x] 第 3 轮：补齐选做 3（practice TODO 自选/不计入 L3 验收）与选做 4（L3 地图），恢复挑战 2–3；§练习开头“见选做 3”与 README 5 个 TODO 函数名/测试对应表；L3 验收引用与正文练习编号一致；正文/图/README/REPORT 把“独立于相关性标签”改为“生成时不读取标签但口径不同、仍可能相关”；RUNS/REPORT/README/CHECKLIST/review-record 回填当前代码实测读数（BM25 0.9971、Pointwise 0.0504、Pairwise 0.0651、Listwise 0.0834、LambdaMART 0.1580，rank 0.9983→0.9971）；CI/发布配置/索引补 b06
- [x] NDCG 增益口径写明：公共包分级用 `2^rel - 1`，第 54 章二值用 `rel_i/log2(i+1)`，两套不可混用（正文 §4、README、REPORT）
- [x] `practice.py` TODO 3 的 IDF 公式与 `bm25.py`/REPORT 一致；`tests/test_practice.py` 的 `test_bm25_idf` 断言改为 `log(22)`；`tests/test_b06.py` 的 `test_bm25_idf_formula` 只验证 BM25 公式一致性（不与 practice TODO 混淆）
- [x] 第 2 轮：SVG 文案改“回链《特征平台与实时特征》”“query_id 不交；同主题/近重复”“口径：回链基础册第 54 章与《评测体系》”；正文 MRR 限定第 2–3 名无其他相关结果、`@fig-b6-2` 先于 `@fig-b6-3`、Mermaid 补 `fig-alt`、只读路径与 L1 验收口径、`postings` 用文档下标、`data.py` 去掉跨主题相关配件、`ltr.py` 特征统一扩展后 token、`check` 增前后位 `examined` 比例校验、参考思路“基础册第 54 章”、LTR 低于 BM25 的解释进入 §4/§5/必做 5 与 README/REPORT
- [x] 合成夹具与文档统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；不用已登记教学集 ID 前缀；不新增数据登记条目；不改 `docs/case-shiguang.md`
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`pipeline/`（`book/track-b/_quarto.yml` 仅本地预览加入本章；`GLOSSARY.md` 补 B6 术语与边界）
- [x] `data.py` 模块头、README、REPORT 三处均标“合成夹具，不是数据集；不用于业务读数、不进入案例圣经”

## 本机实跑

### 当前代码（第 2 轮修改后，调度方实测，seed=6101，K=10）

- [x] `python main.py check`：通过（退出码 0、`status="pass"`）
- [x] `python main.py rank`：查询理解前后 NDCG@10 0.9983→0.9971
- [x] `python main.py ltr`：BM25=0.9971、Pointwise=0.0504、Pairwise=0.0651、Listwise=0.0834、LambdaMART=0.1580（点击正样本少，LTR 低于 BM25 属预期）
- [x] `python -m pytest -q`：16 passed、5 skipped（练习 TODO）
- [x] `ruff check .`、`ruff format --check .`、`compileall -q .`：通过

### 第 3 轮修改后（待调度方复跑）

- [ ] `python main.py check` / `understanding` / `index` / `rank` / `ltr`（退出码 0）
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/06-search-algorithm.qmd`（正文目标 8,000、上限 8,300）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检；确认 `@fig-b6-1`/`@fig-b6-2`/`@fig-b6-3` 与 `@tbl-b6-1`–`@tbl-b6-4` 正常解析
- [ ] CI（`track-b.yml` 已加 b06 行）、发布配置（`_quarto-publish.yml` 已加 b06）与索引（`index.qmd` 已加 b06）实跑验证，未实跑前标“未验证”
