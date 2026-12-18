# AI 工程之路：从零到上岗

这是《AI 工程之路：从零到上岗》的在线阅读站点。

一本写给编程零基础读者的中文 AI 工程教材。

## 这本书讲什么

从“AI 到底能做什么”开始，先建立技术、岗位和学习路径的地图，再逐步进入代码和项目。全书 63 章，分七部和方向 A（AI 应用开发）、B（AI 算法）、C（大模型算法）。

## 现在能读什么

- 第 1 章：欢迎来到 AI 工程
- 第 2 章：命令行与文件（Windows 优先）
- 第 3 章：Python 语法核心
- 第 4 章：数据结构与字符串
- 第 5 章：文件、异常与模块
- 第 6 章：Python 调试（含 assert/pytest 入门）
- 第 7 章：类与对象（核心）
- 第 8 章：算法基础
- 第 9 章：数据结构进阶
- 第 10 章：Git 与版本控制
- 第 11 章：Linux 基础
- 第 12 章：Linux 进阶与远程开发
- 第 13 章：企业级工程规范
- 第 14 章：用 AI 结对编程
- 第 15 章：审 AI 写的代码：从 diff 到上线
- 第 16 章：生成器、装饰器与上下文管理器
- 第 17 章：并发与异步
- 第 18 章：类型系统进阶与重构
- 第 19 章：NumPy
- 第 20 章：Pandas
- 第 21 章：SQL 与数据库
- 第 22 章：可视化与 EDA
- 第 23 章：线性代数直觉
- 第 24 章：概率统计直觉
- 第 25 章：统计推断与实验基础
- 第 26 章：导数与梯度下降
- 第 27 章：机器学习是什么
- 第 28 章：特征工程与数据质量
- 第 29 章：模型评估
- 第 30 章：线性回归与逻辑回归
- 第 31 章：树模型
- 第 32 章：无监督学习
- 第 33 章：AI 伦理、隐私与安全基础
- 第 34 章：P1 立项：定价与风险
- 第 35 章：P1 实现：特征、模型与实验
- 第 36 章：P1 交付与复盘
- 附录：就业竞争力地图

### 第 37–63 章（深度学习与大模型）

第四至第七部，共 27 章：

- 第 37 章：从感知机到神经网络
- 第 38 章：PyTorch 入门
- 第 39 章：GPU 与显存基础（选读）
- 第 40 章：训练调试
- 第 41 章：正则化、优化器与泛化
- 第 42 章：CNN 与视觉任务
- 第 43 章：序列模型与 NLP 核心任务
- 第 44 章：Attention 与 Transformer
- 第 45 章：Tokenizer、Embedding 与 HuggingFace
- 第 46 章：预训练与 Scaling Law
- 第 47 章：P2 小 GPT
- 第 48 章：SFT 与 PEFT
- 第 49 章：强化学习与对齐
- 第 50 章：评测大模型
- 第 51 章：推理与本地模型部署
- 第 52 章：推理模型与测试时计算
- 第 53 章：嵌入与对比学习
- 第 54 章：向量检索与 Rerank
- 第 55 章：多模态
- 第 56 章：P3 图片理解
- 第 57 章：扩散模型直觉
- 第 58 章：复盘：评测、成本与数据质量
- 第 59 章：HTTP、API 与 JSON
- 第 60 章：提示与消息：从一次问答到多轮对话
- 第 61 章：Streamlit：网页聊天应用
- 第 62 章：流式输出、错误处理与工程打磨
- 第 63 章：就业方向地图与选册

其余章节还在写作和审阅，定稿后会陆续上线。

## 适合谁

- 编程零基础，本科及以上（含在读）
- 有高中数学基础
- 想先弄清 AI 能做什么、不能做什么，再决定方向

第 1–36 章用普通笔记本就能读完，不需要独立显卡或付费 AI 服务。

## 怎么读

