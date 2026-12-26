# Review Record：第 18 章向量检索与 Rerank

## 意图

按已确认任务书写出第 18 章正文、代码、图表与工程材料；不写 RAG 闭环，不改其他章；所有新读数如实标注。

## 改动

- 新增 `book/foundation-lower/18-vector-retrieval-rerank.qmd`。
- 新增 `code/shiguang/foundation/ch54/`：`data.py`、`embed.py`、`ann.py`、`bm25.py`、`hybrid.py`、`rerank.py`、`metrics.py`、`main.py`、配置、测试、数据卡、README、RUNS、CHECKLIST。
- 新增 `book/assets/images/chl18/` 三组 light/dark SVG。
- `book/_quarto.yml` 加入本章。

## 我跑了什么

- 工程门（`ruff check`/`ruff format --check`/`compileall`/`pytest`/`quarto`/CI）由调度方实跑；本会话未执行，不写“已通过”。
- 已用文件读取核对：第 17 章 `data/listings.csv` 为 401 行含表头；`results/model.pt` 约 107 KB；第 17 章 `results/eval.json` 为 R@1 0.2250、R@5 0.6625、MRR 0.3921。
- 已生成 `results/*.csv`；表 18.2/18.4/18.5、消融与权重已按 2026-12-15 本机实跑（统一 BM25）回填。

## 我查了什么

- 案例圣经 §6.21 的 400/100/60-20-20、79 候选池、64 维句向量；本章 399 候选池与 50k×128/64 簇的区分。
- 任务书八条裁决：50k、RAG 边界、只读复用、成对特征重排器、FAISS/pgvector 点名、nDCG L2、无动画、7 节/8,000。
- 代码静态检查：导入、路径、CSV 字段、特征不含标签；本轮已修 `build_pairs` 只用 train 族造负例、nDCG 多相关累加、`candidate_pool=399`；运行时与工程门待调度方实跑。

## 发现

- 本轮已修：重排训练负例只从 train 族抽、训练 BM25 只用 train 语料；nDCG 改为累加全部相关项；`candidate_pool` 改为 399；§3 明确为工具层地图；ANN 练习改为查询集扫参；HNSW/PQ 深入处改为方向 B 第 5 章；§6.22 已写入案例圣经；`requirements.txt` 锁定 numpy；`torch.load` 改用 `weights_only=True`。
- 第 17 章 `eval` 缺 `results/model.pt` 时直接 `FileNotFoundError`；本章 `prepare` 已改为 `Path.exists()` + 非零退出 + 命令提示。
- 第 17 章 `CHECKLIST.md` 提到的 `chl17.yml` 曾缺失；本章 `.github/workflows/chl18.yml` 已创建，CI 由调度方实跑确认，不能只在清单里写。
- 表 18.2/18.4/18.5、消融与权重已回填真实读数；工程门仍待调度方实跑。

## 结论

- 正文结构、概念预算、边界与图表符合任务书；代码与测试待调度方实跑。
- 当前状态：**评审通过；可预览/待发布**。G2（运行）与 G6（CI）待调度方实跑；G3 读数已回填，论文链接待核对；G1 的 §6.22 已写入。
- 不签“已完成”；不以未跑冒充通过。

## 残余风险

- NumPy/BLAS/CPU 差异会让 ANN 延迟与重合率读数波动；正文只作本机读数。
- 成对特征重排器在 80 条 test 上可能没有稳定增益；若复跑不利，按实写，不调 test。
- 混合检索可能不优于 BM25；正文已写“不预设混合更好”，复跑后保持。
- 向量库产品/论文链接未逐条在线核对；交付前按 G3 核对标题/作者/年份/链接。