从第 1 章开始。第 2 章讲命令行、路径、运行脚本和 venv，第 3 章讲变量、条件、循环和函数，做出第一个折扣计算器；每章开头有“本章怎么读”，标明必读/选读、前置章节和大概用时，读不懂可以回到上一章。

## 示例代码

代码按章节放在站点 `code/shiguang/` 下（第 37–63 章在 `code/shiguang-lower/`），路径与正文一致，可直接访问或下载。例如第 1 章：

`code/shiguang/ch01/hello.py`

第 2 章：

`code/shiguang/ch02/check_env.py`

第 3 章：

`code/shiguang/ch03/discount.py`

第 4 章：

`code/shiguang/ch04/products.py`

第 5 章：

`code/shiguang/ch05/main.py`
`code/shiguang/ch05/parsing.py`
`code/shiguang/ch05/storage.py`

第 6 章：

`code/shiguang/ch06/main.py`
`code/shiguang/ch06/parsing.py`
`code/shiguang/ch06/repro.py`
`code/shiguang/ch06/repro_price.py`
`code/shiguang/ch06/storage.py`
`code/shiguang/ch06/test_parsing.py`

第 7 章：

`code/shiguang/ch07/cleaner.py`
`code/shiguang/ch07/main.py`
`code/shiguang/ch07/parsing.py`
`code/shiguang/ch07/repro.py`
`code/shiguang/ch07/repro_price.py`
`code/shiguang/ch07/storage.py`
`code/shiguang/ch07/test_parsing.py`

第 8 章：

`code/shiguang/ch08/algorithms.py`
`code/shiguang/ch08/benchmark.py`
`code/shiguang/ch08/data.py`
`code/shiguang/ch08/main.py`
`code/shiguang/ch08/test_algorithms.py`

第 9 章：

`code/shiguang/ch09/data.py`
`code/shiguang/ch09/main.py`
`code/shiguang/ch09/structures.py`
`code/shiguang/ch09/test_structures.py`

第 10 章：

`code/shiguang/ch10/main.py`
`code/shiguang/ch10/report.py`
`code/shiguang/ch10/test_report.py`

第 11 章：

`code/shiguang/ch11/hello_linux.py`
`code/shiguang/ch11/mem_demo.py`
`code/shiguang/ch11/slow_task.py`
`code/shiguang/ch11/thread_demo.py`

第 13 章：

`code/shiguang/ch13/logging_setup.py`
`code/shiguang/ch13/main.py`
`code/shiguang/ch13/models.py`
`code/shiguang/ch13/report.py`
`code/shiguang/ch13/settings.py`

第 14 章：

`code/shiguang/ch14/logging_setup.py`
`code/shiguang/ch14/main.py`
`code/shiguang/ch14/models.py`
`code/shiguang/ch14/report.py`
`code/shiguang/ch14/settings.py`

第 15 章：

`code/shiguang/ch15/export.py`
`code/shiguang/ch15/logging_setup.py`
`code/shiguang/ch15/main.py`
`code/shiguang/ch15/models.py`
`code/shiguang/ch15/report.py`
`code/shiguang/ch15/settings.py`

第 16 章：

`code/shiguang/ch16/bench_stream.py`
`code/shiguang/ch16/export.py`
`code/shiguang/ch16/logging_setup.py`
`code/shiguang/ch16/main.py`
`code/shiguang/ch16/models.py`
`code/shiguang/ch16/patterns.py`
`code/shiguang/ch16/report.py`
`code/shiguang/ch16/settings.py`

第 17 章：

`code/shiguang/ch17/async_patterns.py`
`code/shiguang/ch17/cpu_task.py`
`code/shiguang/ch17/fetch.py`
`code/shiguang/ch17/main.py`
`code/shiguang/ch17/runners.py`
`code/shiguang/ch17/settings.py`
`code/shiguang/ch17/thread_safety.py`

第 18 章：

`code/shiguang/ch18/iterutils.py`
`code/shiguang/ch18/legacy_report.py`
`code/shiguang/ch18/main.py`
`code/shiguang/ch18/models.py`
`code/shiguang/ch18/practice.py`
`code/shiguang/ch18/report.py`
`code/shiguang/ch18/sources.py`

第 19 章：

`code/shiguang/ch19/arrays.py`
`code/shiguang/ch19/baseline.py`
`code/shiguang/ch19/broadcast.py`
`code/shiguang/ch19/data.py`
`code/shiguang/ch19/image_ops.py`
`code/shiguang/ch19/main.py`
`code/shiguang/ch19/make_image.py`
`code/shiguang/ch19/practice.py`
`code/shiguang/ch19/vectorize.py`

第 20 章：

`code/shiguang/ch20/clean.py`
`code/shiguang/ch20/group.py`
`code/shiguang/ch20/load.py`
`code/shiguang/ch20/main.py`
`code/shiguang/ch20/make_orders.py`
`code/shiguang/ch20/merge_demo.py`
`code/shiguang/ch20/pipeline.py`
`code/shiguang/ch20/practice.py`

第 21 章：

`code/shiguang/ch21/main.py`
`code/shiguang/ch21/make_db.py`
`code/shiguang/ch21/practice.py`

第 22 章：

`code/shiguang/ch22/charts.py`
`code/shiguang/ch22/load.py`
`code/shiguang/ch22/main.py`
`code/shiguang/ch22/make_figures.py`
`code/shiguang/ch22/practice.py`
`code/shiguang/ch22/stats.py`

第 23 章：

`code/shiguang/ch23/features.py`
`code/shiguang/ch23/main.py`
`code/shiguang/ch23/make_figures.py`
`code/shiguang/ch23/practice.py`
`code/shiguang/ch23/similarity.py`
`code/shiguang/ch23/svd_demo.py`
`code/shiguang/ch23/vectors.py`

第 24 章：

`code/shiguang/ch24/information.py`
`code/shiguang/ch24/load.py`
`code/shiguang/ch24/main.py`
`code/shiguang/ch24/make_figures.py`
`code/shiguang/ch24/practice.py`
`code/shiguang/ch24/probability.py`
`code/shiguang/ch24/sampling.py`

第 25 章：

`code/shiguang/ch25/experiments.py`
`code/shiguang/ch25/inference.py`
`code/shiguang/ch25/load.py`
`code/shiguang/ch25/main.py`
`code/shiguang/ch25/make_figures.py`
`code/shiguang/ch25/practice.py`
`code/shiguang/ch25/resampling.py`

第 26 章：

`code/shiguang/ch26/derivatives.py`
`code/shiguang/ch26/descent.py`
`code/shiguang/ch26/losses.py`
`code/shiguang/ch26/main.py`
`code/shiguang/ch26/make_figures.py`
`code/shiguang/ch26/practice.py`
`code/shiguang/ch26/pricing.py`

第 27 章：

`code/shiguang/ch27/data.py`
`code/shiguang/ch27/fit.py`
`code/shiguang/ch27/main.py`
`code/shiguang/ch27/make_figures.py`
`code/shiguang/ch27/practice.py`
`code/shiguang/ch27/split.py`

第 28 章：

`code/shiguang/ch28/data.py`
`code/shiguang/ch28/features.py`
`code/shiguang/ch28/main.py`
`code/shiguang/ch28/pipeline.py`
`code/shiguang/ch28/practice.py`
`code/shiguang/ch28/quality.py`

第 29 章：

`code/shiguang/ch29/baseline.py`
`code/shiguang/ch29/cv.py`
`code/shiguang/ch29/data.py`
`code/shiguang/ch29/main.py`
`code/shiguang/ch29/make_figures.py`
`code/shiguang/ch29/metrics.py`
`code/shiguang/ch29/practice.py`
`code/shiguang/ch29/report.py`

第 30 章：

`code/shiguang/ch30/baseline.py`
`code/shiguang/ch30/data.py`
`code/shiguang/ch30/features.py`
`code/shiguang/ch30/linear.py`
`code/shiguang/ch30/logistic.py`
`code/shiguang/ch30/main.py`
`code/shiguang/ch30/make_figures.py`
`code/shiguang/ch30/practice.py`
`code/shiguang/ch30/report.py`
`code/shiguang/ch30/sklearn_compare.py`
`code/shiguang/ch30/tuning.py`

第 31 章：

`code/shiguang/ch31/baseline.py`
`code/shiguang/ch31/boosting.py`
`code/shiguang/ch31/cart.py`
`code/shiguang/ch31/compare.py`
`code/shiguang/ch31/data.py`
`code/shiguang/ch31/features.py`
`code/shiguang/ch31/forest.py`
`code/shiguang/ch31/importance.py`
`code/shiguang/ch31/main.py`
`code/shiguang/ch31/make_figures.py`
`code/shiguang/ch31/metrics.py`
`code/shiguang/ch31/practice.py`
`code/shiguang/ch31/report.py`
`code/shiguang/ch31/shap_explain.py`
`code/shiguang/ch31/trees.py`
`code/shiguang/ch31/tuning.py`

第 32 章：

`code/shiguang/ch32/anomaly.py`
`code/shiguang/ch32/compare.py`
`code/shiguang/ch32/data.py`
`code/shiguang/ch32/evaluate.py`
`code/shiguang/ch32/features.py`
`code/shiguang/ch32/kmeans.py`
`code/shiguang/ch32/main.py`
`code/shiguang/ch32/make_figures.py`
`code/shiguang/ch32/pca.py`
`code/shiguang/ch32/practice.py`
`code/shiguang/ch32/profile.py`
`code/shiguang/ch32/report.py`
`code/shiguang/ch32/tsne.py`

第 33 章：

`code/shiguang/ch33/audit.py`
`code/shiguang/ch33/checks.py`
`code/shiguang/ch33/data.py`
`code/shiguang/ch33/main.py`
`code/shiguang/ch33/make_figures.py`
`code/shiguang/ch33/metrics.py`
`code/shiguang/ch33/practice.py`
`code/shiguang/ch33/split.py`

第 34 章：

`code/shiguang/ch34/baseline.py`
`code/shiguang/ch34/checks.py`
`code/shiguang/ch34/data.py`
`code/shiguang/ch34/main.py`
`code/shiguang/ch34/metrics.py`
`code/shiguang/ch34/practice.py`
`code/shiguang/ch34/split.py`

第 35 章：

`code/shiguang/ch35/analysis.py`
`code/shiguang/ch35/baseline.py`
`code/shiguang/ch35/checks.py`
`code/shiguang/ch35/compare.py`
`code/shiguang/ch35/data.py`
`code/shiguang/ch35/features.py`
`code/shiguang/ch35/main.py`
`code/shiguang/ch35/make_figures.py`
`code/shiguang/ch35/metrics.py`
`code/shiguang/ch35/models.py`
`code/shiguang/ch35/practice.py`
`code/shiguang/ch35/split.py`

第 36 章：

`code/shiguang/ch36/artifacts.py`
`code/shiguang/ch36/baseline.py`
`code/shiguang/ch36/checks.py`
`code/shiguang/ch36/data.py`
`code/shiguang/ch36/explain.py`
`code/shiguang/ch36/features.py`
`code/shiguang/ch36/final_eval.py`
`code/shiguang/ch36/freeze.py`
`code/shiguang/ch36/main.py`
`code/shiguang/ch36/metrics.py`
`code/shiguang/ch36/models.py`
`code/shiguang/ch36/p1config.py`
`code/shiguang/ch36/practice.py`
`code/shiguang/ch36/predict.py`
`code/shiguang/ch36/report.py`
`code/shiguang/ch36/repro.py`
`code/shiguang/ch36/runs.py`
`code/shiguang/ch36/split.py`

## 当前状态

第 1–36 章和附录已上线，其余章节仍在写。站点会随定稿章节更新。

本书不承诺就业；它讲“能做什么、不能做什么、还差什么”，具体岗位要求请看招聘信息。